"""Offline release guard: configuration copy must not change plugin behaviour."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = "0eee467c13285d295f26c232204fdd6437ea4770"
COPY_KEYS = {"help", "description", "label", "placeholder", "item_label"}


def metadata(source):
    """Read static metadata without importing plugin services or dependencies."""
    values = {}
    def value(node):
        if isinstance(node, ast.Name):
            return values[node.id]
        if isinstance(node, ast.Subscript):
            return value(node.value)[value(node.slice)]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return value(node.left) + value(node.right)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get" and not node.keywords):
            owner = value(node.func.value)
            if not isinstance(owner, dict):
                raise ValueError("Only literal metadata dict.get is allowed")
            return owner.get(*(value(arg) for arg in node.args))
        return ast.literal_eval(node)
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and (target.id == "__plugin__" or target.id.startswith("_CHANGELOG_")):
            values[target.id] = value(node.value)
        elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == "__plugin__":
            try:
                values["__plugin__"][value(target.slice)] = value(node.value)
            except (ValueError, KeyError):
                pass
    return values.get("__plugin__")


def original(path):
    return subprocess.check_output(["git", "show", BASE + ":" + path], cwd=ROOT).decode("utf-8-sig")


def without_copy(value):
    if isinstance(value, dict):
        ignored = COPY_KEYS | ({"text"} if value.get("type") == "info" else set())
        return {key: without_copy(item) for key, item in value.items() if key not in ignored}
    if isinstance(value, list):
        return [without_copy(item) for item in value]
    return value


def business_metadata(value):
    value = copy.deepcopy(value)
    for key in ("version", "changelog"):
        value.pop(key, None)
    return without_copy(value)


class CopyOnly(ast.NodeTransformer):
    """Ignore literal presentation entries, not arbitrary executable strings."""
    def visit_Dict(self, node):
        is_info = any(isinstance(key, ast.Constant) and key.value == "type"
                      and isinstance(value, ast.Constant) and value.value == "info"
                      for key, value in zip(node.keys, node.values))
        copy_keys = COPY_KEYS | ({"text"} if is_info else set())
        pairs = [(key, value) for key, value in zip(node.keys, node.values)
                 if not (isinstance(key, ast.Constant) and key.value in copy_keys
                         and isinstance(value, ast.Constant) and isinstance(value.value, str))]
        node.keys, node.values = [key for key, _ in pairs], [value for _, value in pairs]
        return self.generic_visit(node)

    def visit_Assign(self, node):
        if any(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
               and target.value.id == "__plugin__" and isinstance(target.slice, ast.Constant)
               and target.slice.value == "changelog" for target in node.targets):
            return None
        if any(isinstance(target, ast.Name) and target.id == "__plugin__" for target in node.targets):
            if isinstance(node.value, ast.Dict):
                for key, value in zip(node.value.keys, node.value.values):
                    if isinstance(key, ast.Constant) and key.value in {"version", "changelog"}:
                        value.value = "<release metadata>"
        return self.generic_visit(node)


class ConfigurationCopyContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = json.loads((ROOT / "manifest_v2.json").read_text("utf-8"))["plugins"]
        cls.previous = json.loads(original("manifest_v2.json"))["plugins"]

    def test_market_keeps_all_plugin_ids_and_operational_metadata(self):
        self.assertEqual(set(self.current), set(self.previous))
        for name, entry in self.current.items():
            with self.subTest(plugin=name):
                self.assertEqual(business_metadata(entry), business_metadata(self.previous[name]))

    def test_schema_fields_defaults_ranges_and_safety_rules_are_unchanged(self):
        for name, entry in self.current.items():
            relative = entry["path"] + "__init__.py"
            with self.subTest(plugin=name):
                old = metadata(original(relative))
                new = metadata((ROOT / relative).read_text("utf-8-sig"))
                self.assertEqual(business_metadata(old), business_metadata(new))
                self.assertEqual(entry["version"], new["version"])
                if business_metadata(old) == business_metadata({
                    key: value for key, value in self.previous[name].items() if key != "path"
                }):
                    self.assertEqual(entry, {**new, "path": entry["path"]})

    def test_no_python_business_code_was_changed(self):
        paths = subprocess.check_output(
            ["git", "-c", "core.safecrlf=false", "diff", BASE, "--name-only", "--", "plugins_v2"], cwd=ROOT
        ).decode("utf-8").splitlines()
        for relative in paths:
            if not relative.endswith(".py"):
                continue
            with self.subTest(file=relative):
                old = CopyOnly().visit(ast.parse(original(relative)))
                new = CopyOnly().visit(ast.parse((ROOT / relative).read_text("utf-8-sig")))
                self.assertEqual(ast.dump(old, include_attributes=False), ast.dump(new, include_attributes=False))

    def test_release_versions_are_single_digit_and_synchronized(self):
        readme = (ROOT / "README.md").read_text("utf-8")
        for name, entry in self.current.items():
            if entry == self.previous[name]:
                continue
            with self.subTest(plugin=name):
                current_version = entry["version"]
                self.assertRegex(current_version, r"^[0-9]\.[0-9]\.[0-9]$")
                self.assertGreater(tuple(map(int, current_version.split("."))),
                                   tuple(map(int, self.previous[name]["version"].split("."))))
                self.assertTrue(entry["changelog"].startswith("v" + current_version + " "))
                folder = ROOT / entry["path"]
                for source in (folder / "__init__.py", folder / "core.py"):
                    if not source.exists():
                        continue
                    other = metadata(source.read_text("utf-8-sig"))
                    if other:
                        self.assertEqual(other["version"], current_version)
                for package_path in (folder / "frontend/package.json", folder / "frontend/package-lock.json"):
                    if package_path.exists():
                        package = json.loads(package_path.read_text("utf-8"))
                        self.assertEqual(package["version"], current_version)
                        if package_path.name == "package-lock.json":
                            self.assertEqual(package["packages"][""]["version"], current_version)
                own_readme = folder / "README.md"
                if own_readme.exists() and "当前版本：" in own_readme.read_text("utf-8"):
                    self.assertRegex(own_readme.read_text("utf-8"),
                                     r"当前版本：(\*\*)?" + re.escape(current_version))
                self.assertRegex(readme, r"(?m)^\|[^\n]*" + re.escape(entry["name"])
                                 + r"[^\n]*\| " + re.escape(current_version) + r" \|")


if __name__ == "__main__":
    unittest.main()

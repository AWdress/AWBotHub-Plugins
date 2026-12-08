"""Release/schema contract for opt-in developer assistant AI support."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import unittest

from plugins_v2.platform_release import __plugin__


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins_v2" / "platform_release"


class DeveloperAIReleaseTests(unittest.TestCase):
    def test_manifest_and_entry_are_identical_and_version_is_market_safe(self):
        manifest = json.loads((ROOT / "manifest_v2.json").read_text(encoding="utf-8"))
        entry = dict(manifest["plugins"]["platform_release"])
        self.assertEqual(entry.pop("path"), "plugins_v2/platform_release/")
        self.assertEqual(entry, __plugin__)
        self.assertRegex(__plugin__["version"], r"^[0-9]\.[0-9]\.[0-9]$")
        self.assertTrue(__plugin__["changelog"].startswith("v" + __plugin__["version"] + " "))
        self.assertIn("当前版本：" + __plugin__["version"], (PLUGIN / "README.md").read_text(encoding="utf-8"))
        self.assertRegex((ROOT / "README.md").read_text(encoding="utf-8"),
                         r"\[开发者助手\].*?\| " + re.escape(__plugin__["version"]) + r" \|")

    def test_ai_is_independent_opt_in_with_secret_key_and_two_managed_workers(self):
        schema = __plugin__["config_schema"]
        self.assertFalse(__plugin__["default_enabled"])
        self.assertFalse(schema["ai_enabled"]["default"])
        self.assertEqual(schema["ai_base_url"]["default"], "")
        self.assertEqual(schema["ai_model"]["default"], "")
        self.assertEqual(schema["ai_api_key"]["type"], "password")
        self.assertTrue(schema["ai_api_key"]["secret"])
        self.assertEqual(schema["ai_api_key"]["default"], "")
        self.assertEqual(schema["ai_requests_per_minute"]["default"], 12)
        self.assertEqual(schema["ai_requests_per_minute"]["max"], 120)
        self.assertEqual(__plugin__["resources"]["max_background_tasks"], 2)

    def test_plugin_uses_no_unmanaged_tasks_or_propagation_stops(self):
        for name in ("ai.py", "interactions.py"):
            tree = ast.parse((PLUGIN / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertFalse(isinstance(node.func.value, ast.Name)
                                     and node.func.value.id == "asyncio"
                                     and node.func.attr == "create_task", name)
            self.assertNotIn("StopPropagation", ast.unparse(tree))


if __name__ == "__main__":
    unittest.main()

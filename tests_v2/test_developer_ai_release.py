"""Release/schema contract for opt-in developer assistant AI support."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import re
import unittest

from plugins_v2.platform_release import __plugin__
from plugins_v2.platform_release import core


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins_v2" / "platform_release"


class MigrationContext:
    """SDK-style snapshots: only update_config persists changes, not dict edits."""
    def __init__(self, values):
        self.values = copy.deepcopy(values)
        self.updates = []

    @property
    def config(self):
        return copy.deepcopy(self.values)

    def update_config(self, values):
        self.updates.append(copy.deepcopy(values))
        self.values.update(copy.deepcopy(values))


class DeveloperAIReleaseTests(unittest.TestCase):
    def test_manifest_and_entry_are_identical_and_version_is_market_safe(self):
        manifest = json.loads((ROOT / "manifest_v2.json").read_text(encoding="utf-8"))
        entry = dict(manifest["plugins"]["platform_release"])
        self.assertEqual(entry.pop("path"), "plugins_v2/platform_release/")
        self.assertEqual(entry, __plugin__)
        self.assertEqual(__plugin__["version"], "0.1.7")
        self.assertRegex(__plugin__["version"], r"^[0-9]\.[0-9]\.[0-9]$")
        self.assertTrue(__plugin__["changelog"].startswith("v" + __plugin__["version"] + " "))
        self.assertIn("当前版本：" + __plugin__["version"], (PLUGIN / "README.md").read_text(encoding="utf-8"))
        self.assertRegex((ROOT / "README.md").read_text(encoding="utf-8"),
                         r"\[开发者助手\].*?\| " + re.escape(__plugin__["version"]) + r" \|")

    def test_ai_is_independent_opt_in_using_platform_ai_and_two_managed_workers(self):
        schema = __plugin__["config_schema"]
        self.assertFalse(__plugin__["default_enabled"])
        self.assertFalse(schema["ai_enabled"]["default"])
        for field in ("ai_base_url", "ai_model", "ai_api_key"):
            self.assertNotIn(field, schema)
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

    def test_legacy_ai_settings_are_cleared_using_sdk_updates_and_migration_is_idempotent(self):
        context = MigrationContext({
            "ai_base_url": "https://old-provider.invalid/v1", "ai_model": "old-model",
            "ai_api_key": "private-legacy-provider-key", "ai_enabled": True,
            "reply_chats": "-1000000000123", "ai_timeout_seconds": 45,
            "keyword_rules": [{"keywords": "测试", "match": "exact", "reply": "保留"}],
        })
        before = context.config
        core._retire_legacy_ai_config(context)
        expected = {**before, "ai_base_url": "", "ai_model": "", "ai_api_key": ""}
        self.assertEqual(context.values, expected)
        self.assertEqual(context.updates, [{"ai_base_url": "", "ai_api_key": "", "ai_model": ""}])
        core._retire_legacy_ai_config(context)
        self.assertEqual(context.values, expected)
        self.assertEqual(len(context.updates), 1)

    def test_legacy_migration_does_not_add_removed_fields_or_update_already_empty_settings(self):
        for initial in (
            {"ai_enabled": True, "reply_chats": "-1000000000123"},
            {"ai_base_url": "", "ai_model": "", "ai_api_key": "", "ai_enabled": False},
        ):
            with self.subTest(fields=tuple(initial)):
                context = MigrationContext(initial)
                core._retire_legacy_ai_config(context)
                self.assertEqual(context.values, initial)
                self.assertFalse(context.updates)

    def test_legacy_migration_only_updates_nonempty_legacy_fields(self):
        context = MigrationContext({
            "ai_base_url": "", "ai_api_key": "private-legacy-key", "ai_model": "",
            "ai_enabled": False, "ai_max_tokens": 500,
        })
        before = context.config
        core._retire_legacy_ai_config(context)
        self.assertEqual(context.updates, [{"ai_api_key": ""}])
        self.assertEqual(context.values, {**before, "ai_api_key": ""})


if __name__ == "__main__":
    unittest.main()

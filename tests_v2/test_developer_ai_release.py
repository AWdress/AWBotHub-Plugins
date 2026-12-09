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
LEGACY_AI_FIELDS = ("ai_base_url", "ai_api_key", "ai_model")


def validate_config_contract(schema, values):
    """Offline contract for the platform's strict schema-key validation.

    show_if is a presentation rule, not permission to save undeclared keys.
    Keep this deliberately small; it does not replace platform validation.
    """
    unknown = set(values) - set(schema)
    if schema and unknown:
        raise ValueError("undeclared configuration: " + ", ".join(sorted(unknown)))
    for key, value in values.items():
        spec = schema[key]
        if value in (None, ""):
            continue
        if spec.get("type") == "string" and not isinstance(value, str):
            raise ValueError("invalid string configuration: " + key)


def mask_config_contract(schema, values):
    """Flat-value subset of the SDK's schema-aware secret presentation."""
    return {
        key: ("********" if (schema.get(key, {}).get("secret")
                            or schema.get(key, {}).get("type") == "password")
              and value not in (None, "", [], {}) else copy.deepcopy(value))
        for key, value in values.items()
    }


class MigrationContext:
    """SDK-style snapshots: only update_config persists changes, not dict edits."""
    def __init__(self, values):
        self.values = copy.deepcopy(values)
        self.updates = []

    @property
    def config(self):
        return copy.deepcopy(self.values)

    def update_config(self, values):
        merged = {**self.values, **copy.deepcopy(values)}
        validate_config_contract(__plugin__["config_schema"], merged)
        self.updates.append(copy.deepcopy(values))
        self.values = merged


class DeveloperAIReleaseTests(unittest.TestCase):
    def test_manifest_and_entry_are_identical_and_version_is_market_safe(self):
        manifest = json.loads((ROOT / "manifest_v2.json").read_text(encoding="utf-8"))
        entry = dict(manifest["plugins"]["platform_release"])
        self.assertEqual(entry.pop("path"), "plugins_v2/platform_release/")
        self.assertEqual(entry, __plugin__)
        self.assertEqual(__plugin__["version"], "0.2.0")
        self.assertRegex(__plugin__["version"], r"^[0-9]\.[0-9]\.[0-9]$")
        self.assertTrue(__plugin__["changelog"].startswith("v" + __plugin__["version"] + " "))
        self.assertIn("当前版本：" + __plugin__["version"], (PLUGIN / "README.md").read_text(encoding="utf-8"))
        self.assertRegex((ROOT / "README.md").read_text(encoding="utf-8"),
                         r"\[开发者助手\].*?\| " + re.escape(__plugin__["version"]) + r" \|")

    def test_ai_is_independent_opt_in_using_platform_ai_and_two_managed_workers(self):
        schema = __plugin__["config_schema"]
        self.assertFalse(__plugin__["default_enabled"])
        self.assertFalse(schema["ai_enabled"]["default"])
        for field in LEGACY_AI_FIELDS:
            self.assertIn(field, schema)
            self.assertNotIn("default", schema[field])
            self.assertIs(schema[field]["secret"], True)
            self.assertIs(schema[field]["readonly"], True)
            self.assertEqual(schema[field]["show_if"], {"ai_enabled": "__retired__"})
            self.assertEqual(schema[field]["type"], "password")
        self.assertEqual(schema["ai_requests_per_minute"]["default"], 12)
        self.assertEqual(schema["ai_requests_per_minute"]["max"], 120)
        self.assertEqual(__plugin__["resources"]["max_background_tasks"], 2)

    def test_retired_fields_cannot_be_visible_for_either_valid_ai_switch_value(self):
        schema = __plugin__["config_schema"]
        self.assertEqual(schema["ai_enabled"]["type"], "boolean")
        for enabled in (False, True):
            for field in LEGACY_AI_FIELDS:
                with self.subTest(enabled=enabled, field=field):
                    values = {"ai_enabled": enabled}
                    visible = all(values.get(key) == expected
                                  for key, expected in schema[field]["show_if"].items())
                    self.assertFalse(visible)

    def test_legacy_nonempty_and_empty_values_can_save_under_strict_schema_validation(self):
        schema = __plugin__["config_schema"]
        for legacy in (
            {"ai_base_url": "https://old-provider.invalid/v1", "ai_api_key": "old-key", "ai_model": "old-model"},
            dict.fromkeys(LEGACY_AI_FIELDS, ""),
            {"ai_base_url": None, "ai_api_key": 42, "ai_model": {"legacy": True}},
        ):
            with self.subTest(legacy_nonempty=bool(legacy["ai_api_key"])):
                saved = {"ai_enabled": False, "reply_chats": "-1000000000123", **legacy}
                validate_config_contract(schema, saved)
                context = MigrationContext(saved)
                context.update_config({"ai_enabled": True})
                self.assertEqual(context.values, {**saved, "ai_enabled": True})

    def test_all_legacy_values_are_masked_even_before_retirement(self):
        schema = __plugin__["config_schema"]
        values = {
            "ai_base_url": "https://old-provider.invalid/v1", "ai_api_key": "old-key",
            "ai_model": "old-model", "reply_chats": "-1000000000123", "ai_enabled": True,
        }
        presented = mask_config_contract(schema, values)
        self.assertEqual({key: presented[key] for key in LEGACY_AI_FIELDS},
                         dict.fromkeys(LEGACY_AI_FIELDS, "********"))
        self.assertEqual(presented["reply_chats"], values["reply_chats"])
        self.assertIs(presented["ai_enabled"], True)
        emptied = dict.fromkeys(LEGACY_AI_FIELDS, "")
        self.assertEqual(mask_config_contract(schema, emptied), emptied)

    def test_fresh_install_defaults_do_not_materialize_legacy_fields(self):
        schema = __plugin__["config_schema"]
        defaults = {key: copy.deepcopy(spec["default"]) for key, spec in schema.items()
                    if "default" in spec}
        context = MigrationContext(defaults)
        core._retire_legacy_ai_config(context)
        validate_config_contract(schema, context.values)
        for key in (*LEGACY_AI_FIELDS, "_legacy_ai_config_visible"):
            self.assertNotIn(key, context.values)
        self.assertFalse(context.updates)

    def test_compatibility_fields_do_not_weaken_unknown_key_validation(self):
        schema = __plugin__["config_schema"]
        for unexpected in ("unrelated_unknown_setting", "_legacy_ai_config_visible"):
            with self.subTest(field=unexpected):
                with self.assertRaisesRegex(ValueError, "undeclared configuration"):
                    validate_config_contract(schema, {"ai_enabled": True, unexpected: True})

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

    def test_legacy_migration_retires_malformed_old_values_without_touching_other_values(self):
        context = MigrationContext({
            "ai_base_url": None, "ai_api_key": 42, "ai_model": {"legacy": True},
            "ai_enabled": False, "ai_timeout_seconds": 45,
        })
        before = context.config
        validate_config_contract(__plugin__["config_schema"], before)
        core._retire_legacy_ai_config(context)
        expected = {**before, **dict.fromkeys(LEGACY_AI_FIELDS, "")}
        self.assertEqual(context.values, expected)
        self.assertEqual(context.updates, [dict.fromkeys(LEGACY_AI_FIELDS, "")])
        core._retire_legacy_ai_config(context)
        self.assertEqual(context.values, expected)
        self.assertEqual(len(context.updates), 1)


if __name__ == "__main__":
    unittest.main()

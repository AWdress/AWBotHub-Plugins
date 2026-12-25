"""Offline regressions for opt-in restoration of cancelled NF subscriptions."""
from __future__ import annotations

import asyncio
from copy import deepcopy
from pathlib import Path
import socket
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.auto_subscribe import core, _pipeline as pipeline
from plugins_v2.auto_subscribe import _subscription_state as state
from plugins_v2.auto_subscribe._models import (
    RankMediaItem, STATUS_ALREADY, STATUS_ERROR, STATUS_FILTERED, STATUS_SUBSCRIBED,
)
from plugins_v2.auto_subscribe._nextfind import (
    NextFindAuthError, NextFindCancelledError, NextFindClient, NextFindResponseError,
)


ROOT = Path(__file__).resolve().parents[1]


def _record(tmdb_id="101", media_type="tv", **updates):
    return {
        "tmdb_id": str(tmdb_id), "media_type": media_type,
        "title": "Example series", "search_title": "Example series",
        "status": "subscribed", "created_by_plugin": True, **updates,
    }


def _candidate(tmdb_id="101", media_type="tv", **updates):
    return {
        "id": str(tmdb_id), "raw_type": media_type, "title": "Example series",
        "is_in_library": False, "is_subscribed": False, **updates,
    }


def _item(tmdb_id="101", media_type="tv", season=1):
    return RankMediaItem(
        title="Example series", type_hint=media_type, season=season,
        source_meta={"tmdb_id": str(tmdb_id), "source": "offline"},
    )


class _Client:
    """Only the explicitly supplied NF response data can authorize a write."""

    def __init__(self, *, rows=(), candidates=None, add_result=(True, "ok")):
        self.rows = list(rows)
        self.candidates = candidates if candidates is not None else [_candidate()]
        self.add_result = add_result
        self.calls = []
        self.add_titles = []
        self.on_add = None

    def list_subscriptions(self):
        self.calls.append(("list",))
        if isinstance(self.rows, Exception):
            raise self.rows
        return deepcopy(self.rows)

    def search(self, query, media_type=None):
        self.calls.append(("search", query, media_type))
        if isinstance(self.candidates, Exception):
            raise self.candidates
        return deepcopy(self.candidates)

    def subscription_info(self, items):
        self.calls.append(("info", deepcopy(items)))
        return [{"tmdb_id": "101", "media_type": "tv", "aired_episodes": 10, "local_episodes": 2}]

    def add(self, tmdb_id, media_type, season=None, title=None):
        self.calls.append(("add", str(tmdb_id), media_type, season))
        self.add_titles.append(title)
        if self.on_add:
            self.on_add()
        if isinstance(self.add_result, Exception):
            raise self.add_result
        return self.add_result

    @property
    def additions(self):
        return [call for call in self.calls if call[0] == "add"]


class _Offline(unittest.TestCase):
    def setUp(self):
        for name in ("connect", "connect_ex"):
            guard = patch.object(socket.socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        guard = patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)


class RestoreConfigurationTests(_Offline):
    def test_backend_and_frontend_default_off(self):
        self.assertIs(core.DEFAULTS["restore_cancelled_subscriptions"], False)
        source = (ROOT / "plugins_v2/auto_subscribe/frontend/src/Config.vue").read_text(encoding="utf-8")
        self.assertRegex(source, r"restore_cancelled_subscriptions\s*:\s*false")
        self.assertTrue('v-model="cfg.restore_cancelled_subscriptions"' in source)

    def test_omitted_false_and_unknown_values_do_not_enable_restore(self):
        self.assertFalse(state.restore_enabled({}))
        for value in (False, None, "", "false", "0", 0, "yes", [], {}):
            with self.subTest(value=value):
                self.assertFalse(state.restore_enabled({"restore_cancelled_subscriptions": value}))

    def test_only_explicit_boolean_flag_enables_restore(self):
        for value in (True, "true", "1", 1):
            with self.subTest(value=value):
                self.assertTrue(state.restore_enabled({"restore_cancelled_subscriptions": value}))

    def test_owned_identity_preserves_old_and_refreshed_success_evidence(self):
        records = {
            "tv:101:s1": _record(status="exists"),
            "movie:101": _record(media_type="movie", status="in_library"),
            "tv:102": _record("102", created_by_plugin=False),
            "tv:103": _record("103", created_by_plugin=False, status="error"),
            "tv:104": _record("999"),
            "not-a-key": _record("105"),
            "tv:106": _record("106", media_type=[]),
            "tv:107": _record("107", media_type={"invalid": "tv"}),
        }
        self.assertEqual(state.owned_identities(records), {("tv", "101"), ("movie", "101"), ("tv", "102")})


class RankingRestoreTests(_Offline):
    def _process(self, client, *, cfg=None, handled=None, item=None):
        return pipeline._process_item(
            client, item or _item(), pipeline.Filters(),
            handled if handled is not None else {}, cfg if cfg is not None else {},
        )

    def test_default_and_false_skip_history_without_adding(self):
        for cfg in ({}, {"restore_cancelled_subscriptions": False}):
            client = _Client()
            handled = {"tv:101:s1": _record()}
            before = deepcopy(handled)
            status, _, _ = self._process(client, cfg=cfg, handled=handled)
            self.assertEqual(status, STATUS_ALREADY)
            self.assertFalse(client.additions)
            self.assertEqual(handled, before)

    def test_nf_whole_work_history_also_blocks_a_different_season(self):
        client = _Client()
        status, _, _ = self._process(client, handled={"tv:101:s1": _record()}, item=_item(season=2))
        self.assertEqual(status, STATUS_ALREADY)
        self.assertFalse(client.additions)

    def test_movie_and_tv_with_same_numeric_id_are_not_conflated(self):
        client = _Client(candidates=[_candidate(media_type="movie")])
        status, _, _ = self._process(client, handled={"tv:101:s1": _record()}, item=_item(media_type="movie", season=None))
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "movie", None)])

    def test_non_owned_error_history_does_not_block_a_first_subscription(self):
        client = _Client()
        handled = {"tv:101:s1": _record(created_by_plugin=False, status="error")}
        status, _, _ = self._process(client, handled=handled)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertTrue(handled["tv:101:s1"]["created_by_plugin"])

    def test_enabled_restoration_keeps_original_rank_add_behavior(self):
        client = _Client()
        status, _, _ = self._process(client, cfg={"restore_cancelled_subscriptions": True}, handled={"tv:101:s1": _record()})
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 1)])

    def test_explicit_nf_cancelled_result_is_not_silently_readded(self):
        for status in ("cancelled", "expired"):
            with self.subTest(status=status):
                client = _Client(candidates=[_candidate(status=status)])
                outcome, _, _ = self._process(client)
                self.assertNotEqual(outcome, STATUS_SUBSCRIBED)
                self.assertFalse(client.additions)

    def test_user_cancellation_overrides_enabled_restore(self):
        client = _Client()
        cfg = {"restore_cancelled_subscriptions": True, "_removed_subscriptions": {"tv:101": {"reason": "user"}}}
        outcome, _, _ = self._process(client, cfg=cfg, handled={"tv:101:s1": _record()})
        self.assertEqual(outcome, STATUS_FILTERED)
        self.assertFalse(client.additions)

    def test_failed_write_is_not_retried_in_the_same_round(self):
        client = _Client(add_result=(False, "upstream unavailable"))
        handled, cfg = {}, {}
        first, _, _ = self._process(client, cfg=cfg, handled=handled)
        second, _, _ = self._process(client, cfg=cfg, handled=handled)
        self.assertEqual(first, STATUS_ERROR)
        self.assertNotEqual(second, STATUS_SUBSCRIBED)
        self.assertEqual(len(client.additions), 1)
        self.assertEqual(handled, {})

    def test_new_subscription_carries_confirmed_title(self):
        client = _Client()
        status, _, _ = self._process(client)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.add_titles, ["Example series"])

    def test_cancelled_work_cannot_issue_a_subscription(self):
        event = threading.Event()
        event.set()
        client = _Client()
        with self.assertRaises(NextFindCancelledError):
            self._process(client, cfg={"_cancel_event": event})
        self.assertFalse(client.additions)

    def test_restore_default_does_not_query_nf_or_rewrite_history(self):
        for cfg in ({}, {"restore_cancelled_subscriptions": False}):
            with self.subTest(cfg=cfg):
                result = pipeline.RunResult(handled={"tv:101:s1": _record()})
                before = deepcopy(result.handled)
                client = _Client()
                pipeline._restore_history(client, result, cfg)
                self.assertEqual(client.calls, [])
                self.assertEqual(result.handled, before)
                self.assertEqual(result.stats, {})

    def test_enabled_history_restore_checks_current_state_and_progress(self):
        client = _Client()
        result = pipeline.RunResult(handled={"tv:101:s1": _record()})
        pipeline._restore_history(client, result, {"restore_cancelled_subscriptions": True, "_round_attempted": set()})
        self.assertEqual(client.additions, [("add", "101", "tv", None)])
        self.assertEqual(result.stats["restore"][STATUS_SUBSCRIBED], 1)

    def test_history_restore_carries_row_title(self):
        client = _Client()
        result = pipeline.RunResult(handled={"tv:101:s1": _record()})
        pipeline._restore_history(client, result, {"restore_cancelled_subscriptions": True, "_round_attempted": set()})
        self.assertEqual(client.add_titles, ["Example series"])

    def test_enabled_history_restore_list_failure_is_not_an_empty_list(self):
        client = _Client()
        client.list_subscriptions = Mock(side_effect=NextFindResponseError("offline failure"))
        result = pipeline.RunResult(handled={"tv:101:s1": _record()})
        pipeline._restore_history(client, result, {"restore_cancelled_subscriptions": True, "_round_attempted": set()})
        self.assertIn("restore", result.errors)
        self.assertFalse(client.additions)

    def test_disabled_restore_still_honors_round_cancellation(self):
        event, client = threading.Event(), _Client()
        event.set()
        with self.assertRaises(NextFindCancelledError):
            pipeline._restore_history(client, pipeline.RunResult(), {"_cancel_event": event})
        self.assertEqual(client.calls, [])

    def test_pipeline_rebuilds_owned_cache_from_actual_persisted_history(self):
        client = _Client()
        provider = SimpleNamespace(provider_name="offline", fetch=lambda options: [_item()])
        cfg = {"_owned_subscriptions": {("tv", "101")}}
        with patch.object(pipeline, "NextFindClient", return_value=client), \
             patch.object(pipeline, "_source_options", return_value=[("offline", {})]), \
             patch.object(pipeline, "get_provider", return_value=provider):
            result = pipeline.run(cfg, {}, {})
        self.assertEqual(len(client.additions), 1)
        self.assertEqual(result.stats["offline"][STATUS_SUBSCRIBED], 1)
        self.assertTrue(result.handled["tv:101:s1"]["created_by_plugin"])

    def test_history_dropped_off_rankings_is_not_polled_when_default_off(self):
        client = _Client()
        handled = {"tv:101:s1": _record()}
        with patch.object(pipeline, "NextFindClient", return_value=client), \
             patch.object(pipeline, "_source_options", return_value=[]):
            result = pipeline.run({}, handled, {})
        self.assertEqual(client.calls, [])
        self.assertEqual(result.handled, handled)
        self.assertEqual(result.stats, {})


class MissingRestoreTests(_Offline):
    def _missing(self, client, cfg=None, items=None, event=None):
        with patch.object(core, "_nf_client", return_value=client):
            return core._subscribe_missing_round(
                cfg if cfg is not None else {},
                items if items is not None else [{"tmdb_id": "101", "media_type": "tv", "title": "Example series"}],
                cancel_event=event,
            )

    def test_default_and_false_skip_owned_history_missing_candidate(self):
        for enabled in (None, False):
            client = _Client()
            cfg = {"_owned_subscriptions": {("tv", "101")}}
            if enabled is not None:
                cfg["restore_cancelled_subscriptions"] = enabled
            stats, titles = self._missing(client, cfg)
            self.assertEqual((stats["added"], stats["skipped"], stats["failed"]), (0, 1, 0))
            self.assertEqual(titles, [])
            self.assertFalse(client.additions)

    def test_default_skips_nf_cancelled_and_expired_rows_without_local_history(self):
        for status in ("cancelled", "expired"):
            with self.subTest(status=status):
                client = _Client(rows=[{"tmdb_id": "101", "media_type": "tv", "status": status}])
                stats, _ = self._missing(client)
                self.assertEqual((stats["added"], stats["skipped"]), (0, 1))
                self.assertFalse(client.additions)

    def test_enabled_restore_can_readd_missing_cancelled_work(self):
        client = _Client(rows=[{"tmdb_id": "101", "media_type": "tv", "status": "cancelled"}])
        cfg = {"restore_cancelled_subscriptions": True, "_owned_subscriptions": {("tv", "101")}}
        stats, titles = self._missing(client, cfg)
        self.assertEqual(stats["added"], 1)
        self.assertEqual(titles, ["Example series(缺集)"])
        self.assertEqual(client.additions, [("add", "101", "tv", None)])

    def test_active_and_completed_subscriptions_remain_skipped_when_enabled(self):
        for status in ("active", "completed"):
            with self.subTest(status=status):
                client = _Client(rows=[{"tmdb_id": "101", "media_type": "tv", "status": status}])
                stats, _ = self._missing(client, {"restore_cancelled_subscriptions": True})
                self.assertEqual((stats["added"], stats["skipped"]), (0, 1))
                self.assertFalse(client.additions)

    def test_never_subscribed_new_work_is_still_added_and_deduplicated(self):
        client = _Client()
        items = [{"tmdb_id": "101", "media_type": "tv", "title": "New work"}] * 2
        stats, titles = self._missing(client, items=items)
        self.assertEqual((stats["added"], stats["skipped"]), (1, 1))
        self.assertEqual(titles, ["New work(缺集)"])
        self.assertEqual(len(client.additions), 1)

    def test_confirmed_add_persists_ownership_and_protects_next_round(self):
        first = _Client()
        stats, _ = self._missing(first)
        handled = core._merge_missing_history({}, stats)
        self.assertTrue(handled["tv:101"]["created_by_plugin"])
        second = _Client()
        stats, _ = self._missing(second, {"_owned_subscriptions": state.owned_identities(handled)})
        self.assertEqual((stats["added"], stats["skipped"]), (0, 1))
        self.assertFalse(second.additions)

    def test_missing_add_carries_candidate_title(self):
        client = _Client()
        self._missing(client)
        self.assertEqual(client.add_titles, ["Example series"])

    def test_manual_removal_still_overrides_enabled_restore(self):
        client = _Client()
        stats, _ = self._missing(client, {"restore_cancelled_subscriptions": True, "_removed_subscriptions": {"tv:101": {}}})
        self.assertEqual((stats["added"], stats["skipped"]), (0, 1))
        self.assertFalse(client.additions)

    def test_list_failure_leaves_candidates_unprocessed(self):
        client = _Client()
        client.list_subscriptions = Mock(side_effect=NextFindResponseError("offline failure"))
        stats, _ = self._missing(client)
        self.assertEqual(stats["added"], 0)
        self.assertEqual(stats["unprocessed"], 1)
        self.assertTrue(stats["error"])
        self.assertFalse(client.additions)

    def test_auth_failure_stops_remaining_missing_writes(self):
        client = _Client(add_result=NextFindAuthError("access denied"))
        items = [{"tmdb_id": str(value), "media_type": "tv"} for value in (101, 102)]
        stats, _ = self._missing(client, items=items)
        self.assertTrue(stats["auth_error"])
        self.assertEqual(stats["unprocessed"], 1)
        self.assertEqual(len(client.additions), 1)

    def test_failed_add_is_not_recorded_as_successful_history(self):
        client = _Client(add_result=(False, "upstream unavailable"))
        stats, titles = self._missing(client)
        self.assertEqual((stats["added"], stats["failed"]), (0, 1))
        self.assertEqual(titles, [])
        self.assertEqual(core._merge_missing_history({}, stats), {})

    def test_cancellation_before_missing_phase_does_no_requests(self):
        client, event = _Client(), threading.Event()
        event.set()
        stats, _ = self._missing(client, event=event)
        self.assertEqual(stats["unprocessed"], 1)
        self.assertEqual(client.calls, [])

    def test_cancellation_after_confirmed_add_preserves_only_confirmed_result(self):
        client, event = _Client(), threading.Event()
        client.on_add = event.set
        items = [{"tmdb_id": str(value), "media_type": "tv"} for value in (101, 102)]
        stats, _ = self._missing(client, items=items, event=event)
        self.assertEqual((stats["added"], stats["unprocessed"]), (1, 1))
        self.assertEqual(len(client.additions), 1)
        self.assertEqual([item["tmdb_id"] for item in stats["added_items"]], ["101"])


class AddPayloadTests(_Offline):
    def _add(self, media_type="tv", **kwargs):
        client = NextFindClient("http://nf.invalid", "offline-key")
        captured = {}

        def fake_post(path, body):
            captured["path"], captured["body"] = path, body
            return {"status": "success"}

        client._post = fake_post
        ok, _ = client.add("101", media_type, **kwargs)
        self.assertTrue(ok)
        self.assertEqual(captured["path"], "/subscriptions/add")
        return captured["body"]

    def test_known_title_is_sent_with_trimmed_value(self):
        self.assertEqual(self._add(season=2, title="  Example series  "),
                         {"tmdb_id": "101", "media_type": "tv", "season": 2, "title": "Example series"})

    def test_blank_or_missing_title_is_not_sent(self):
        for title in (None, "", "   ", 0, []):
            with self.subTest(title=title):
                self.assertEqual(self._add(title=title), {"tmdb_id": "101", "media_type": "tv"})

    def test_movie_does_not_send_season(self):
        self.assertEqual(self._add("movie", season=2, title="Example movie"),
                         {"tmdb_id": "101", "media_type": "movie", "title": "Example movie"})


class RoundHistoryHandoffTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_is_read_before_and_passed_into_missing_worker(self):
        handled = {"tv:101:s1": _record(status="exists")}
        cfg = {"api_url": "https://invalid.example", "api_key": "offline", "auto_subscribe_missing": True}
        context = SimpleNamespace(log=Mock())
        captured = {}

        async def stop_at_missing(ctx, effective, *args):
            captured.update(effective)
            raise asyncio.CancelledError

        def get_state(key, default=None):
            return deepcopy(handled) if key == "handled" else default

        with patch.object(core, "_run_lock", asyncio.Lock()), \
             patch.object(core, "_sync_workers", set()), \
             patch.object(core, "_effective_cfg", return_value=cfg), \
             patch.object(core, "_state_get", side_effect=get_state), \
             patch.object(core, "_run_missing_phase", new=AsyncMock(side_effect=stop_at_missing)):
            with self.assertRaises(asyncio.CancelledError):
                await core._run_round(context, "offline", threading.Event())
        self.assertEqual(captured["_owned_subscriptions"], {("tv", "101")})


if __name__ == "__main__":
    unittest.main()

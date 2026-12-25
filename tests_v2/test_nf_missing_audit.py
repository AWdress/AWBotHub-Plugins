"""Offline audit regressions for local Emby/TMDB missing-episode decisions."""
from __future__ import annotations

from copy import deepcopy
from datetime import date
import socket
import threading
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.auto_subscribe import _emby_missing as missing, core


TODAY = date(2026, 6, 15)
CFG = {"emby_server": "http://emby.invalid", "emby_api_key": "offline-emby",
       "tmdb_key": "offline-tmdb", "missing_air_delay_days": 1}


def _series(item_id="show1", tmdb_id="101", **updates):
    return {"Id": item_id, "Type": "Series", "Name": "离线测试剧",
            "ProviderIds": {"Tmdb": tmdb_id}, "LocationType": "FileSystem", **updates}


def _local(item_id="ep1", *, owner="show1", season=1, episode=1, **updates):
    return {"Id": item_id, "Type": "Episode", "SeriesId": owner,
            "ParentIndexNumber": season, "IndexNumber": episode,
            "LocationType": "FileSystem", "Path": "X:/offline/show.mkv", **updates}


def _aired(number, air_date="2020-01-01", season=1):
    return {"id": season * 10000 + number, "season_number": season,
            "episode_number": number, "air_date": air_date}


class _Response:
    status_code = 200

    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return deepcopy(self.payload)


class _InventoryHttp:
    """A server may return fewer records than its requested Limit."""

    def __init__(self, series, episodes, *, cap=5000, alter=None):
        self.rows = {"Series": series, "Episode": episodes}
        self.cap, self.alter, self.calls = cap, alter, []

    async def get(self, url, **kwargs):
        if url != "http://emby.invalid/emby/Items":
            raise AssertionError("unexpected HTTP route; real HTTP is forbidden")
        params = kwargs["params"]
        kind, start = params["IncludeItemTypes"], params["StartIndex"]
        self.calls.append((kind, start, params["Fields"]))
        rows = self.rows[kind]
        payload = {"Items": rows[start:start + self.cap], "TotalRecordCount": len(rows)}
        if self.alter:
            payload = self.alter(kind, start, payload)
        return _Response(payload)


class _Tmdb:
    def __init__(self, seasons, *, unavailable=()):
        self.seasons, self.unavailable, self.calls = seasons, set(unavailable), []

    async def __call__(self, http, key, path, *, append=None):
        self.calls.append((path, tuple(append or ())))
        if path == "/tv/101":
            payload = {"id": 101, "name": "离线测试剧", "first_air_date": "2001-01-01",
                       "status": "Returning Series", "seasons": [
                           {"season_number": number, "episode_count": len(rows),
                            "air_date": rows[0].get("air_date") if rows else None}
                           for number, rows in self.seasons.items()
                       ]}
            for number in append or ():
                if number in self.seasons and number not in self.unavailable:
                    payload[f"season/{number}"] = {
                        "season_number": number, "episodes": self.seasons[number],
                    }
            return deepcopy(payload)
        prefix = "/tv/101/season/"
        if path.startswith(prefix):
            number = int(path[len(prefix):])
            if number in self.unavailable:
                raise missing.LibraryScanError("TMDB 请求失败（HTTP 404）", status_code=404)
            return {"season_number": number, "episodes": deepcopy(self.seasons[number])}
        raise AssertionError("unexpected TMDB route; real HTTP is forbidden")


class _Offline:
    def setUp(self):
        super().setUp()
        for target, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"),
                             (socket, "create_connection"), (socket, "getaddrinfo"),
                             (socket, "gethostbyname"), (socket, "gethostbyname_ex")):
            guard = patch.object(target, name, side_effect=AssertionError("external socket/DNS forbidden"))
            guard.start()
            self.addCleanup(guard.stop)


class LocalCoverageAuditTests(_Offline, unittest.TestCase):
    def test_multi_episode_files_and_versions_merge_by_tmdb_and_season(self):
        shows = [_series(), _series("show2")]
        episodes = [_local(IndexNumberEnd=3), _local("other-version", owner="show2", episode=2),
                    _local("s2", owner="show2", season=2, episode=1)]
        groups, unknown = missing._local_groups(shows, episodes)
        self.assertEqual(unknown, 0)
        self.assertEqual(set(groups), {"101"})
        self.assertEqual(groups["101"]["local"], {1: {1, 2, 3}, 2: {1}})
        self.assertFalse(groups["101"]["unknown"])

    def test_virtual_missing_and_special_episodes_do_not_count_as_local(self):
        episodes = [_local(), _local("virtual", episode=2, LocationType="Virtual"),
                    _local("missing", episode=3, IsMissing=True),
                    _local("virtual-flag", episode=4, IsVirtualItem="true"),
                    _local("special", season=0, episode=99)]
        groups, _ = missing._local_groups([_series()], episodes)
        self.assertEqual(groups["101"]["local"], {1: {1}})
        self.assertFalse(groups["101"]["unknown"])

    def test_unknown_season_episode_range_or_locality_blocks_that_show(self):
        cases = [dict(ParentIndexNumber=None), dict(IndexNumber=None), dict(IndexNumberEnd=0),
                 dict(IndexNumberEnd=1002), dict(LocationType="", Path=""), dict(IndexNumber=True)]
        for updates in cases:
            with self.subTest(updates=updates):
                groups, _ = missing._local_groups([_series()], [_local(**updates)])
                self.assertTrue(groups["101"]["unknown"])

    def test_unknown_and_virtual_series_cannot_establish_tmdb_ownership(self):
        shows = [_series("unmatched", ProviderIds={}), _series("virtual", LocationType="Virtual")]
        groups, unknown = missing._local_groups(shows, [_local(owner="unmatched")])
        self.assertEqual(groups, {})
        self.assertEqual(unknown, 2)


class MissingScanAuditTests(_Offline, unittest.IsolatedAsyncioTestCase):
    async def _scan(self, http, tmdb, **cfg):
        with patch.object(missing, "_tmdb_get", new=tmdb), \
                patch.object(missing, "_now_date", return_value=TODAY), \
                patch.object(missing, "_INVENTORY_RETRY_DELAYS", (0, 0)):
            return await missing.scan_missing({**CFG, **cfg}, http)

    async def test_only_aired_episodes_outside_buffer_are_missing(self):
        episodes = [_aired(1, "2026-06-13"), _aired(2, "2026-06-14"),
                    _aired(3, "2026-06-15"), _aired(4, "2026-06-16"),
                    _aired(5, None), _aired(6, "2026-99-99")]
        tmdb = _Tmdb({0: [_aired(1, season=0)], 1: episodes})
        result = await self._scan(_InventoryHttp([_series()], [_local()]), tmdb)
        self.assertEqual(result["items"][0]["missing_by_season"], {1: [2]})
        self.assertEqual(result["missing_episodes"], 1)
        self.assertEqual(result["error"], "")
        self.assertNotIn(("/tv/101/season/0", ()), tmdb.calls)

    async def test_zero_buffer_includes_today_but_never_future_episodes(self):
        tmdb = _Tmdb({1: [_aired(1, "2026-06-15"), _aired(2, "2026-06-16")]})
        result = await self._scan(_InventoryHttp([_series()], []), tmdb, missing_air_delay_days=0)
        self.assertEqual(result["items"][0]["missing_by_season"], {1: [1]})

    async def test_same_episode_number_in_another_season_does_not_hide_gap(self):
        http = _InventoryHttp([_series()], [_local(), _local("s2e2", season=2, episode=2)])
        result = await self._scan(http, _Tmdb({1: [_aired(1), _aired(2)]}))
        self.assertEqual(result["items"][0]["missing_by_season"], {1: [2]})

    async def test_old_show_new_season_is_checked_despite_ranking_minimum_year(self):
        tmdb = _Tmdb({1: [_aired(1, "2001-01-01")], 2: [_aired(1, "2026-06-01", season=2)]})
        result = await self._scan(_InventoryHttp([_series()], [_local()]), tmdb, min_year=2026)
        self.assertEqual(result["items"][0]["missing_by_season"], {2: [1]})

    async def test_unknown_local_numbering_is_skipped_before_tmdb_lookup(self):
        tmdb = _Tmdb({1: [_aired(1), _aired(2)]})
        result = await self._scan(_InventoryHttp([_series()], [_local(ParentIndexNumber=None)]), tmdb)
        self.assertEqual(result["unknown"], 1)
        self.assertEqual(result["items"], [])
        self.assertEqual(tmdb.calls, [])

    async def test_capped_pages_use_actual_page_length_and_cover_every_episode(self):
        http = _InventoryHttp([_series()], [_local("a"), _local("b", episode=2), _local("c", episode=3)], cap=1)
        result = await self._scan(http, _Tmdb({1: [_aired(1), _aired(2), _aired(3)]}))
        self.assertEqual(result["items"], [])
        self.assertEqual(result["complete"], 1)
        self.assertEqual([start for kind, start, fields in http.calls if kind == "Episode" and fields], [0, 1, 2])

    async def test_duplicate_or_prematurely_empty_episode_pages_abort_before_tmdb(self):
        def early_empty(kind, start, payload):
            if kind == "Episode" and start == 1:
                payload["Items"] = []
            return payload

        cases = [
            _InventoryHttp([_series()], [_local(), _local()], cap=1),
            _InventoryHttp([_series()], [_local(), _local("b", episode=2)], cap=1, alter=early_empty),
        ]
        for http in cases:
            with self.subTest(http=http):
                tmdb = _Tmdb({1: [_aired(1), _aired(2)]})
                result = await self._scan(http, tmdb)
                self.assertTrue(result["error"])
                self.assertEqual(result["items"], [])
                self.assertEqual(tmdb.calls, [])

    async def test_persistent_page_total_changes_never_produce_missing_candidates(self):
        def changing_total(kind, start, payload):
            if kind == "Episode" and start == 1:
                payload["TotalRecordCount"] += 1
            return payload

        http = _InventoryHttp([_series()], [_local(), _local("b", episode=2)], cap=1, alter=changing_total)
        tmdb = _Tmdb({1: [_aired(1), _aired(2)]})
        result = await self._scan(http, tmdb)
        self.assertIn("连续 3 次", result["error"])
        self.assertEqual(result["items"], [])
        self.assertEqual(tmdb.calls, [])

    async def test_season_404_is_failed_comparison_not_empty_local_library(self):
        tmdb = _Tmdb({1: [_aired(1)], 2: [_aired(1, "2026-06-01", season=2)]}, unavailable={2})
        result = await self._scan(_InventoryHttp([_series()], [_local()]), tmdb)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["complete"], 0)
        self.assertEqual(result["tmdb_unavailable"], 0)
        self.assertIn("404", result["scan_errors"][0]["reason"])

    async def test_inventory_failure_does_not_reach_nf_subscription_phase(self):
        scan = {"items": [], "error": "Emby 分页提前结束", "scanned": 1,
                "matched": 0, "complete": 0, "unknown": 0, "missing_episodes": 0,
                "failed": 0, "unprocessed": 0, "timed_out": False, "tmdb_unavailable": 0}
        ctx = SimpleNamespace(http=object(), log=Mock(), storage=None)
        with patch.object(missing, "scan_missing", new=AsyncMock(return_value=scan)), \
                patch.object(core, "_subscribe_missing_round") as subscribe, \
                patch.object(core, "_nf_client", side_effect=AssertionError("real NF forbidden")):
            stats, titles = await core._run_missing_phase(ctx, {}, threading.Event(), monotonic() + 30, {})
        subscribe.assert_not_called()
        self.assertEqual(stats["added"], 0)
        self.assertEqual(titles, [])
        self.assertTrue(stats["error"])


class MissingSubscriptionAuditTests(_Offline, unittest.TestCase):
    def _subscribe(self, *, rows=(), items=None, cfg=None, add_result=(True, "offline only")):
        client = Mock()
        client.list_subscriptions.return_value = list(rows)
        client.add.return_value = add_result
        items = items if items is not None else [
            {"tmdb_id": "101", "media_type": "tv", "title": "离线测试剧", "missing_by_season": {2: [1]}},
        ]
        with patch.object(core, "_nf_client", return_value=client):
            stats, titles = core._subscribe_missing_round(cfg or {}, items)
        return stats, titles, client

    def test_unavailable_subscription_list_cannot_authorize_nf_add(self):
        client = Mock()
        client.list_subscriptions.side_effect = RuntimeError("offline subscription-list failure")
        with patch.object(core, "_nf_client", return_value=client):
            stats, titles = core._subscribe_missing_round({}, [{"tmdb_id": "101", "media_type": "tv"}])
        client.add.assert_not_called()
        self.assertEqual(stats["added"], 0)
        self.assertEqual(stats["unprocessed"], 1)
        self.assertEqual(titles, [])

    def test_same_show_in_multiple_missing_seasons_adds_once(self):
        client = Mock()
        client.list_subscriptions.return_value = []
        client.add.return_value = (True, "offline only")
        items = [{"tmdb_id": "101", "media_type": "tv", "title": "离线测试剧", "missing_by_season": {season: [1]}}
                 for season in (1, 2)]
        with patch.object(core, "_nf_client", return_value=client):
            stats, titles = core._subscribe_missing_round({}, items)
        client.add.assert_called_once_with("101", "tv", None, title="离线测试剧")
        self.assertEqual(stats["added"], 1)
        self.assertEqual(stats["skipped"], 1)
        self.assertEqual(titles, ["离线测试剧(缺集)"])

    def test_confirmed_missing_is_not_blocked_by_ranking_filters_or_library_presence(self):
        items = [{"tmdb_id": "101", "media_type": "tv", "title": "离线测试剧",
                  "year": "2001", "is_in_library": True, "_vote_average": 0,
                  "missing_by_season": {2: [1]}}]
        stats, _, client = self._subscribe(items=items, cfg={
            "min_year": 2026, "min_vote": 9, "min_popularity": 10000, "media_type": "movie",
        })
        client.add.assert_called_once_with("101", "tv", None, title="离线测试剧")
        self.assertEqual(stats["added"], 1)

    def test_legacy_missing_limit_does_not_truncate_confirmed_candidates(self):
        items = [{"tmdb_id": str(value), "media_type": "tv"} for value in (101, 102, 103)]
        stats, _, client = self._subscribe(items=items, cfg={"auto_subscribe_missing_limit": 1})
        self.assertEqual(client.add.call_count, 3)
        self.assertEqual(stats["added"], 3)
        self.assertEqual(stats["unprocessed"], 0)

    def test_active_or_completed_season_one_protects_whole_show_from_duplicate_add(self):
        for status in ("active", "completed"):
            with self.subTest(status=status):
                stats, _, client = self._subscribe(rows=[{
                    "tmdb_id": "101", "media_type": "tv", "season": 1, "status": status,
                }], cfg={"restore_cancelled_subscriptions": True})
                client.add.assert_not_called()
                self.assertEqual(stats["skipped"], 1)

    def test_cancelled_status_needs_restore_option_before_add(self):
        for restore in (False, True):
            with self.subTest(restore=restore):
                stats, _, client = self._subscribe(rows=[{
                    "tmdb_id": "101", "media_type": "tv", "status": "cancelled", "is_subscribed": False,
                }], cfg={"restore_cancelled_subscriptions": restore})
                self.assertEqual(client.add.call_count, int(restore))
                self.assertEqual(stats["skipped"], int(not restore))

    def test_unknown_or_contradictory_live_status_aborts_entire_batch(self):
        for updates in ({"status": "unknown-new-status"}, {"status": "active", "is_subscribed": False},
                        {"status": "completed", "is_subscribed": True}, {"status": "active", "sub_status": "cancelled"}):
            with self.subTest(updates=updates):
                stats, _, client = self._subscribe(rows=[{
                    "tmdb_id": "999", "media_type": "tv", **updates,
                }])
                client.add.assert_not_called()
                self.assertEqual(stats["unprocessed"], 1)
                self.assertTrue(stats["error"])

    def test_conflicting_live_identity_aliases_cannot_authorize_add(self):
        cases = [
            ({"tmdb_id": "101", "tmdbId": "102", "media_type": "tv"}, "102"),
            ({"tmdb_id": "101", "media_type": "movie", "raw_type": "tv"}, "101"),
        ]
        for row, candidate_id in cases:
            with self.subTest(row=row):
                stats, titles, client = self._subscribe(
                    rows=[{**row, "status": "active"}],
                    items=[{"tmdb_id": candidate_id, "media_type": "tv", "missing_by_season": {2: [1]}}],
                )
                client.add.assert_not_called()
                self.assertEqual(stats["added"], 0)
                self.assertEqual(stats["unprocessed"], 1)
                self.assertIn("冲突", stats["error"])
                self.assertEqual(titles, [])

    def test_subscription_record_id_is_not_accepted_as_tmdb_identity(self):
        stats, _, client = self._subscribe(rows=[{"id": "555", "media_type": "tv", "status": "active"}])
        client.add.assert_not_called()
        self.assertEqual(stats["unprocessed"], 1)
        self.assertTrue(stats["error"])

    def test_agreeing_identity_aliases_still_deduplicate(self):
        stats, _, client = self._subscribe(rows=[{
            "tmdb_id": "00101", "tmdbId": 101, "media_type": "tv", "raw_type": "series", "status": "active",
        }])
        client.add.assert_not_called()
        self.assertEqual((stats["skipped"], stats["failed"]), (1, 0))

    def test_movie_with_same_numeric_tmdb_id_does_not_block_tv_missing_candidate(self):
        stats, _, client = self._subscribe(rows=[{"tmdb_id": "101", "media_type": "movie", "status": "active"}])
        client.add.assert_called_once_with("101", "tv", None, title="离线测试剧")
        self.assertEqual(stats["added"], 1)

    def test_server_reports_concurrent_subscription_as_skip_without_ownership_history(self):
        stats, titles, client = self._subscribe(add_result=(False, "already subscribed"))
        client.add.assert_called_once()
        self.assertEqual((stats["added"], stats["skipped"], stats["failed"]), (0, 1, 0))
        self.assertEqual(stats["added_items"], [])
        self.assertEqual(titles, [])

    def test_ambiguous_add_timeout_does_not_retry_same_work_in_other_season(self):
        client = Mock()
        client.list_subscriptions.return_value = []
        client.add.side_effect = TimeoutError("offline ambiguous mutation outcome")
        items = [{"tmdb_id": "101", "media_type": "tv", "missing_by_season": {season: [1]}}
                 for season in (1, 2)]
        cfg = {}
        with patch.object(core, "_nf_client", return_value=client):
            stats, titles = core._subscribe_missing_round(cfg, items)
        client.add.assert_called_once()
        self.assertEqual((stats["added"], stats["skipped"], stats["failed"]), (0, 1, 1))
        self.assertEqual(cfg["_round_attempted"], {("tv", "101")})
        self.assertEqual(titles, [])


if __name__ == "__main__":
    unittest.main()

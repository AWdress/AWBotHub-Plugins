"""Offline regressions for NF recognition and the latest actually aired TV year."""
from __future__ import annotations

from copy import deepcopy
from datetime import date
import json
import socket
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from plugins_v2.auto_subscribe import _pipeline as pipeline
from plugins_v2.auto_subscribe._models import (
    RankMediaItem, STATUS_ALREADY, STATUS_FILTERED, STATUS_SUBSCRIBED,
)
from plugins_v2.auto_subscribe._tmdb_recognition import TmdbRecognition


TODAY = date(2026, 6, 15)
TITLE = "Example series"


def _candidate(*, media_type="tv", year="2001", **updates):
    return {
        "id": "101", "raw_type": media_type, "title": TITLE, "year": year,
        "is_in_library": False, "is_subscribed": False, **updates,
    }


def _item(*, title=TITLE, media_type="tv", year="2001", season=None, **metadata):
    return RankMediaItem(
        title=title, type_hint=media_type, year=year, season=season,
        source_meta={"source": "offline", **metadata},
    )


def _episode(air_date, *, season=3, number=1):
    return {
        "id": season * 100 + number, "season_number": season,
        "episode_number": number, "air_date": air_date,
    }


def _tv(*, latest="2026-06-01", latest_season=3, **updates):
    return {
        "id": 101, "name": TITLE, "first_air_date": "2001-01-01",
        "last_air_date": latest,
        "last_episode_to_air": _episode(latest, season=latest_season),
        "seasons": [
            {"id": 1, "season_number": 1, "air_date": "2001-01-01"},
            {"id": 2, "season_number": 2, "air_date": "2025-01-01"},
            {"id": 3, "season_number": 3, "air_date": "2026-01-01"},
        ],
        **updates,
    }


def _season(number, *episodes, **updates):
    return {
        "id": number, "season_number": number,
        "air_date": episodes[0].get("air_date") if episodes else None,
        "episodes": list(episodes), **updates,
    }


def _series_http(*shows):
    routes = {}
    for show in shows:
        routes[f"/tv/{show['id']}"] = show
        for row in show.get("seasons", []):
            number = row["season_number"]
            routes[f"/tv/{show['id']}/season/{number}"] = _season(
                number, _episode(row.get("air_date"), season=number),
                id=row.get("id", number), name=row.get("name", ""),
            )
    return _HTTP(routes)


def _summary(number, name, air_date="2026-03-01"):
    return {"id": number, "season_number": number, "name": name, "air_date": air_date}


class _AI:
    def __init__(self, title, *, season=2, media_type="tv"):
        self.title, self.season, self.media_type = title, season, media_type
        self.calls = []

    def is_available(self, capability):
        return capability == "text"

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return json.dumps({"title": self.title, "media_type": self.media_type, "season": self.season})


class _Response:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data
        return deepcopy(self.data)


class _HTTP:
    """Only these local fixtures may answer a TMDB request."""

    def __init__(self, routes=None):
        self.routes = dict(routes or {})
        self.calls = []

    def get(self, url, **kwargs):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "api.themoviedb.org":
            raise AssertionError(f"unexpected external request: {url}")
        path = parsed.path.removeprefix("/3")
        self.calls.append((path, deepcopy(kwargs)))
        if path not in self.routes:
            raise AssertionError(f"missing offline TMDB fixture: {path}")
        result = self.routes[path]
        if isinstance(result, Exception):
            raise result
        return result if isinstance(result, _Response) else _Response(result)

    @property
    def paths(self):
        return [path for path, _ in self.calls]


class _NF:
    def __init__(self, rows=None, queries=None):
        self.rows = [_candidate()] if rows is None else rows
        self.queries = queries
        self.calls = []
        self.add_titles = []

    def search(self, query, media_type=None):
        self.calls.append(("search", query, media_type))
        return deepcopy(self.queries.get(query, []) if self.queries is not None else self.rows)

    def add(self, tmdb_id, media_type, season=None, title=None):
        self.calls.append(("add", str(tmdb_id), media_type, season))
        self.add_titles.append(title)
        return True, "offline success"

    def list_subscriptions(self):
        self.calls.append(("list",))
        return []

    @property
    def additions(self):
        return [call for call in self.calls if call[0] == "add"]


class NFYearRecognitionTests(unittest.TestCase):
    def setUp(self):
        for target, name in (
            (socket.socket, "connect"), (socket.socket, "connect_ex"),
            (socket.socket, "sendto"), (socket, "create_connection"),
            (socket, "getaddrinfo"),
        ):
            guard = patch.object(target, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def _cfg(self, http, **updates):
        return {"tmdb_key": "offline-test-key", "_platform_http": http, "_today": TODAY, **updates}

    def _process(self, client=None, item=None, *, http=None, cfg=None, min_year=2026, handled=None):
        client = client if client is not None else _NF()
        http = http if http is not None else _HTTP({"/tv/101": _tv()})
        cfg = cfg if cfg is not None else self._cfg(http)
        outcome = pipeline._process_item(
            client, item if item is not None else _item(),
            pipeline.Filters(min_year=min_year), handled if handled is not None else {}, cfg,
        )
        return outcome, client, http

    def _run(self, client, items, cfg, *, handled=None):
        provider = SimpleNamespace(provider_name="Offline", fetch=lambda options: items)
        with patch.object(pipeline, "NextFindClient", return_value=client), \
             patch.object(pipeline, "_source_options", return_value=[("offline", {})]), \
             patch.object(pipeline, "get_provider", return_value=provider):
            return pipeline.run({"min_year": 2026, **cfg}, handled or {}, {})

    def test_tv_2001_premiere_does_not_prefilter_2026_latest_episode(self):
        (status, _, _), client, http = self._process()
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", None)])
        self.assertIn("/tv/101", http.paths)

    def test_plain_current_or_original_source_year_allows_old_tv_airing_in_2026(self):
        for source_year in ("2026", "2001"):
            with self.subTest(source_year=source_year):
                client = _NF(rows=[_candidate(year="2001")])
                http = _HTTP({"/tv/101": _tv(first_air_date="2001-01-01", latest="2026-06-01")})
                (status, _, _), _, _ = self._process(
                    client, _item(year=source_year), http=http,
                )
                self.assertEqual(status, STATUS_SUBSCRIBED)
                self.assertEqual(client.additions, [("add", "101", "tv", None)])
                self.assertEqual(http.paths.count("/tv/101"), 1)

    def test_old_unqualified_source_year_cannot_subscribe_current_remake(self):
        client = _NF(rows=[_candidate(id="202", year="2026")])
        http = _HTTP({"/tv/202": _tv(id=202, first_air_date="2026-01-01", latest="2026-06-01")})
        (status, _, _), _, _ = self._process(client, _item(year="2001"), http=http)
        self.assertNotEqual(status, STATUS_SUBSCRIBED)
        self.assertFalse(client.additions)

    def test_old_unqualified_source_year_accepts_one_year_premiere_difference(self):
        client = _NF(rows=[_candidate(year="2002")])
        http = _HTTP({"/tv/101": _tv(first_air_date="2002-01-01", latest="2026-06-01")})
        (status, _, _), _, _ = self._process(client, _item(year="2001"), http=http)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", None)])

    def test_tmdb_remake_premiere_overrides_matching_but_wrong_nf_year(self):
        client = _NF(rows=[_candidate(id="202", year="2001")])
        http = _HTTP({"/tv/202": _tv(id=202, first_air_date="2020-01-01", latest="2026-06-01")})
        (status, _, _), _, _ = self._process(client, _item(year="2001"), http=http)
        self.assertNotEqual(status, STATUS_SUBSCRIBED)
        self.assertFalse(client.additions)

    def test_unknown_source_type_resolves_tv_before_year_filter(self):
        (status, _, _), client, _ = self._process(item=_item(media_type=None))
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", None)])

    def test_tv_latest_episode_from_previous_year_is_filtered(self):
        http = _HTTP({"/tv/101": _tv(latest="2025-12-31")})
        (status, _, _), client, _ = self._process(http=http)
        self.assertEqual(status, STATUS_FILTERED)
        self.assertFalse(client.additions)

    def test_episode_airing_today_counts_as_already_aired(self):
        http = _HTTP({"/tv/101": _tv(latest=TODAY.isoformat())})
        (status, _, _), client, _ = self._process(http=http)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(len(client.additions), 1)

    def test_future_last_episode_does_not_hide_real_2026_aired_episode(self):
        http = _HTTP({
            "/tv/101": _tv(latest="2026-12-31"),
            "/tv/101/season/3": _season(
                3, _episode("2026-05-01"), _episode("2026-12-31", number=2),
            ),
            "/tv/101/season/2": _season(2, _episode("2025-12-31", season=2)),
            "/tv/101/season/1": _season(1, _episode("2001-12-31", season=1)),
        })
        (status, _, _), client, _ = self._process(http=http)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(len(client.additions), 1)
        self.assertIn("/tv/101/season/3", http.paths)

    def test_future_episode_in_current_year_cannot_authorize_subscription(self):
        http = _HTTP({
            "/tv/101": _tv(latest="2026-12-31"),
            "/tv/101/season/3": _season(3, _episode("2026-12-31")),
            "/tv/101/season/2": _season(2, _episode("2025-12-31", season=2)),
            "/tv/101/season/1": _season(1, _episode("2001-12-31", season=1)),
        })
        client = _NF()
        result = self._run(client, [_item()], self._cfg(http))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)

    def test_explicit_season_uses_its_latest_episode_not_its_first_date(self):
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(
                2, _episode("2025-12-31", season=2),
                _episode("2026-02-01", season=2, number=2),
            ),
        })
        (status, _, _), client, _ = self._process(item=_item(season=2), http=http)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertIn("/tv/101/season/2", http.paths)

    def test_explicit_old_season_cannot_borrow_other_season_2026_episode(self):
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(2, _episode("2025-12-31", season=2)),
        })
        (status, _, _), client, _ = self._process(item=_item(season=2), http=http)
        self.assertEqual(status, STATUS_FILTERED)
        self.assertFalse(client.additions)
        self.assertNotIn("/tv/101/season/3", http.paths)

    def test_chinese_title_season_is_preserved_through_base_title_fallback(self):
        item = _item(title=TITLE + " 第2季")
        client = _NF(queries={TITLE: [_candidate()]})
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(2, _episode("2026-02-01", season=2)),
        })
        (status, _, _), _, _ = self._process(client, item, http=http)
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])

    def test_explicit_season_with_only_future_episodes_is_not_added(self):
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(2, _episode("2026-12-31", season=2)),
        })
        client = _NF()
        result = self._run(client, [_item(season=2)], self._cfg(http))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)

    def test_season_response_for_another_season_cannot_authorize_add(self):
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(3, _episode("2026-05-01", season=3)),
        })
        client = _NF()
        self._run(client, [_item(season=2)], self._cfg(http))
        self.assertFalse(client.additions)

    def test_movie_keeps_release_year_prefilter_and_does_not_query_tmdb(self):
        client, http = _NF(rows=[_candidate(media_type="movie")]), _HTTP()
        (status, _, _), _, _ = self._process(
            client, _item(media_type="movie"), http=http,
        )
        self.assertEqual(status, STATUS_FILTERED)
        self.assertEqual(client.calls, [])
        self.assertEqual(http.paths, [])

    def test_movie_uses_nf_release_year_when_source_year_unknown(self):
        for year, expected in (("2025", STATUS_FILTERED), ("2026", STATUS_SUBSCRIBED)):
            with self.subTest(year=year):
                client = _NF(rows=[_candidate(media_type="movie", year=year)])
                http = _HTTP()
                (status, _, _), _, _ = self._process(
                    client, _item(media_type="movie", year=None), http=http,
                )
                self.assertEqual(status, expected)
                self.assertEqual(len(client.additions), int(expected == STATUS_SUBSCRIBED))
                self.assertEqual(http.paths, [])

    def test_tv_year_filter_without_tmdb_credentials_fails_closed(self):
        for key in (None, "", "********"):
            with self.subTest(key=key):
                http, client = _HTTP({"/tv/101": _tv()}), _NF()
                result = self._run(client, [_item(year="2026")], self._cfg(http, tmdb_key=key))
                self.assertFalse(client.additions)
                self.assertFalse(result.added)
                self.assertEqual(http.paths, [])

    def test_missing_platform_http_does_not_fall_back_to_external_network(self):
        client = _NF()
        result = self._run(client, [_item(year="2026")], {"tmdb_key": "offline", "_today": TODAY})
        self.assertFalse(client.additions)
        self.assertFalse(result.added)

    def test_tmdb_http_failure_and_malformed_json_cannot_authorize_add(self):
        for response in (
            _Response({}, 503), TimeoutError("offline timeout"),
            _Response(ValueError("invalid JSON")),
        ):
            with self.subTest(response=type(response).__name__):
                http, client = _HTTP({"/tv/101": response}), _NF()
                result = self._run(client, [_item(year="2026")], self._cfg(http))
                self.assertFalse(client.additions)
                self.assertFalse(result.added)

    def test_invalid_tv_details_cannot_use_nf_year_as_fallback(self):
        for data in (
            [], {}, _tv(id=999),
            _tv(last_air_date="2026-99-99", last_episode_to_air=None, seasons=[]),
            _tv(last_air_date="2026-06-01", last_episode_to_air=None, seasons=[]),
        ):
            with self.subTest(data=data):
                http, client = _HTTP({"/tv/101": data}), _NF(rows=[_candidate(year="2026")])
                result = self._run(client, [_item(year="2026")], self._cfg(http))
                self.assertFalse(client.additions)
                self.assertFalse(result.added)

    def test_invalid_season_episode_data_cannot_use_whole_tv_year(self):
        for data in (
            {}, [], _season(2), _season(2, {"air_date": "2026-99-99"}),
            _season(2, _episode("2026-99-99", season=2)),
            _season(2, _episode("2026-05-01", season=3)),
        ):
            with self.subTest(data=data):
                http = _HTTP({"/tv/101": _tv(), "/tv/101/season/2": data})
                client = _NF()
                self._run(client, [_item(season=2, year="2026")], self._cfg(http))
                self.assertFalse(client.additions)

    def test_successful_tmdb_read_is_reused_across_source_year_thresholds(self):
        http = _HTTP({"/tv/101": _tv()})
        cfg, client = self._cfg(http), _NF()
        first, _, _ = self._process(client, http=http, cfg=cfg, min_year=2027)
        second, _, _ = self._process(client, http=http, cfg=cfg, min_year=2026)
        self.assertEqual(first[0], STATUS_FILTERED)
        self.assertEqual(second[0], STATUS_SUBSCRIBED)
        self.assertEqual(http.paths.count("/tv/101"), 1)
        self.assertEqual(len(client.additions), 1)

    def test_tmdb_failure_is_not_repeated_for_aliases_in_same_round(self):
        http = _HTTP({"/tv/101": _Response({}, 503)})
        client = _NF(rows=[_candidate(year="2026")])
        result = self._run(
            client, [_item(title=TITLE, year="2026"), _item(title="Example alias", year="2026")],
            self._cfg(http),
        )
        self.assertFalse(client.additions)
        self.assertFalse(result.added)
        self.assertEqual(http.paths.count("/tv/101"), 1)

    def test_season_cache_does_not_mix_different_requested_seasons(self):
        http = _HTTP({
            "/tv/101": _tv(),
            "/tv/101/season/2": _season(2, _episode("2025-12-31", season=2)),
            "/tv/101/season/3": _season(3, _episode("2026-05-01", season=3)),
        })
        cfg, client = self._cfg(http), _NF()
        first, _, _ = self._process(client, _item(season=2), http=http, cfg=cfg)
        second, _, _ = self._process(client, _item(season=3), http=http, cfg=cfg)
        self.assertEqual(first[0], STATUS_FILTERED)
        self.assertEqual(second[0], STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 3)])
        self.assertLessEqual(http.paths.count("/tv/101"), 1)
        self.assertEqual(http.paths.count("/tv/101/season/2"), 1)
        self.assertEqual(http.paths.count("/tv/101/season/3"), 1)

    def test_owned_old_history_remains_blocked_with_current_airing_year(self):
        history = {"tv:101:s1": {
            "tmdb_id": "101", "media_type": "tv", "title": TITLE,
            "status": "subscribed", "created_by_plugin": True,
        }}
        before = deepcopy(history)
        (status, _, _), client, _ = self._process(
            item=_item(season=3, tmdb_id="101"), handled=history,
        )
        self.assertEqual(status, STATUS_ALREADY)
        self.assertFalse(client.additions)
        self.assertEqual(history, before)

    def test_plain_text_without_year_filter_still_subscribes_without_tmdb(self):
        client, http = _NF(), _HTTP()
        (status, _, _), _, _ = self._process(
            client, _item(), http=http, cfg={"_today": TODAY}, min_year=0,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", None)])
        self.assertEqual(http.paths, [])

    def test_unmatched_plain_text_without_year_filter_remains_unrecognized(self):
        client, http = _NF(rows=[]), _HTTP()
        (status, _, _), _, _ = self._process(
            client, _item(), http=http, cfg={"_today": TODAY}, min_year=0,
        )
        self.assertNotEqual(status, STATUS_SUBSCRIBED)
        self.assertFalse(client.additions)
        self.assertEqual(http.paths, [])

    def test_numeric_season_titles_verify_original_or_base_query_results(self):
        for marker in (" 第2季", " Season2", " Season 2", " S02"):
            for match_original in (True, False):
                with self.subTest(marker=marker, original=match_original):
                    title = TITLE + marker
                    queries = {title if match_original else TITLE: [_candidate()]}
                    client = _NF(queries=queries)
                    http = _series_http(_tv(seasons=[_summary(2, "Season 2")]))
                    (status, _, _), _, _ = self._process(
                        client, _item(title=title), http=http, min_year=0,
                    )
                    self.assertEqual(status, STATUS_SUBSCRIBED)
                    self.assertEqual(client.additions, [("add", "101", "tv", 2)])
                    searches = [call[1] for call in client.calls if call[0] == "search"]
                    self.assertEqual(searches, [title] if match_original else [title, TITLE])
                    self.assertEqual(http.paths.count("/tv/101"), 1)

    def test_nonlist_search_aliases_do_not_break_valid_season_title(self):
        for aliases in (None, "ignored alias", {}, 12, ("Different Season 3",)):
            with self.subTest(aliases=aliases):
                client = _NF(queries={TITLE: [_candidate()]})
                http = _series_http(_tv(seasons=[_summary(2, "Season 2")]))
                (status, _, _), _, _ = self._process(
                    client, _item(title=TITLE + " Season2", search_titles=aliases),
                    http=http, min_year=0,
                )
                self.assertEqual(status, STATUS_SUBSCRIBED)
                self.assertEqual(client.additions, [("add", "101", "tv", 2)])

    def test_reader_season_requests_translations_through_platform_http(self):
        http = _series_http(_tv(seasons=[_summary(2, "Season 2")]))
        data = TmdbRecognition(self._cfg(http)).season("101", 2)
        self.assertEqual(data["season_number"], 2)
        self.assertEqual(http.paths, ["/tv/101/season/2"])
        params = http.calls[0][1]["params"]
        self.assertEqual(params["language"], "zh-CN")
        self.assertEqual(params["append_to_response"], "translations")

    def test_named_chapter_maps_to_tmdb_season_with_original_or_base_query(self):
        base, title = "示例节目", "示例节目：云海篇"
        for match_original in (True, False):
            with self.subTest(original=match_original):
                client = _NF(queries={title if match_original else base: [_candidate(title=base)]})
                http = _series_http(_tv(name=base, seasons=[_summary(2, "云海篇")]))
                (status, _, _), _, _ = self._process(
                    client, _item(title=title), http=http, min_year=0,
                )
                self.assertEqual(status, STATUS_SUBSCRIBED)
                self.assertEqual(client.additions, [("add", "101", "tv", 2)])
                self.assertEqual(http.paths.count("/tv/101"), 1)

    def test_named_chapter_can_use_localized_name_on_season_detail(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(_tv(name=base, seasons=[_summary(2, "Season 2")]))
        http.routes["/tv/101/season/2"]["name"] = "云海篇"
        client = _NF(queries={base: [_candidate(title=base)]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title), http=http, min_year=0,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertEqual(http.paths.count("/tv/101/season/2"), 1)

    def test_unmatched_chapter_never_becomes_whole_series_add(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(_tv(name=base, seasons=[_summary(2, "森林篇")]))
        client = _NF(queries={base: [_candidate(title=base)]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title), http=http, min_year=0,
        )
        self.assertNotEqual(status, STATUS_SUBSCRIBED)
        self.assertFalse(client.additions)

    def test_same_chapter_name_on_multiple_seasons_remains_ambiguous(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(_tv(name=base, seasons=[_summary(2, "云海篇"), _summary(3, "云海篇")]))
        client = _NF(queries={base: [_candidate(title=base)]})
        result = self._run(client, [_item(title=title)], self._cfg(http, min_year=0))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)

    def test_same_named_season_on_multiple_tv_candidates_does_not_choose_first(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(
            _tv(name=base, seasons=[_summary(2, "云海篇")]),
            _tv(id=202, name=base, seasons=[_summary(2, "云海篇")]),
        )
        client = _NF(queries={base: [_candidate(title=base), _candidate(id="202", title=base)]})
        result = self._run(client, [_item(title=title)], self._cfg(http, min_year=0))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)
        self.assertIn("/tv/101", http.paths)
        self.assertIn("/tv/202", http.paths)

    def test_fixed_tmdb_identity_cannot_be_replaced_by_matching_wrong_show(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(
            _tv(name=base, seasons=[_summary(2, "森林篇")]),
            _tv(id=202, name=base, seasons=[_summary(2, "云海篇")]),
        )
        client = _NF(queries={base: [_candidate(id="202", title=base), _candidate(title=base)]})
        result = self._run(client, [_item(title=title, tmdb_id="101")], self._cfg(http, min_year=0))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)
        self.assertIn("/tv/101", http.paths)
        self.assertNotIn("/tv/202", http.paths)

    def test_fixed_tmdb_identity_wins_over_other_matching_named_season(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(
            _tv(name=base, seasons=[_summary(2, "云海篇")]),
            _tv(id=202, name=base, seasons=[_summary(2, "云海篇")]),
        )
        client = _NF(queries={base: [_candidate(id="202", title=base), _candidate(title=base)]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title, tmdb_id="101"), http=http, min_year=0,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertNotIn("/tv/202", http.paths)

    def test_ai_cleaned_base_title_still_verifies_original_named_chapter(self):
        base, title, alias = "示例节目", "示例节目：云海篇", "AI alias"
        ai = _AI(alias)
        http = _series_http(_tv(name=base, seasons=[_summary(2, "云海篇")]))
        client = _NF(queries={alias: [_candidate(title=base)]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title), http=http,
            cfg=self._cfg(http, ai_assist_recognition=True, _platform_ai=ai), min_year=0,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertEqual(len(ai.calls), 1)
        self.assertEqual(http.paths.count("/tv/101"), 1)

    def test_ai_cleaning_cannot_erase_unmatched_original_chapter(self):
        base, title, alias = "示例节目", "示例节目：云海篇", "AI alias"
        ai = _AI(alias)
        http = _series_http(_tv(name=base, seasons=[_summary(2, "森林篇")]))
        client = _NF(queries={alias: [_candidate(title=base)]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title), http=http,
            cfg=self._cfg(http, ai_assist_recognition=True, _platform_ai=ai), min_year=0,
        )
        self.assertNotEqual(status, STATUS_SUBSCRIBED)
        self.assertFalse(client.additions)
        self.assertEqual(len(ai.calls), 1)
        self.assertIn("/tv/101", http.paths)

    def test_ai_numeric_season_cannot_override_original_season_marker(self):
        title, alias = TITLE + " Season 2", "AI alias"
        ai = _AI(alias, season=3)
        http = _series_http(_tv(seasons=[_summary(2, "Season 2"), _summary(3, "Season 3")]))
        client = _NF(queries={alias: [_candidate()]})
        result = self._run(
            client, [_item(title=title)],
            self._cfg(http, ai_assist_recognition=True, _platform_ai=ai, min_year=0),
        )
        self.assertFalse(client.additions)
        self.assertFalse(result.added)
        self.assertEqual(len(ai.calls), 1)

    def test_source_season_without_season_title_retains_no_tmdb_old_path(self):
        client, http = _NF(), _HTTP()
        (status, _, _), _, _ = self._process(
            client, _item(season=2), http=http, cfg={"_today": TODAY}, min_year=0,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertEqual(http.paths, [])

    def test_nearer_year_tv_remake_without_target_season_cannot_replace_continuing_show(self):
        title = TITLE + " Season 2"
        http = _series_http(
            _tv(seasons=[_summary(2, "Season 2")]),
            _tv(id=202, seasons=[_summary(1, "Season 1")]),
        )
        client = _NF(queries={TITLE: [_candidate(id="202", year="2026"), _candidate(year="2001")]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title, year="2026"), http=http,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertIn("/tv/202", http.paths)
        self.assertIn("/tv/101/season/2", http.paths)

    def test_existing_unrelated_remake_cannot_hide_correct_season_candidate(self):
        title = TITLE + " Season 2"
        for existing_flag in ("is_in_library", "is_subscribed"):
            with self.subTest(existing_flag=existing_flag):
                http = _series_http(
                    _tv(seasons=[_summary(2, "Season 2")]),
                    _tv(id=202, seasons=[_summary(1, "Season 1")]),
                )
                client = _NF(queries={TITLE: [
                    _candidate(id="202", year="2026", **{existing_flag: True}),
                    _candidate(year="2001"),
                ]})
                (status, _, _), _, _ = self._process(
                    client, _item(title=title, year="2026"), http=http,
                )
                self.assertEqual(status, STATUS_SUBSCRIBED)
                self.assertEqual(client.additions, [("add", "101", "tv", 2)])

    def test_nearer_year_tv_remake_with_wrong_chapter_cannot_replace_continuing_show(self):
        base, title = "示例节目", "示例节目：云海篇"
        http = _series_http(
            _tv(name=base, seasons=[_summary(2, "云海篇")]),
            _tv(id=202, name=base, seasons=[_summary(2, "森林篇")]),
        )
        client = _NF(queries={base: [
            _candidate(id="202", title=base, year="2026"), _candidate(title=base, year="2001"),
        ]})
        (status, _, _), _, _ = self._process(
            client, _item(title=title, year="2026"), http=http,
        )
        self.assertEqual(status, STATUS_SUBSCRIBED)
        self.assertEqual(client.additions, [("add", "101", "tv", 2)])
        self.assertEqual(http.paths.count("/tv/101/season/2"), 1)


if __name__ == "__main__":
    unittest.main()

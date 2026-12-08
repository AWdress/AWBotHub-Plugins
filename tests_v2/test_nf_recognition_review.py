"""Offline review regressions: metadata must only gate new subscriptions."""
from copy import deepcopy
import unittest

from plugins_v2.auto_subscribe._models import (
    STATUS_ALREADY, STATUS_FILTERED, STATUS_IN_LIBRARY, STATUS_SUBSCRIBED_EXISTS,
)
from tests_v2 import test_nf_year_recognition as fixtures


class RecognitionSkipReviewTests(unittest.TestCase):
    setUp = fixtures.NFYearRecognitionTests.setUp
    _cfg = fixtures.NFYearRecognitionTests._cfg
    _run = fixtures.NFYearRecognitionTests._run

    def _assert_skip(self, *, item, candidate=None, handled=None,
                     cfg_updates=None, expected):
        client = fixtures._NF(rows=[candidate or fixtures._candidate()])
        http = fixtures._HTTP()
        history = deepcopy(handled or {})
        result = self._run(
            client, [item],
            self._cfg(http, tmdb_key=None, **(cfg_updates or {})),
            handled=history,
        )
        self.assertEqual(result.stats["offline"], {expected: 1})
        self.assertFalse(client.additions)
        self.assertEqual(http.paths, [])
        if handled is not None:
            self.assertEqual(result.handled, handled)

    def test_subscribed_numbered_title_skips_without_tmdb(self):
        self._assert_skip(
            item=fixtures._item(title=fixtures.TITLE + " 第二季"),
            candidate=fixtures._candidate(is_subscribed=True),
            expected=STATUS_SUBSCRIBED_EXISTS,
        )

    def test_in_library_named_season_skips_without_tmdb(self):
        self._assert_skip(
            item=fixtures._item(title=fixtures.TITLE + "：海岛篇"),
            candidate=fixtures._candidate(is_in_library=True),
            expected=STATUS_IN_LIBRARY,
        )

    def test_owned_numbered_title_respects_disabled_restore_without_tmdb(self):
        self._assert_skip(
            item=fixtures._item(title=fixtures.TITLE + " 第二季"),
            handled={"tv:101:s1": {
                "title": fixtures.TITLE, "tmdb_id": "101", "status": "subscribed",
                "created_by_plugin": True,
            }},
            expected=STATUS_ALREADY,
        )

    def test_removed_numbered_title_skips_without_tmdb(self):
        self._assert_skip(
            item=fixtures._item(title=fixtures.TITLE + " 第二季"),
            cfg_updates={"_removed_subscriptions": {"tv:101": {"reason": "user"}}},
            expected=STATUS_FILTERED,
        )

    def test_new_numbered_title_still_fails_closed_without_tmdb(self):
        client = fixtures._NF()
        http = fixtures._HTTP()
        result = self._run(
            client, [fixtures._item(title=fixtures.TITLE + " 第二季")],
            self._cfg(http, tmdb_key=None),
        )
        self.assertFalse(client.additions)
        self.assertFalse(result.added)
        self.assertFalse(result.handled)
        self.assertEqual(http.paths, [])

    def test_old_source_year_cannot_select_a_different_premiere_remake(self):
        for source_year, candidate_year in (("2001", "2011"), ("2011", "2001")):
            with self.subTest(source_year=source_year, candidate_year=candidate_year):
                client = fixtures._NF(rows=[fixtures._candidate(year=candidate_year)])
                http = fixtures._HTTP({
                    "/tv/101": fixtures._tv(first_air_date=candidate_year + "-01-01"),
                })
                result = self._run(
                    client, [fixtures._item(year=source_year)], self._cfg(http),
                )
                self.assertFalse(client.additions)
                self.assertFalse(result.added)

    def test_plain_tv_matching_years_cannot_choose_between_distinct_identities(self):
        for years in (("2001", "2001"), ("2000", "2002")):
            with self.subTest(candidate_years=years):
                client = fixtures._NF(rows=[
                    fixtures._candidate(id="101", year=years[0]),
                    fixtures._candidate(id="202", year=years[1]),
                ])
                http = fixtures._HTTP({
                    "/tv/101": fixtures._tv(first_air_date=years[0] + "-01-01"),
                    "/tv/202": fixtures._tv(id=202, first_air_date=years[1] + "-01-01"),
                })
                result = self._run(
                    client, [fixtures._item(year="2001")], self._cfg(http),
                )
                self.assertFalse(client.additions)
                self.assertFalse(result.added)
                self.assertFalse(result.handled)
                self.assertEqual(http.paths, [])

    def test_duplicate_plain_tv_rows_cannot_hide_an_existing_subscription(self):
        client = fixtures._NF(rows=[
            fixtures._candidate(is_subscribed=False),
            fixtures._candidate(is_subscribed=True),
        ])
        http = fixtures._HTTP({"/tv/101": fixtures._tv()})
        result = self._run(client, [fixtures._item()], self._cfg(http))
        self.assertFalse(client.additions)
        self.assertFalse(result.added)


if __name__ == "__main__":
    unittest.main()

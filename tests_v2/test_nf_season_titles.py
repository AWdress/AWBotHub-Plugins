"""Offline regression checks for exact TMDB season-title evidence."""
from copy import deepcopy
import unittest

from plugins_v2.auto_subscribe._models import RankMediaItem
from plugins_v2.auto_subscribe._season_titles import (
    SeasonTitleConflict, base_queries, has_edition_title, requires_season_match,
    season_title_match, title_queries,
)


def _item(title="城市漫游", **kwargs):
    return RankMediaItem(title=title, **{"type_hint": "tv", **kwargs})


def _series(**updates):
    return {
        "id": 710, "name": "城市漫游", "original_name": "City Walk",
        "first_air_date": "2010-01-01", "media_type": "tv",
        "seasons": [
            {"season_number": 0, "name": "特别篇", "air_date": "2018-01-01"},
            {"season_number": 1, "name": "第 1 季", "air_date": "2020-01-01"},
            {"season_number": 2, "name": "海岛篇", "air_date": "2024-01-01"},
            {"season_number": 3, "name": "山川篇", "air_date": "2025-01-01"},
        ], **updates,
    }


class SeasonQueryTests(unittest.TestCase):
    def test_numeric_formats_keep_original_first(self):
        cases = {
            "城市漫游 第一季": 1, "城市漫游 第二季": 2,
            "城市漫游 第三季": 3, "城市漫游 第十一季": 11,
            "城市漫游 第二十一季": 21, "城市漫游 第一百零二季": 102,
            "城市漫游 第2季": 2, "城市漫游 Season 2": 2,
            "城市漫游 season02": 2, "城市漫游 S02": 2,
            "城市漫游S02": 2, "城市漫游 第〇季": 0,
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                queries, number = title_queries(_item(title))
                self.assertEqual(queries[:2], [title, "城市漫游"])
                self.assertEqual(number, expected)

    def test_unknown_can_parse_clear_marker_but_movie_retains_title(self):
        self.assertEqual(title_queries(_item("城市漫游 第二季", type_hint=None)),
                         (["城市漫游 第二季", "城市漫游"], 2))
        self.assertEqual(title_queries(_item("电影 第二季", type_hint="movie", season=2)),
                         (["电影 第二季"], None))
        self.assertEqual(title_queries(_item("S2000", type_hint=None)), (["S2000"], None))

    def test_source_season_zero_is_preserved(self):
        self.assertEqual(title_queries(_item("城市漫游 特别篇", season=0))[1], 0)
        self.assertTrue(requires_season_match(_item(season=0)))

    def test_conflicts_cannot_fall_back_to_whole_series(self):
        cases = [
            _item("城市漫游 第二季", season=3),
            _item("城市漫游 第二季 / 第三季"),
            _item("城市漫游 第二季", source_meta={"search_titles": ["City Walk S03"]}),
            _item("城市漫游 第十十季"),
            _item(season=True), _item(season=-1), _item(season="invalid"),
        ]
        for item in cases:
            with self.subTest(item=item):
                with self.assertRaises(SeasonTitleConflict):
                    title_queries(item)

    def test_mikan_parts_and_aliases_still_work(self):
        item = _item("Candy Caries 蛀在糖糖里", source_meta={
            "mikan_id": "55", "search_titles": ["虫歯ちゃん", "Candy Caries", None],
        })
        self.assertEqual(title_queries(item), (
            ["Candy Caries 蛀在糖糖里", "蛀在糖糖里", "Candy Caries", "虫歯ちゃん"], None,
        ))
        queries, number = title_queries(_item("City Walk S02 / 城市漫游 第二季", source_meta={"mikan_id": "1"}))
        self.assertEqual(queries[0], "City Walk S02 / 城市漫游 第二季")
        self.assertIn("城市漫游", queries)
        self.assertEqual(number, 2)

    def test_search_aliases_stay_bounded(self):
        queries, _ = title_queries(_item(source_meta={
            "search_titles": ["别名一", "别名二", "别名三", "别名四", "超出上限"],
        }))
        self.assertNotIn("超出上限", queries)
        self.assertLessEqual(len(queries), 8)

    def test_edition_helpers_are_generic_and_only_query_hints(self):
        for title, base in (("城市漫游海岛篇", "城市漫游"), ("奔跑吧生态篇", "奔跑吧"),
                            ("时光旅行：远方章", "时光旅行"), ("城市漫游特别季", "城市漫游")):
            with self.subTest(title=title):
                self.assertTrue(has_edition_title(title))
                self.assertTrue(requires_season_match(_item(title)))
                self.assertIn(base, base_queries(_item(title)))
                self.assertLessEqual(len(base_queries(_item(title))), 8)
        self.assertFalse(requires_season_match(_item()))
        self.assertEqual(base_queries(_item("城市漫游第二季")), [])

    def test_movie_and_unknown_chapter_titles_are_not_truncated(self):
        for media_type in ("movie", None):
            item = _item("人生四季诗篇", type_hint=media_type)
            self.assertEqual(base_queries(item), [])
            self.assertFalse(requires_season_match(item))
        self.assertEqual(base_queries(_item("城市漫游特别季", type_hint=None)), ["城市漫游"])
        self.assertTrue(requires_season_match(_item("城市漫游特别季", type_hint=None)))


class ExactSeasonEvidenceTests(unittest.TestCase):
    def test_exact_named_season_and_series_plus_name(self):
        detail = _series()
        for title in ("海岛篇", "城市漫游海岛篇", "城市漫游：海岛篇", "《城市漫游》 · 海岛篇"):
            with self.subTest(title=title):
                self.assertEqual(season_title_match(title, detail), 2)
        self.assertEqual(season_title_match("City Walk 海岛篇", detail), 2)

    def test_explicit_number_requires_correct_series_and_existing_season(self):
        for title in ("城市漫游第二季", "城市漫游 Season 2", "City Walk S02", "城市漫游第二季海岛篇"):
            with self.subTest(title=title):
                self.assertEqual(season_title_match(title, _series()), 2)
        for title in ("城市漫游第九季", "其他节目第二季", "城市漫游第十十季", "城市漫游第二季山川篇"):
            with self.subTest(title=title):
                self.assertIsNone(season_title_match(title, _series()))

    def test_supplied_season_is_checked_and_zero_remains_specials(self):
        self.assertEqual(season_title_match("城市漫游", _series(), season=2), 2)
        self.assertEqual(season_title_match("城市漫游特别篇", _series(), season=0), 0)
        self.assertEqual(season_title_match("城市漫游第0季", _series()), 0)
        for kwargs in ({"season": 3}, {"season": 0}, {"season": True}, {"season": -1}):
            self.assertIsNone(season_title_match("城市漫游第二季", _series(), **kwargs))

    def test_series_similarity_or_same_year_never_proves_a_season(self):
        for title in ("城市漫游", "城市漫游生态篇", "海岛", "城市漫游海岛特辑", "城市漫步海岛篇"):
            with self.subTest(title=title):
                self.assertIsNone(season_title_match(title, _series(), year=2024))

    def test_season_metadata_names_are_used_without_show_specific_rules(self):
        detail = _series(name="奔跑吧", original_name="Keep Running", seasons=[
            {"season_number": 12, "name": "生态篇", "air_date": "2024-01-01"},
        ])
        self.assertEqual(season_title_match("奔跑吧生态篇", detail), 12)
        self.assertIsNone(season_title_match("奔跑吧特别季", detail))

    def test_explicit_series_aliases_and_translations_are_exact(self):
        detail = _series(alternative_titles={"results": [{"title": "漫游城市"}]},
                         translations={"translations": [{"data": {"name": "City Journey"}}]})
        self.assertEqual(season_title_match("漫游城市海岛篇", detail), 2)
        self.assertEqual(season_title_match("CITY JOURNEY: 海岛篇", detail), 2)
        self.assertIsNone(season_title_match("Cheng Shi Man You 海岛篇", detail))

    def test_additional_season_detail_cannot_invent_a_series_season(self):
        details = [
            {"season_number": 2, "name": "Island Chapter", "air_date": "2024-01-01"},
            {"season_number": 9, "name": "未来篇", "air_date": "2026-01-01"},
        ]
        self.assertEqual(season_title_match("City Walk Island Chapter", _series(), details), 2)
        self.assertIsNone(season_title_match("城市漫游未来篇", _series(), details))

    def test_season_translations_add_exact_season_names(self):
        details = [{"season_number": 2, "translations": {"translations": [
            {"data": {"name": "Island Chapter"}},
        ]}}]
        self.assertEqual(season_title_match("City Walk Island Chapter", _series(), details), 2)

    def test_extra_season_details_with_conflicting_identity_are_ignored(self):
        detail = _series()
        detail["seasons"][2]["id"] = 222
        for updates in ({"show_id": 999}, {"series_id": 999}, {"tv_id": 999}, {"id": 333}):
            extra = [{"season_number": 2, "name": "外部篇", **updates}]
            self.assertIsNone(season_title_match("城市漫游外部篇", detail, extra))

    def test_duplicate_season_names_are_ambiguous(self):
        detail = _series()
        detail["seasons"].append({"season_number": 4, "name": "海岛篇", "air_date": "2024-01-01"})
        self.assertIsNone(season_title_match("城市漫游海岛篇", detail))

    def test_optional_year_checks_season_date_not_series_premiere(self):
        self.assertEqual(season_title_match("城市漫游海岛篇", _series(), year=2024), 2)
        for year in (2010, 2023, "unknown"):
            self.assertIsNone(season_title_match("城市漫游海岛篇", _series(), year=year))
        detail = _series()
        detail["seasons"][2].pop("air_date")
        self.assertIsNone(season_title_match("城市漫游海岛篇", detail, year=2024))
        detail["seasons"][2]["air_date"] = "2024-99-99"
        self.assertIsNone(season_title_match("城市漫游海岛篇", detail, year=2024))

    def test_non_tv_and_missing_metadata_are_rejected(self):
        for detail in ({"title": "城市漫游", "media_type": "movie"}, _series(media_type="movie"),
                       _series(raw_type="movie"), _series(seasons=None), _series(name="", original_name="")):
            self.assertIsNone(season_title_match("城市漫游海岛篇", detail))
        self.assertIsNone(season_title_match("城市漫游海岛篇", _series(), type_hint="movie"))

    def test_matching_does_not_mutate_tmdb_inputs(self):
        detail, extra = _series(), [{"season_number": 2, "name": "Island Chapter"}]
        before = deepcopy((detail, extra))
        season_title_match("城市漫游海岛篇", detail, extra)
        self.assertEqual((detail, extra), before)


if __name__ == "__main__":
    unittest.main()

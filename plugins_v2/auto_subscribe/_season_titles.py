"""Pure, conservative season-title hints; search words never prove a match.

The caller must verify the TMDB series identity and media type before passing
its detail here. A subtitle is accepted only when an existing TMDB season has
that exact name (ignoring punctuation/spacing), never from a shared series
name, a year, or a fuzzy search result alone.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date
import re
import unicodedata


class SeasonTitleConflict(ValueError):
    """Contradictory/invalid season hints must not become a whole-series add."""


_CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "兩": 2,
              "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_MARKER = re.compile(
    r"第\s*(?P<cn>\d+|[零〇一二两兩三四五六七八九十百]+)\s*季"
    r"|(?<![A-Za-z0-9])Season\s*(?P<en>\d{1,3})(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9])S\s*(?P<short>\d{1,3})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_EDITION = re.compile(r"(?:特别季|特別季|篇|章)\s*[）)\]】》」』]*\s*$")
_SPECIAL_SEASON = re.compile(r"(?:特别季|特別季)\s*[）)\]】》」』]*\s*$")
_TRIM = " -–—:：·～~，,。.!！?？()（）[]【】《》「」『』"


def _text(value):
    return re.sub(r"\s+", " ", value).strip() if isinstance(value, str) else ""


def _normal(value):
    """Only presentation differences disappear; words/numbers remain exact."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", _text(value)).casefold()
                   if not ch.isspace() and unicodedata.category(ch)[0] not in "PZ")


def _number(value):
    if value.isdecimal():
        return int(value)
    if not value or any(ch not in _CN_DIGITS and ch not in "十百" for ch in value):
        return None
    if not any(ch in value for ch in "十百"):
        return int("".join(str(_CN_DIGITS[ch]) for ch in value))
    if not re.fullmatch(
        r"(?:[一二两兩三四五六七八九]?十[一二两兩三四五六七八九]?"
        r"|[一二两兩三四五六七八九]百(?:[零〇][一二两兩三四五六七八九]"
        r"|[一二两兩三四五六七八九]十[一二两兩三四五六七八九]?)?)", value,
    ):
        return None
    total, digit, last_unit = 0, 0, 1000
    for ch in value:
        if ch in _CN_DIGITS:
            digit = _CN_DIGITS[ch]
        else:
            unit = 10 if ch == "十" else 100
            if unit >= last_unit:
                return None
            total += (digit or 1) * unit
            digit, last_unit = 0, unit
    return total + digit


def _season(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str) and value.strip().isdecimal():
        return int(value.strip())
    return None


def _markers(title):
    return [(match, _number(next(value for value in match.groups() if value is not None)))
            for match in _MARKER.finditer(title)]


def _item_type(item):
    return str(getattr(item, "type_hint", None) or "").strip().lower()


def _search_titles(item):
    title = _text(getattr(item, "title", ""))
    result = [title] if title else []
    meta = getattr(item, "source_meta", None)
    meta = meta if isinstance(meta, Mapping) else {}
    if meta.get("mikan_id") and title:
        for separator in ("/", "／", "|", "｜"):
            if separator in title:
                result.extend(part.strip(_TRIM) for part in title.split(separator)
                              if len(part.strip(_TRIM)) >= 2)
        first_cjk = re.search(r"[\u3400-\u9fff]", title)
        if first_cjk and re.search(r"[A-Za-z]", title[:first_cjk.start()]):
            result.extend(part for part in (
                title[first_cjk.start():].strip(_TRIM), title[:first_cjk.start()].strip(_TRIM),
            ) if len(part) >= 2)
    aliases = meta.get("search_titles")
    if isinstance(aliases, list):
        result.extend(_text(alias) for alias in aliases[:4]
                      if isinstance(alias, str) and 1 < len(alias.strip()) <= 300)
    return list(dict.fromkeys(result))


def title_queries(item) -> tuple[list[str], int | None]:
    """Original title first, then numeric-season bases, Mikan parts/aliases.

    Explicit movie/non-TV types retain their titles and carry no season. An
    unknown type may supply a clear numeric season marker. Season zero is a
    real hint, not a missing value. Contradictory metadata/titles raise rather
    than silently falling back to a whole-series subscription.
    """
    titles = _search_titles(item)
    if _item_type(item) not in ("", "tv"):
        return titles[:8], None
    supplied = getattr(item, "season", None)
    season = _season(supplied)
    if supplied is not None and season is None:
        raise SeasonTitleConflict("来源季号无效，无法安全识别")
    parsed = [number for title in titles for _, number in _markers(title)]
    if any(number is None for number in parsed):
        raise SeasonTitleConflict("标题季号无效，无法安全识别")
    hints = set(parsed)
    if season is not None:
        hints.add(season)
    if len(hints) > 1:
        raise SeasonTitleConflict("标题、别名或来源季号互相冲突")
    if hints:
        season = next(iter(hints))
    queries = []
    for title in titles:
        if title not in queries:
            queries.append(title)
        markers = _markers(title)
        if markers:
            base = title[:markers[0][0].start()].strip(_TRIM)
            if base and base not in queries:
                queries.append(base)
    return queries[:8], season


def has_edition_title(title) -> bool:
    """Report a trailing chapter/special-season shape, not a proven season."""
    return bool(_EDITION.search(_text(title)))


def requires_season_match(item) -> bool:
    """Tell callers when whole-series fallback would discard a season hint."""
    media_type = _item_type(item)
    if media_type not in ("", "tv"):
        return False
    titles = _search_titles(item)
    return (getattr(item, "season", None) is not None
            or any(_markers(title) or _SPECIAL_SEASON.search(title) for title in titles)
            or (media_type == "tv" and any(has_edition_title(title) for title in titles)))


def base_queries(item) -> list[str]:
    """Bounded generic guesses for a TV subtitle; every result needs proof.

    A delimiter gives a useful boundary; for contiguous Chinese chapter names
    try at most seven short suffix splits. No show names are built in. Plain
    chapter words are too ambiguous for unknown/movie media types, so only an
    explicit TV type permits those guesses. Unknown types need “特别季”.
    """
    media_type = _item_type(item)
    if media_type not in ("", "tv"):
        return []
    result = []
    for title in _search_titles(item):
        if _markers(title):
            continue
        match = _EDITION.search(title)
        if not match or (media_type != "tv" and not _SPECIAL_SEASON.search(title)):
            continue
        stem = title[:match.start()].strip(_TRIM)
        guesses = []
        for separator in (":", "：", " - ", " — ", "·", "（", "(", "【", "["):
            if separator in title[:match.start()]:
                guesses.append(title.split(separator, 1)[0].strip(_TRIM))
        if _SPECIAL_SEASON.search(title):
            guesses.append(stem)
        # A compact Chinese subtitle has no machine-readable boundary. These
        # are query candidates only; a season's exact TMDB name must confirm it.
        if media_type == "tv" and re.fullmatch(r"[\u3400-\u9fff]{4,24}", stem):
            guesses.extend(stem[:-count] for count in range(1, min(8, len(stem) - 1)))
        for guess in guesses:
            if len(guess) >= 2 and guess not in result:
                result.append(guess)
    return result[:8]


def _names(detail, *, series=False):
    names = [detail.get(key) for key in ("name", "original_name", "title", "original_title")]
    alternative = detail.get("alternative_titles")
    if series and isinstance(alternative, Mapping):
        rows = alternative.get("results", [])
        if isinstance(rows, list):
            names.extend(row.get("title") or row.get("name") for row in rows if isinstance(row, Mapping))
    translations = detail.get("translations")
    if isinstance(translations, Mapping):
        rows = translations.get("translations", [])
        if isinstance(rows, list):
            for row in rows:
                data = row.get("data") if isinstance(row, Mapping) else None
                if isinstance(data, Mapping):
                    names.extend(data.get(key) for key in ("name", "title"))
    return {_normal(name) for name in names if _normal(name)}


def _air_year(value):
    try:
        return str(date.fromisoformat(_text(value)).year)
    except ValueError:
        return None


def season_title_match(title, series_detail, season_details=(), *, season=None,
                       year=None, type_hint=None) -> int | None:
    """Return one proven TMDB season, or None for missing/ambiguous evidence.

    ``series_detail`` must be a verified TV response with ``seasons``. Extra
    season details may add localized names/dates, but cannot invent a season
    absent from that series. ``season`` can enforce a source's numeric hint.
    If ``year`` is given, require the season air date to have that exact year;
    the series premiere year cannot prove a later season's year.
    """
    if not isinstance(series_detail, Mapping):
        return None
    if str(type_hint or "").strip().lower() not in ("", "tv"):
        return None
    for key in ("media_type", "raw_type"):
        if series_detail.get(key) is not None and str(series_detail[key]).lower() != "tv":
            return None
    rows = series_detail.get("seasons")
    if not isinstance(rows, list):
        return None
    series_names = _names(series_detail, series=True)
    if not series_names:
        return None
    title = _text(title)
    norm_title = _normal(title)
    if not norm_title:
        return None
    parsed = [number for _, number in _markers(title)]
    if any(number is None for number in parsed):
        return None
    hints = set(parsed)
    if season is not None:
        supplied = _season(season)
        if supplied is None:
            return None
        hints.add(supplied)
    if len(hints) > 1:
        return None
    wanted = next(iter(hints)) if hints else None
    without_marker = _normal(_MARKER.sub("", title))
    editions = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        number = _season(row.get("season_number"))
        if number is not None:
            editions.setdefault(number, []).append(row)
    if not isinstance(season_details, (list, tuple)):
        season_details = ()
    for row in season_details:
        if isinstance(row, Mapping):
            number = _season(row.get("season_number"))
            if number in editions:
                owner = series_detail.get("id")
                if owner is not None and any(
                    row.get(key) is not None and str(row[key]) != str(owner)
                    for key in ("show_id", "series_id", "tv_id")
                ):
                    continue
                known_ids = {str(detail["id"]) for detail in editions[number] if detail.get("id") is not None}
                if known_ids and row.get("id") is not None and str(row["id"]) not in known_ids:
                    continue
                editions[number].append(row)
    year_match = re.fullmatch(r"\d{4}", str(year).strip()) if year is not None else None
    if year is not None and year_match is None:
        return None
    matches = set()
    for number, details in editions.items():
        if wanted is not None and number != wanted:
            continue
        dates = {_air_year(detail.get("air_date")) for detail in details if _text(detail.get("air_date"))}
        if year is not None and dates != {str(year).strip()}:
            continue
        names = set().union(*(_names(detail) for detail in details))
        exact_names = names | {base + name for base in series_names for name in names}
        exact = norm_title in exact_names
        numbered = bool(_markers(title)) and (
            without_marker in series_names or without_marker in exact_names
        )
        # An explicit item.season may pair with an exact series title only:
        # the requested season must still exist in this series response.
        source_numbered = season is not None and norm_title in series_names
        if exact or numbered or source_numbered:
            matches.add(number)
    return next(iter(matches)) if len(matches) == 1 else None

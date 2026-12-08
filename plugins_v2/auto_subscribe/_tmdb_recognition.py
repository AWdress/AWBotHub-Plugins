"""Read-only TMDB evidence for series seasons and actual aired dates.

All requests use the platform's governed HTTP bridge. The cache belongs to one
pipeline round only; failed/incomplete responses never become subscription facts.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from copy import deepcopy
import time

from ._nextfind import NextFindCancelledError, NextFindDeadlineError


class RecognitionError(ValueError):
    """Credential-free metadata failure; must not authorize a subscription."""


def _integer(value, *, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    text = str(value)
    if not text.isascii() or not text.isdecimal():
        return None
    number = int(text)
    return number if minimum <= number <= 10**12 else None


def _air_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value) if len(value) == 10 else None
    except ValueError:
        return None


class TmdbRecognition:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cache = cfg.setdefault("_tmdb_recognition_cache", {})
        today = cfg.get("_today")
        self.today = today if type(today) is date else datetime.now(timezone(timedelta(hours=8))).date()

    def checkpoint(self):
        event, deadline = self.cfg.get("_cancel_event"), self.cfg.get("_run_deadline")
        if deadline is not None and time.monotonic() >= deadline:
            if event is not None:
                event.set()
            raise NextFindDeadlineError("TMDB 核对时本轮运行已超时")
        if event is not None and event.is_set():
            raise NextFindCancelledError("TMDB 核对已取消")

    def _get(self, path, **params):
        self.checkpoint()
        key = str(self.cfg.get("tmdb_key") or "").strip()
        http = self.cfg.get("_platform_http")
        if not key or key == "********" or http is None:
            raise RecognitionError("核对剧集年份／季名需要 TMDB 密钥，请先保存本插件的 TMDB 配置")
        cache_key = (path, tuple(sorted(params.items())))
        if cache_key in self.cache:
            value = self.cache[cache_key]
            if isinstance(value, RecognitionError):
                raise RecognitionError(str(value))
            return deepcopy(value)
        headers, query = {}, {"language": "zh-CN", **params}
        if key.startswith("eyJ"):
            headers["Authorization"] = "Bearer " + key
        else:
            query["api_key"] = key
        try:
            response = http.get("https://api.themoviedb.org/3" + path, params=query,
                                headers=headers, timeout=20, follow_redirects=False)
            self.checkpoint()
            if response.status_code != 200:
                raise RecognitionError(f"TMDB 剧集核对失败（HTTP {response.status_code}），本次不新增")
            try:
                payload = response.json()
            except (TypeError, ValueError):
                raise RecognitionError("TMDB 剧集核对响应不是有效 JSON") from None
            if not isinstance(payload, dict) or payload.get("success") is False:
                raise RecognitionError("TMDB 剧集核对响应无效")
        except (NextFindCancelledError, NextFindDeadlineError):
            raise
        except Exception as error:
            self.checkpoint()
            failure = error if isinstance(error, RecognitionError) else RecognitionError(
                f"TMDB 剧集核对请求失败（{type(error).__name__}），本次不新增")
            # Never retain or log upstream exception text (it may contain keys).
            self.cache[cache_key] = RecognitionError(str(failure))
            raise failure from None
        self.cache[cache_key] = deepcopy(payload)
        return payload

    def tv(self, tmdb_id):
        ident = _integer(tmdb_id, minimum=1)
        if ident is None:
            raise RecognitionError("TMDB 剧集编号无效")
        data = self._get(f"/tv/{ident}", append_to_response="alternative_titles,translations")
        if _integer(data.get("id"), minimum=1) != ident:
            raise RecognitionError("TMDB 剧集身份不一致，本次不新增")
        return data

    def season(self, tmdb_id, season):
        ident, number = _integer(tmdb_id, minimum=1), _integer(season)
        if ident is None or number is None or number > 10000:
            raise RecognitionError("TMDB 剧集或季编号无效")
        data = self._get(f"/tv/{ident}/season/{number}", append_to_response="translations")
        if _integer(data.get("season_number")) != number or not isinstance(data.get("episodes"), list):
            raise RecognitionError("TMDB 季身份或单集列表无效，本次不新增")
        if data.get("show_id") is not None and _integer(data["show_id"], minimum=1) != ident:
            raise RecognitionError("TMDB 季所属剧集不一致，本次不新增")
        seen = set()
        for episode in data["episodes"]:
            if not isinstance(episode, dict):
                raise RecognitionError("TMDB 单集数据不完整")
            index = _integer(episode.get("episode_number"), minimum=1)
            if index is None or index in seen:
                raise RecognitionError("TMDB 单集编号缺失或重复")
            seen.add(index)
            if episode.get("season_number") is not None and _integer(episode["season_number"]) != number:
                raise RecognitionError("TMDB 单集所属季不一致")
        return data

    def _season_latest(self, tmdb_id, season):
        data = self.season(tmdb_id, season)
        dates = [_air_date(episode.get("air_date")) for episode in data["episodes"]]
        return max((value for value in dates if value is not None and value <= self.today), default=None)

    def latest_aired(self, tmdb_id, season=None):
        """Use an actual aired episode, never first_air_date or a future episode."""
        data = self.tv(tmdb_id)
        if season is not None:
            number = _integer(season)
            if number is None:
                raise RecognitionError("剧集季号无效")
            summaries = data.get("seasons")
            if not isinstance(summaries, list) or not any(
                isinstance(row, dict) and _integer(row.get("season_number")) == number for row in summaries
            ):
                raise RecognitionError("TMDB 未确认指定季存在，本次不新增")
            latest = self._season_latest(tmdb_id, number)
            if latest is None:
                raise RecognitionError("TMDB 尚未确认该季有已播单集，本次不新增")
            return latest
        last = data.get("last_episode_to_air")
        if isinstance(last, dict):
            aired = _air_date(last.get("air_date"))
            number, index = _integer(last.get("season_number")), _integer(last.get("episode_number"), minimum=1)
            if aired is not None and aired <= self.today and number is not None and index is not None:
                return aired
        # Some continuing series lack last_episode_to_air. Verify recent seasons
        # through episode dates instead of treating last_air_date as proof.
        summaries = data.get("seasons")
        if not isinstance(summaries, list):
            raise RecognitionError("TMDB 缺少最新已播单集及季资料，本次不新增")
        choices = []
        for row in summaries:
            if not isinstance(row, dict):
                continue
            number, started = _integer(row.get("season_number"), minimum=1), _air_date(row.get("air_date"))
            if number is not None and started is not None and started <= self.today:
                choices.append((started, number))
        latest = [value for _, number in sorted(set(choices), reverse=True)[:3]
                  if (value := self._season_latest(tmdb_id, number)) is not None]
        if not latest:
            raise RecognitionError("TMDB 未能确认实际已播单集，本次不新增")
        return max(latest)

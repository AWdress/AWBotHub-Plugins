"""Public native-board contracts; no network, real browser or subscriptions."""

import asyncio
import copy
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from plugins_v2.auto_subscribe import _maoyan_browser as browser, core
from plugins_v2.auto_subscribe._maoyan import MaoyanRankProvider


BASE = "https://piaofang.maoyan.com/i/api/encrypt/dashboard/webHeatData"
DATE = "20261208"
MEDIA = {"4": "电视剧+网络剧", "0": "电视剧", "1": "网络剧", "2": "综艺"}
PLATFORMS = {"": "全网", "3": "腾讯视频", "2": "爱奇艺", "1": "优酷",
             "7": "芒果TV", "5": "搜狐", "4": "乐视", "6": "PPTV"}


def payload(name="Public sample", empty=False):
    return {"status": True, "dataList": {"list": [] if empty else [
        {"seriesInfo": {"name": name, "releaseInfo": "上线1天"}}]}}


class Response:
    def __init__(self, key="4|", status=200, value=None, error=None, date=DATE, url=None):
        media, platform = key.split("|", 1)
        query = {"showDate": date}
        if media != "4":
            query["seriesType"] = media
        if platform:
            query["platformType"] = platform
        self.url = url or BASE + "?" + urlencode(query)
        self.status, self.value, self.error = status, payload(key) if value is None else value, error
        self.reads = 0

    async def json(self):
        self.reads += 1
        if self.error:
            raise self.error
        return copy.deepcopy(self.value)


class Locator:
    def __init__(self, page, selector, pattern=None):
        self.page, self.selector, self.pattern = page, selector, pattern

    def filter(self, *, has_text):
        return Locator(self.page, self.selector, has_text)

    async def inner_text(self, **kwargs):
        if self.selector == ".plat-choice.active:not(.plat-select)":
            return MEDIA[self.page.media]
        if self.selector == ".plat-select":
            return PLATFORMS[self.page.platform]
        raise AssertionError(self.selector)

    async def click(self, **kwargs):
        if self.selector == ".plat-select":
            self.page.menu_open = True
            return
        if self.selector == ".plat-choice":
            labels, kind = MEDIA, "media"
        elif self.selector == ".option-item":
            assert self.page.menu_open
            self.page.menu_open = False
            labels, kind = PLATFORMS, "platform"
        else:
            raise AssertionError(self.selector)
        values = [key for key, label in labels.items() if self.pattern.search(label)]
        assert len(values) == 1
        await self.page.change(kind, values[0])


class Waiting:
    def __init__(self, page, predicate):
        self.page, self.predicate = page, predicate
        self.value = asyncio.get_running_loop().create_future()

    async def __aenter__(self):
        self.page.waiters.append(self)
        return self

    async def __aexit__(self, typ, *_args):
        try:
            if typ is None:
                await self.value
        finally:
            self.page.waiters.remove(self)
            if not self.value.done():
                self.value.cancel()


class Page:
    """Small native site: media switches reset platform; same choices do not fetch."""

    def __init__(self):
        async def cookies():
            return [{"name": "synthetic", "value": "private-cookie-never-log"}]
        self.context = SimpleNamespace(cookies=cookies)
        self.media, self.platform, self.menu_open = "4", "", False
        self.listeners, self.waiters, self.operations = [], [], []
        self.initial = [Response()]
        self.variants, self.extra, self.blocked = {}, [], set()
        self.reload_entered, self.operation_entered = asyncio.Event(), asyncio.Event()
        self.block_reload = False
        self.reloads, self.active, self.max_active = 0, 0, 0

    def locator(self, selector):
        return Locator(self, selector)

    def on(self, event, listener):
        assert event == "response"
        self.listeners.append(listener)

    def remove_listener(self, event, listener):
        assert event == "response"
        self.listeners.remove(listener)

    def expect_response(self, predicate, **kwargs):
        return Waiting(self, predicate)

    def emit(self, response):
        for listener in self.listeners[:]:
            listener(response)
        for waiter in self.waiters[:]:
            if not waiter.value.done() and waiter.predicate(response):
                waiter.value.set_result(response)

    async def reload(self, **kwargs):
        assert self.listeners, "Listener must be installed before reload"
        self.reloads += 1
        self.reload_entered.set()
        if self.block_reload:
            await asyncio.Event().wait()
        self.media, self.platform = "4", ""
        for response in self.initial:
            self.emit(response)

    async def change(self, kind, value):
        self.operations.append((kind, value))
        before = self.media, self.platform
        if kind == "media":
            self.media, self.platform = value, ""
        else:
            self.platform = value
        if before == (self.media, self.platform):
            return
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            key = self.media + "|" + self.platform
            if key in self.blocked:
                self.operation_entered.set()
                await asyncio.Event().wait()
            for response in self.extra:
                self.emit(response)
            self.emit(self.variants.get(key, Response(key)))
        finally:
            self.active -= 1

    async def evaluate(self, *args, **kwargs):
        raise AssertionError("Detached JS requests must not replace native clicks")


def options(platforms=("all",), media=("series",)):
    return {"web_platforms": list(platforms), "web_types": list(media)}


class MaoyanNativeTests(unittest.IsolatedAsyncioTestCase):
    async def test_aborted_pre_reload_response_does_not_fail_every_board(self):
        page = Page()
        aborted = Response(error=RuntimeError("Protocol error: body unavailable; private=secret"))
        page.initial = [aborted, Response()]
        selected = options(("all", "tx"), ("series", "tv"))
        result = await browser.collect_web_rankings(page, selected)
        self.assertEqual(set(result["web_data"]), {"4|", "4|3", "0|", "0|3"})
        self.assertEqual(result["web_errors"], {})
        self.assertEqual(aborted.reads, 1)
        self.assertEqual(page.reloads, 1)
        self.assertEqual(page.listeners, [])
        self.assertNotIn("secret", repr(result))

    async def test_invalid_first_native_response_can_recover_via_normal_refresh(self):
        page = Page()
        page.initial = [Response(status=418), Response(value={"status": False}), Response()]
        result = await browser.collect_web_rankings(page, options())
        self.assertEqual(set(result["web_data"]), {"4|"})
        self.assertEqual(result["web_errors"], {})
        self.assertEqual(page.operations, [])

    async def test_stalled_old_body_cannot_block_a_complete_new_response(self):
        class StalledResponse(Response):
            def __init__(self):
                super().__init__()
                self.entered = asyncio.Event()
                self.drained = asyncio.Event()

            async def json(self):
                self.entered.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    self.drained.set()
        page = Page()
        stalled, valid = StalledResponse(), Response()
        page.initial = [stalled, valid]
        result = await asyncio.wait_for(browser.collect_web_rankings(page, options()), 1)
        self.assertEqual(set(result["web_data"]), {"4|"})
        self.assertEqual(result["web_errors"], {})
        self.assertTrue(stalled.entered.is_set() and stalled.drained.is_set())
        self.assertEqual(valid.reads, 1)
        self.assertEqual(page.listeners, [])

    async def test_cancellation_drains_pending_initial_response_bodies(self):
        entered, drained = asyncio.Event(), asyncio.Event()

        class StalledResponse(Response):
            async def json(self):
                entered.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    drained.set()
        page = Page()
        page.initial = [StalledResponse()]
        task = asyncio.create_task(browser.collect_web_rankings(page, options()))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(drained.is_set())
        self.assertEqual(page.listeners, [])

    async def test_persistent_http_failure_is_explicit_not_an_empty_success(self):
        page = Page()
        page.initial = [Response(status=418)]
        with patch.object(browser, "_INITIALIZE_TIMEOUT_SECONDS", .02):
            result = await browser.collect_web_rankings(page, options(), timeout_seconds=1)
        self.assertEqual(result["web_data"], {})
        self.assertIn("HTTP 418", result["web_errors"]["4|"])
        self.assertEqual(page.listeners, [])

    async def test_invalid_json_failure_does_not_leak_browser_exception(self):
        page = Page()
        page.initial = [Response(error=ValueError("Authorization: secret"))]
        with patch.object(browser, "_INITIALIZE_TIMEOUT_SECONDS", .02):
            result = await browser.collect_web_rankings(page, options(), timeout_seconds=1)
        self.assertEqual(result["web_data"], {})
        self.assertIn("JSON", result["web_errors"]["4|"])
        self.assertNotIn("secret", repr(result))

    async def test_invalid_date_is_not_guessed_from_local_clock(self):
        page = Page()
        page.initial = [Response(date="20260230")]
        with patch.object(browser, "_INITIALIZE_TIMEOUT_SECONDS", .02):
            result = await browser.collect_web_rankings(page, options(), timeout_seconds=1)
        self.assertEqual(result["web_data"], {})
        self.assertIn("日期", result["web_errors"]["4|"])

    async def test_startup_cancellation_cleans_listener_and_propagates(self):
        page = Page()
        page.block_reload = True
        task = asyncio.create_task(browser.collect_web_rankings(page, options()))
        await asyncio.wait_for(page.reload_entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(page.listeners, [])

    async def test_startup_deadline_covers_reload_and_waiting_for_a_valid_body(self):
        page = Page()
        page.initial = []
        result = await browser.collect_web_rankings(page, options(), timeout_seconds=.02)
        self.assertEqual(result["web_data"], {})
        self.assertTrue(result["web_errors"]["4|"])
        self.assertEqual(page.reloads, 1)
        self.assertEqual(page.listeners, [])

    async def test_all32_native_boards_keep_media_platform_and_serial_execution(self):
        page = Page()
        selected = options(tuple(browser.PLATFORM_TYPE), tuple(browser.SERIES_TYPE))
        result = await asyncio.wait_for(browser.collect_web_rankings(page, selected), 1)
        self.assertEqual(len(result["web_data"]), 32)
        self.assertEqual(result["web_errors"], {})
        for key, value in result["web_data"].items():
            self.assertEqual(value["dataList"]["list"][0]["seriesInfo"]["name"], key)
        self.assertEqual(page.max_active, 1)
        self.assertFalse(page.waiters or page.listeners)

    async def test_unrelated_responses_cannot_satisfy_selected_board(self):
        page = Page()
        page.extra = [Response("0|3"), Response("4|2"), Response("4|3", date="20261207"),
                      Response(url=BASE.replace("piaofang.maoyan.com", "evil.invalid")),
                      Response(url=BASE + "?showDate=" + DATE + "&platformType=3&platformType=2")]
        result = await browser.collect_web_rankings(page, options(("all", "tx")))
        self.assertEqual(result["web_data"]["4|3"]["dataList"]["list"][0]["seriesInfo"]["name"], "4|3")
        self.assertTrue(all(response.reads == 0 for response in page.extra))

    async def test_partial_failure_keeps_other_verified_boards_and_valid_empty_data(self):
        page = Page()
        page.variants = {"4|3": Response("4|3", status=418),
                         "0|3": Response("0|3", value=payload(empty=True))}
        result = await browser.collect_web_rankings(page, options(("all", "tx"), ("series", "tv")))
        self.assertEqual(set(result["web_data"]), {"4|", "0|", "0|3"})
        self.assertEqual(result["web_data"]["0|3"]["dataList"]["list"], [])
        self.assertEqual(set(result["web_errors"]), {"4|3"})

    async def test_total_deadline_keeps_checkpoint_from_completed_board(self):
        page = Page()
        page.blocked = {"4|3"}
        checkpoint = {"web_data": {}, "web_errors": {}, "cookies": {}}
        result = await browser.collect_web_rankings(
            page, options(("all", "tx")), timeout_seconds=.02, checkpoint=checkpoint)
        self.assertIs(result, checkpoint)
        self.assertEqual(set(result["web_data"]), {"4|"})
        self.assertTrue(result["web_errors"]["4|3"])
        self.assertEqual(page.active, 0)
        self.assertFalse(page.waiters or page.listeners)

    async def test_cancellation_during_native_selection_preserves_checkpoint(self):
        page = Page()
        page.blocked = {"4|3"}
        checkpoint = {"web_data": {}, "web_errors": {}, "cookies": {}}
        task = asyncio.create_task(browser.collect_web_rankings(
            page, options(("all", "tx")), checkpoint=checkpoint))
        await asyncio.wait_for(page.operation_entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(set(checkpoint["web_data"]), {"4|"})
        self.assertEqual(page.active, 0)
        self.assertFalse(page.waiters or page.listeners)

    async def test_provider_consumes_confirmed_rows_without_detached_http(self):
        class NoHTTP:
            def get(self, *args, **kwargs):
                raise AssertionError("Web boards must use the platform browser")
        page = Page()
        result = await browser.collect_web_rankings(page, options())
        items = list(MaoyanRankProvider().fetch({**options(), "movie_box": False,
                     "web_data": result["web_data"], "web_errors": result["web_errors"], "_http": NoHTTP()}))
        self.assertEqual([item.title for item in items], ["4|"])


class MaoyanHostHandoffTests(unittest.IsolatedAsyncioTestCase):
    async def test_host_cleanup_failure_keeps_verified_checkpoint_and_sanitizes_error(self):
        class Browser:
            async def run(self, url, collect, **kwargs):
                self.options = kwargs
                self.value = await collect(Page())
                raise RuntimeError("Authorization: secret")
        log = SimpleNamespace(info=lambda *args: None, warning=lambda *args: None)
        host = Browser()
        selected = {"maoyan_web_platforms": ["all"], "maoyan_web_types": ["series"]}
        result = await core._fetch_maoyan_session(SimpleNamespace(browser=host, log=log), selected)
        self.assertEqual(set(result["web_data"]), {"4|"})
        self.assertEqual(result["web_errors"], {})
        self.assertNotIn("secret", repr(result))
        self.assertTrue(host.options["headless"])
        self.assertNotIn("proxy", host.options)


if __name__ == "__main__":
    unittest.main()

"""Offline unified leaderboard delivery, preserving accounting and reply targets."""
from __future__ import annotations

import asyncio
import copy
from io import BytesIO
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch
from PIL import Image

from plugins_v2.transfer import core
from plugins_v2.transfer._records import RecordStore


class Storage:
    def __init__(self):
        self.data = {}

    async def items(self):
        return list(copy.deepcopy(self.data).items())

    async def set(self, key, value):
        self.data[key] = copy.deepcopy(value)


class Context:
    def __init__(self, **config):
        self.config = config
        self.storage = Storage()
        self.log = Mock()
        self.notify = AsyncMock()
        self.tasks = []

    def create_task(self, work, *, name):
        task = asyncio.create_task(work, name=name)
        self.tasks.append(task)
        return task

    async def drain(self):
        while any(not task.done() for task in self.tasks):
            await asyncio.gather(*self.tasks, return_exceptions=True)


def site(**options):
    return NS(site_name="OfflineSite", bonus_name="Token", notification=options.get("notify", True),
              leaderboard=options.get("in_on", True), payleaderboard=options.get("out_on", True))


def client():
    receipt = NS(id=77, chat_id=-1001, out=True, delete=AsyncMock())
    return NS(me=NS(first_name="OfflineOwner"), send_file=AsyncMock(return_value=receipt),
              send_message=AsyncMock(return_value=receipt), delete_messages=AsyncMock())


def message(api, *, message_id=33):
    return NS(id=message_id, chat_id=-1001, client=api, edit=AsyncMock(),
              delete=AsyncMock(), reply=AsyncMock())


class TransferPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)

    async def store(self, **config):
        if self.expected_style != "poster":
            config.setdefault("message_style", self.expected_style)
        ctx = Context(**config)
        store = RecordStore(ctx)
        await store.initialize()
        self.addAsyncCleanup(ctx.drain)
        self.addAsyncCleanup(store.close)
        return ctx, store

    async def record(self, ctx, store, api, *, settings=None, direction="in", source="offline:request:1",
                     current=None, target=None):
        current = current or message(api)
        target = target or NS(id=29, reply=AsyncMock())
        await core._record_and_notify(
            ctx, store, api, current, target, settings or site(), direction,
            900001, "OfflineAlice", 25.4, lambda: 10, source_key=source,
        )
        return current, target

    async def test_all_historical_output_modes_send_one_poster_with_target_and_15_second_cleanup(self):
        for mode in (None, "image", "text", "rich_table"):
            with self.subTest(mode=mode):
                ctx, store = await self.store(rank_output=mode)
                api = client()
                with patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
                    _, target = await self.record(ctx, store, api)
                    await ctx.drain()
                api.send_file.assert_awaited_once()
                api.send_message.assert_not_awaited()
                target.reply.assert_not_awaited()
                self.assertEqual(api.send_file.await_args.kwargs["reply_to"], 29)
                caption = api.send_file.await_args.kwargs["caption"]
                self.assertIn("25.4", caption)
                self.assertNotIn("<table", caption)
                cleanup.assert_awaited_once_with(ctx, api, -1001, 77, 15)
                self.assertEqual(store.leaderboard("OfflineSite", "in")[0]["total"], 25.4)

    async def test_notification_and_both_direction_leaderboards_remain_independent(self):
        for direction in ("in", "out"):
            for notify, active_lb, should_send in ((False, False, False), (True, False, True),
                                                  (False, True, True), (True, True, True)):
                with self.subTest(direction=direction, notify=notify, active_lb=active_lb):
                    ctx, store = await self.store()
                    api = client()
                    settings = site(notify=notify, in_on=active_lb if direction == "in" else False,
                                    out_on=active_lb if direction == "out" else False)
                    delivery = NS(id=77, ids=[77], confirmed=True)
                    with patch.object(core, "send_poster", AsyncMock(return_value=delivery)) as send, \
                            patch.object(core, "_auto_delete", AsyncMock()), \
                            patch.object(store, "leaderboard", wraps=store.leaderboard) as rank:
                        await self.record(ctx, store, api, settings=settings, direction=direction)
                        await ctx.drain()
                    self.assertEqual(send.await_count, int(should_send))
                    if not should_send:
                        rank.assert_not_called()
                        continue
                    content = send.await_args.args[2]
                    self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                    self.assertEqual("<table" in content, active_lb)
                    self.assertEqual("本次收到" in content or "这是赏赐你的" in content, notify)
                    if not notify:
                        self.assertEqual(send.await_args.kwargs["value"], "TOP 1")
                        self.assertEqual(send.await_args.kwargs["unit"], "")
                    if not active_lb:
                        rank.assert_not_called()

    async def test_owner_notification_remains_independent_of_group_output(self):
        ctx, store = await self.store(owner_notify=True)
        api = client()
        with patch.object(core, "send_poster", AsyncMock()) as send:
            await self.record(ctx, store, api, settings=site(notify=False, in_on=False, out_on=False))
        ctx.notify.assert_awaited_once()
        self.assertEqual(ctx.notify.await_args.args[0]["本次金额"], "25.4 Token")
        send.assert_not_awaited()

    async def test_unknown_photo_result_never_resends_and_does_not_repeat_accounting(self):
        ctx, store = await self.store(rank_output="image")
        api = client()
        api.send_file.side_effect = TimeoutError("token=offline-sensitive-value")
        with patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
            _, target = await self.record(ctx, store, api)
            # An edited/new success receipt for the same original request stays deduplicated.
            await self.record(ctx, store, api, current=message(api, message_id=34))
            await ctx.drain()
        api.send_file.assert_awaited_once()
        api.send_message.assert_not_awaited()
        target.reply.assert_not_awaited()
        cleanup.assert_not_awaited()
        entry = store.leaderboard("OfflineSite", "in")[0]
        self.assertEqual((entry["total"], entry["count"]), (25.4, 1))
        self.assertNotIn("offline-sensitive-value", str(ctx.log.mock_calls))

    async def test_unconfirmed_receipt_is_not_cleaned_and_send_cancellation_propagates(self):
        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                ctx, store = await self.store()
                api = client()
                api.send_file.side_effect = asyncio.CancelledError if cancel else None
                api.send_file.return_value = NS()
                with patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
                    if cancel:
                        with self.assertRaises(asyncio.CancelledError):
                            await self.record(ctx, store, api)
                    else:
                        await self.record(ctx, store, api)
                    await ctx.drain()
                api.send_file.assert_awaited_once()
                api.send_message.assert_not_awaited()
                cleanup.assert_not_awaited()
                self.assertEqual(store.leaderboard("OfflineSite", "in")[0]["count"], 1)

    async def test_configured_and_site_specific_delays_are_preserved(self):
        ctx, store = await self.store(notify_delay_min=2, notify_delay_max=3)
        api = client()
        with patch.object(core.asyncio, "sleep", AsyncMock()) as sleep, \
                patch.object(core.random, "uniform", return_value=2.5), \
                patch.dict(core._SITE_SEND_DELAY, {"OfflineSite": 11}), \
                patch.object(core, "_auto_delete", AsyncMock()):
            await self.record(ctx, store, api)
            await ctx.drain()
        self.assertEqual([call.args[0] for call in sleep.await_args_list], [2.5, 11])

    async def ranked_store(self, **config):
        config.setdefault("site_audiences", ["on", "notify", "lb_in", "lb_out"])
        config.setdefault("site_hdsky", ["on", "notify", "lb_in", "lb_out"])
        ctx, store = await self.store(**config)
        store.record("audiences", "in", 900001, "OfflineAlice", 10)
        store.record("hdsky", "out", 900002, "OfflineBob", 20)
        return ctx, store

    async def test_rank_command_uses_one_poster_for_all_sites_and_never_combines_currency_totals(self):
        for mode in ("image", "text", "rich_table"):
            with self.subTest(mode=mode):
                ctx, store = await self.ranked_store(rank_output=mode)
                api, trace = client(), []
                status = message(api)

                async def sent(*args, **kwargs):
                    trace.append("poster")
                    return NS(id=77, ids=[77], confirmed=True)

                async def deleted():
                    trace.append("delete")

                status.delete.side_effect = deleted
                with patch.object(core, "send_poster", AsyncMock(side_effect=sent)) as poster:
                    await core._do_rank_command(ctx, store, status, [], lambda: 10, client=api)
                self.assertEqual(trace, ["poster", "delete"])
                poster.assert_awaited_once()
                self.assertEqual(poster.await_args.kwargs["style"], self.expected_style)
                self.assertEqual(poster.await_args.kwargs["reply_to"], 33)
                self.assertEqual(poster.await_args.kwargs["value"], "2")
                self.assertEqual(poster.await_args.kwargs["unit"], "条榜单记录")
                content = poster.await_args.args[2]
                for expected in ("audiences", "hdsky", "爆米花", "银元", "OfflineAlice", "OfflineBob"):
                    self.assertIn(expected, content)
                self.assertNotIn("30", content)
                status.edit.assert_not_awaited()
                status.reply.assert_not_awaited()

    async def test_rank_command_filters_keep_site_direction_and_size(self):
        ctx, store = await self.ranked_store()
        api, status = client(), message(client())
        with patch.object(core, "send_poster", AsyncMock(return_value=NS(confirmed=True))) as poster, \
                patch.object(store, "leaderboard", wraps=store.leaderboard) as rank:
            await core._do_rank_command(ctx, store, status, ["aUdIeNcEs", "in"], lambda: 7, client=api)
        rank.assert_called_once_with("audiences", "in", 7)
        self.assertEqual(poster.await_args.kwargs["style"], self.expected_style)
        self.assertIn("OfflineAlice", poster.await_args.args[2])
        self.assertNotIn("hdsky", poster.await_args.args[2])

    async def test_rank_command_unknown_send_or_failed_status_edit_never_replies_or_deletes(self):
        for fail_edit in (False, True):
            with self.subTest(fail_edit=fail_edit):
                ctx, store = await self.ranked_store()
                api = client()
                api.send_file.side_effect = TimeoutError("token=offline-sensitive-value")
                status = message(api)
                if fail_edit:
                    status.edit.side_effect = TimeoutError("unknown edit")
                await core._do_rank_command(ctx, store, status, [], lambda: 10, client=api)
                api.send_file.assert_awaited_once()
                api.send_message.assert_not_awaited()
                status.delete.assert_not_awaited()
                status.reply.assert_not_awaited()
                status.edit.assert_awaited_once()
                self.assertNotIn("OfflineAlice", status.edit.await_args.args[0])
                self.assertNotIn("offline-sensitive-value", str(ctx.log.mock_calls))

    async def test_rank_command_cancel_does_not_delete_or_edit_existing_status(self):
        ctx, store = await self.ranked_store()
        api = client()
        status = message(api)
        api.send_file.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await core._do_rank_command(ctx, store, status, [], lambda: 10, client=api)
        status.delete.assert_not_awaited()
        status.edit.assert_not_awaited()
        status.reply.assert_not_awaited()

    async def test_rank_command_no_data_uses_existing_short_status_only(self):
        for args, expected in (([], "暂无任何转账数据。"), (["missing"], "没有站点「missing」的转账数据。")):
            with self.subTest(args=args):
                ctx, store = await self.store()
                api = client()
                status = message(api)
                with patch.object(core, "send_poster", AsyncMock()) as poster:
                    await core._do_rank_command(ctx, store, status, args, lambda: 10, client=api)
                status.edit.assert_awaited_once_with(expected)
                poster.assert_not_awaited()

    async def test_long_rank_is_one_compact_png_with_three_entry_caption_and_complete_store(self):
        ctx, store = await self.store()
        for index in range(1, 41):
            store.record("OfflineSite", "in", 900000 + index, f"Rank{index:03}", 100 - index)
        api = client()
        status = message(api)
        await core._do_rank_command(ctx, store, status, [], lambda: 100, client=api)
        api.send_file.assert_awaited_once()
        api.send_message.assert_not_awaited()
        media = api.send_file.await_args.args[1]
        self.assertNotIsInstance(media, (tuple, list))
        self.assertEqual(getattr(media, "name", ""), "awbothub-poster.png")
        with Image.open(BytesIO(media.getvalue())) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (1000, 500))
        caption = api.send_file.await_args.kwargs["caption"]
        for name in ("Rank001", "Rank002", "Rank003"):
            self.assertIn(name, caption)
        self.assertNotIn("Rank004", caption)
        self.assertNotIn("Rank040", caption)
        self.assertIn("共 40 项", caption)
        self.assertIn("前 3 项", caption)
        self.assertLessEqual(len(caption.encode("utf-8")), 1024)
        complete = store.leaderboard("OfflineSite", "in", 100)
        self.assertEqual(len(complete), 40)
        self.assertEqual(complete[-1]["user_name"], "Rank040")
        self.assertEqual(sum(row["total"] for row in complete), sum(100 - index for index in range(1, 41)))
        status.delete.assert_awaited_once()
        status.reply.assert_not_awaited()


class ReceiptTransferPosterTests(TransferPosterTests):
    """Run accounting, duplicate, timeout, cancellation and cleanup regressions twice."""
    expected_style = "receipt"


if __name__ == "__main__":
    unittest.main()

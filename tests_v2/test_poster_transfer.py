"""Offline regression: transfer keeps its original image/rich/text outputs."""
from __future__ import annotations

import asyncio
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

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
    def __init__(self, data_dir, **config):
        self.config = config
        self.data_dir = data_dir
        self.storage = Storage()
        self.log = Mock()
        self.notify = AsyncMock()
        self.tasks = []
        self.user = NS(supports_native_rich=AsyncMock(return_value=True),
                       send_rich=AsyncMock(return_value=NS(id=77)))

    def create_task(self, work, *, name):
        task = asyncio.create_task(work, name=name)
        self.tasks.append(task)
        return task

    async def drain(self):
        while any(not task.done() for task in self.tasks):
            await asyncio.gather(*self.tasks, return_exceptions=True)


def site(*, notify=True, in_on=True, out_on=True):
    return NS(site_name="OfflineSite", bonus_name="Token", notification=notify,
              leaderboard=in_on, payleaderboard=out_on)


def client():
    receipt = NS(id=77, chat_id=-1001, out=True)
    return NS(me=NS(first_name="OfflineOwner"), send_file=AsyncMock(return_value=receipt),
              send_message=AsyncMock(return_value=receipt), delete_messages=AsyncMock())


def message(api, *, message_id=33):
    return NS(id=message_id, chat_id=-1001, client=api, edit=AsyncMock(),
              delete=AsyncMock(), reply=AsyncMock(return_value=NS(id=77)))


class TransferOriginalOutputTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        temp = tempfile.TemporaryDirectory(prefix="transfer-output-offline-")
        self.addCleanup(temp.cleanup)
        self.data_dir = Path(temp.name)

    async def store(self, **config):
        ctx = Context(self.data_dir, **config)
        store = RecordStore(ctx)
        await store.initialize()
        self.addAsyncCleanup(ctx.drain)
        self.addAsyncCleanup(store.close)
        return ctx, store

    async def record(self, ctx, store, api, *, settings=None, direction="in",
                     source="offline:request:1", current=None, target=None):
        current = current or message(api)
        target = target or NS(id=29, reply=AsyncMock(return_value=NS(id=77)))
        await core._record_and_notify(
            ctx, store, api, current, target, settings or site(), direction,
            900001, "OfflineAlice", 25.4, lambda: 10, source_key=source,
        )
        return current, target

    async def test_original_image_renderer_caption_reply_and_cleanup_are_used(self):
        ctx, store = await self.store(rank_output="image", message_style="receipt")
        api = client()
        original = self.data_dir / "original-leaderboard.png"
        original.write_bytes(b"offline-image-placeholder")
        with patch.object(core.lb, "render_image", return_value=str(original)) as renderer, \
                patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
            _, target = await self.record(ctx, store, api)
            await ctx.drain()
        renderer.assert_called_once()
        self.assertEqual(renderer.call_args.args[1:],
                         ("OfflineSite", "Token", "in", "OfflineOwner", self.data_dir))
        api.send_file.assert_awaited_once()
        args, kwargs = api.send_file.await_args
        self.assertEqual(args, (-1001, str(original)))
        self.assertEqual(kwargs["reply_to"], 29)
        self.assertEqual(kwargs["parse_mode"], "html")
        self.assertIn("25.4", kwargs["caption"])
        self.assertIn(core.lb.render_extra("OfflineOwner", "in", 1).strip(), kwargs["caption"])
        self.assertNotIn("<table", kwargs["caption"])
        self.assertFalse(original.exists(), "Original temporary leaderboard image is cleaned")
        target.reply.assert_not_awaited()
        api.send_message.assert_not_awaited()
        ctx.user.send_rich.assert_not_awaited()
        cleanup.assert_awaited_once_with(ctx, api, -1001, 77, 15)

    async def test_text_and_missing_output_keep_full_original_html_text(self):
        for output in (None, "text"):
            with self.subTest(output=output):
                ctx, store = await self.store(rank_output=output)
                api = client()
                with patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
                    _, target = await self.record(ctx, store, api)
                    await ctx.drain()
                target.reply.assert_awaited_once()
                content = target.reply.await_args.args[0]
                self.assertIn("<blockquote>", content)
                self.assertIn("OfflineAlice", content)
                self.assertIn("25.4", content)
                self.assertEqual(target.reply.await_args.kwargs, {"parse_mode": "html"})
                api.send_file.assert_not_awaited()
                ctx.user.send_rich.assert_not_awaited()
                cleanup.assert_awaited_once_with(ctx, api, -1001, 77, 15)

    async def test_native_rich_table_preserves_full_table_and_original_proxy(self):
        ctx, store = await self.store(rank_output="rich_table")
        api = client()
        with patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
            _, target = await self.record(ctx, store, api)
            await ctx.drain()
        ctx.user.supports_native_rich.assert_awaited_once()
        ctx.user.send_rich.assert_awaited_once()
        args, kwargs = ctx.user.send_rich.await_args
        self.assertEqual(args[0], -1001)
        self.assertIn("<table", args[1])
        self.assertIn("OfflineAlice", args[1])
        self.assertIn("25.4", args[1])
        self.assertEqual(kwargs, {"format": "html"})
        api.send_file.assert_not_awaited()
        target.reply.assert_not_awaited()
        cleanup.assert_awaited_once_with(ctx, api, -1001, 77, 15)

    async def test_unavailable_or_failed_rich_table_falls_back_to_original_text(self):
        for supported in (False, True):
            with self.subTest(supported=supported):
                ctx, store = await self.store(rank_output="rich_table")
                ctx.user.supports_native_rich.return_value = supported
                if supported:
                    ctx.user.send_rich.side_effect = RuntimeError("offline failure")
                api = client()
                with patch.object(core, "_auto_delete", AsyncMock()):
                    _, target = await self.record(ctx, store, api)
                    await ctx.drain()
                target.reply.assert_awaited_once()
                self.assertIn("<blockquote>", target.reply.await_args.args[0])
                self.assertNotIn("<table", target.reply.await_args.args[0])
                api.send_file.assert_not_awaited()

    async def test_local_image_failure_keeps_original_text_fallback(self):
        ctx, store = await self.store(rank_output="image")
        api = client()
        with patch.object(core.lb, "render_image", return_value=None), \
                patch.object(core, "_auto_delete", AsyncMock()):
            _, target = await self.record(ctx, store, api)
            await ctx.drain()
        api.send_file.assert_not_awaited()
        target.reply.assert_awaited_once()
        self.assertIn("<blockquote>", target.reply.await_args.args[0])

    async def test_notification_and_both_direction_leaderboards_remain_independent(self):
        for direction in ("in", "out"):
            for notify, active_lb, should_send in ((False, False, False), (True, False, True),
                                                  (False, True, True), (True, True, True)):
                with self.subTest(direction=direction, notify=notify, active_lb=active_lb):
                    ctx, store = await self.store(rank_output="text")
                    api = client()
                    settings = site(notify=notify, in_on=active_lb if direction == "in" else False,
                                    out_on=active_lb if direction == "out" else False)
                    with patch.object(core, "_send_reply", AsyncMock(return_value=NS(id=77))) as send, \
                            patch.object(core, "_auto_delete", AsyncMock()), \
                            patch.object(store, "leaderboard", wraps=store.leaderboard) as rank:
                        await self.record(ctx, store, api, settings=settings, direction=direction)
                        await ctx.drain()
                    self.assertEqual(send.await_count, int(should_send))
                    if not should_send:
                        rank.assert_not_called()
                        continue
                    content = send.await_args.kwargs["text"]
                    self.assertEqual(rank.call_count, int(active_lb))
                    self.assertEqual("本次收到" in content or "这是赏赐你的" in content, notify)
                    if not active_lb:
                        rank.assert_not_called()

    async def test_owner_notification_independent_and_source_duplicate_not_recounted(self):
        ctx, store = await self.store(owner_notify=True)
        api = client()
        with patch.object(core, "_send_reply", AsyncMock()) as send:
            settings = site(notify=False, in_on=False, out_on=False)
            await self.record(ctx, store, api, settings=settings)
            await self.record(ctx, store, api, settings=settings, current=message(api, message_id=34))
        ctx.notify.assert_awaited_once()
        self.assertEqual(ctx.notify.await_args.args[0]["本次金额"], "25.4 Token")
        send.assert_not_awaited()
        self.assertEqual(store.leaderboard("OfflineSite", "in")[0]["count"], 1)

    async def test_send_cancellation_propagates_without_cleanup_or_recount(self):
        for mode in ("text", "rich_table"):
            with self.subTest(mode=mode):
                ctx, store = await self.store(rank_output=mode)
                api = client()
                with patch.object(core, "_send_reply", AsyncMock(side_effect=asyncio.CancelledError)), \
                        patch.object(core, "_send_rich_reply", AsyncMock(side_effect=asyncio.CancelledError)), \
                        patch.object(core, "_auto_delete", AsyncMock()) as cleanup:
                    with self.assertRaises(asyncio.CancelledError):
                        await self.record(ctx, store, api)
                    await ctx.drain()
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

    async def test_rank_command_text_and_image_modes_keep_original_text_edit(self):
        for mode in ("image", "text"):
            with self.subTest(mode=mode):
                ctx, store = await self.ranked_store(rank_output=mode)
                api = client()
                status = message(api)
                await core._do_rank_command(ctx, store, status, [], lambda: 10)
                status.edit.assert_awaited_once()
                content = status.edit.await_args.args[0]
                for expected in ("audiences", "hdsky", "爆米花", "银元", core.lb._short_name("OfflineAlice", 10), "OfflineBob"):
                    self.assertIn(expected, content)
                self.assertNotIn("<table", content)
                status.delete.assert_not_awaited()
                status.reply.assert_not_awaited()
                api.send_file.assert_not_awaited()

    async def test_rank_command_rich_table_sends_original_native_tables_and_cleans_status(self):
        ctx, store = await self.ranked_store(rank_output="rich_table")
        status = message(client())
        await core._do_rank_command(ctx, store, status, [], lambda: 10)
        ctx.user.send_rich.assert_awaited_once()
        content = ctx.user.send_rich.await_args.args[1]
        self.assertEqual(content.count("<table"), 2)
        for expected in ("OfflineAlice", "OfflineBob", "爆米花", "银元"):
            self.assertIn(expected, content)
        status.delete.assert_awaited_once()
        status.edit.assert_not_awaited()
        status.reply.assert_not_awaited()

    async def test_rank_command_rich_unavailable_falls_back_without_deleting(self):
        ctx, store = await self.ranked_store(rank_output="rich_table")
        ctx.user.supports_native_rich.return_value = False
        status = message(client())
        await core._do_rank_command(ctx, store, status, [], lambda: 10)
        status.edit.assert_awaited_once()
        status.delete.assert_not_awaited()
        self.assertIn(core.lb._short_name("OfflineAlice", 10), status.edit.await_args.args[0])

    async def test_rank_command_filters_preserve_site_direction_size_and_entire_list(self):
        ctx, store = await self.ranked_store(rank_output="text")
        for index in range(1, 41):
            store.record("audiences", "in", 910000 + index, f"Rank{index:03}", 100 - index)
        status = message(client())
        with patch.object(store, "leaderboard", wraps=store.leaderboard) as rank:
            await core._do_rank_command(ctx, store, status, ["aUdIeNcEs", "in"], lambda: 50)
        rank.assert_called_once_with("audiences", "in", 50)
        content = status.edit.await_args.args[0]
        self.assertIn("Rank001", content)
        self.assertIn("Rank040", content)
        self.assertIn(core.lb._short_name("OfflineAlice", 10), content)
        self.assertNotIn("OfflineBob", content)
        self.assertNotIn("共 41 项，已展示", content)
        self.assertEqual(len(store.leaderboard("audiences", "in", 50)), 41)

    async def test_rank_command_cancel_preserves_status(self):
        ctx, store = await self.ranked_store(rank_output="rich_table")
        ctx.user.send_rich.side_effect = asyncio.CancelledError
        status = message(client())
        with self.assertRaises(asyncio.CancelledError):
            await core._do_rank_command(ctx, store, status, [], lambda: 10)
        status.delete.assert_not_awaited()
        status.edit.assert_not_awaited()
        status.reply.assert_not_awaited()

    async def test_rank_command_no_data_uses_existing_short_status_only(self):
        for args, expected in (([], "暂无任何转账数据。"), (["missing"], "没有站点「missing」的转账数据。")):
            with self.subTest(args=args):
                ctx, store = await self.store()
                status = message(client())
                await core._do_rank_command(ctx, store, status, args, lambda: 10)
                status.edit.assert_awaited_once_with(expected)
                status.reply.assert_not_awaited()
                ctx.user.send_rich.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

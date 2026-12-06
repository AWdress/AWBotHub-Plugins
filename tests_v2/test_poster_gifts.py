"""Offline gift poster regressions: no accounts, Telegram sessions, or HTTP."""
from __future__ import annotations

import asyncio
from importlib import import_module
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch
from PIL import Image

from plugins_v2.hhan_lottery import _bonus as hhan
from plugins_v2.pterclub_bonus import core as pter
from plugins_v2.u2_dmhy import core as u2


MODULES = (hhan, u2, pter)
SINGLE_COMMANDS = ((hhan, ".hh OfflineAlice 100 <note>"),
                   (u2, ".u2 900001 100 <note>"),
                   (pter, ".pm OfflineAlice 100 <note>"))
BATCH_COMMANDS = ((hhan, ".hhs OfflineAlice OfflineBob 100 thanks", ["OfflineAlice", "OfflineBob"]),
                  (u2, ".u2s 900001 900002 100 thanks", ["900001", "900002"]),
                  (pter, ".pms OfflineAlice OfflineBob 100 thanks", ["OfflineAlice", "OfflineBob"]))


class Storage:
    def __init__(self):
        self.values = {}
        self.writes = []

    async def get(self, key, default=None):
        return self.values.get(key, default)

    async def set(self, key, value):
        self.values[key] = value
        self.writes.append((key, value))


class Context:
    def __init__(self):
        self.config = {"cooldown_seconds": 0, "result_delete": 90,
                       "bonus_enabled": True, "enabled": True, "cookie": "offline-only"}
        self.log = Mock()
        self.storage = Storage()
        self.handlers = {}
        self.cleanups = []
        self.tasks = []

    def add_cleanup(self, callback):
        self.cleanups.append(callback)

    def on_message(self, **options):
        def register(callback):
            self.handlers[callback.__name__] = callback
            return callback
        return register

    def action(self, *args, **options):
        return lambda callback: callback

    def on_api(self, *args, **options):
        return lambda callback: callback

    def create_task(self, coroutine, *, name):
        task = asyncio.create_task(coroutine, name=name)
        self.tasks.append(task)
        return task

    async def execute(self, operation, callback):
        return await callback()

    async def drain(self):
        while any(not task.done() for task in self.tasks):
            await asyncio.gather(*self.tasks, return_exceptions=True)

    async def close(self):
        for cleanup in self.cleanups:
            cleanup()
        await asyncio.gather(*self.tasks, return_exceptions=True)


def status_message(trace=None):
    async def edit(text, **options):
        if trace is not None:
            trace.append("edit")
        return message

    async def delete():
        if trace is not None:
            trace.append("delete")

    message = NS(id=10, photo=None, document=None,
                 edit=AsyncMock(side_effect=edit), delete=AsyncMock(side_effect=delete))
    return message


def command_event(command, status, *, event_id=10):
    status.raw_text = status.text = command
    client = NS(send_message=AsyncMock(side_effect=AssertionError("unexpected extra send")))
    return NS(message=status, text=command, raw_text=command, chat_id=-1001,
              id=event_id, out=True, client=client)


class GiftPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    def context(self):
        ctx = Context()
        if self.expected_style != "poster":
            ctx.config["message_style"] = self.expected_style
        return ctx

    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        hhan._storage._state.clear()

    async def test_confirmed_poster_replies_and_cleans_only_after_confirmation(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                trace, cleanup = [], Mock()
                status = status_message(trace)
                delivered = NS(id=77, ids=[77], confirmed=True, delete=AsyncMock())

                async def poster(*args, **kwargs):
                    trace.append("poster")
                    kwargs["on_sent"](delivered)
                    return delivered

                send = AsyncMock(side_effect=poster)
                metadata = {"title": "Completed", "value": "100", "unit": "coins"}
                with patch.object(module, "send_poster", send):
                    await module._show_result(NS(), -1001, status, "<h2>done</h2>", "done",
                                              cleanup=cleanup, delay=90, log=Mock(), poster=metadata,
                                              style=self.expected_style)
                self.assertEqual(trace, ["poster", "delete"])
                send.assert_awaited_once()
                self.assertEqual(send.await_args.args[1:], (-1001, "<h2>done</h2>"))
                self.assertEqual(send.await_args.kwargs["reply_to"], 10)
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                for key, value in metadata.items():
                    self.assertEqual(send.await_args.kwargs[key], value)
                cleanup.assert_called_once_with(delivered, 90)
                status.edit.assert_not_awaited()

    async def test_uncertain_send_updates_status_without_resend_or_sensitive_logs(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                status, cleanup, log = status_message(), Mock(), Mock()
                send = AsyncMock(side_effect=TimeoutError("cookie=do-not-log-secret"))
                with patch.object(module, "send_poster", send):
                    await module._show_result(NS(), -1001, status, "rich", "<literal> done",
                                              cleanup=cleanup, delay=90, log=log, style=self.expected_style)
                send.assert_awaited_once()
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                status.delete.assert_not_awaited()
                status.edit.assert_awaited_once_with("<literal> done", parse_mode=None)
                cleanup.assert_called_once_with(status, 90)
                self.assertNotIn("do-not-log-secret", str(log.mock_calls))

    async def test_unconfirmed_receipt_retains_original_status(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                status, cleanup = status_message(), Mock()
                send = AsyncMock(return_value=NS(id=None, ids=[], confirmed=False))
                with patch.object(module, "send_poster", send):
                    await module._show_result(NS(), -1001, status, "rich", "done",
                                              cleanup=cleanup, delay=90, log=Mock(), style=self.expected_style)
                status.delete.assert_not_awaited()
                status.edit.assert_awaited_once_with("done", parse_mode=None)
                cleanup.assert_called_once_with(status, 90)

    async def test_real_helper_sends_one_png_caption_and_tracks_its_cleanup(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                status, cleanup, captured = status_message(), Mock(), {}
                result = NS(id=77, chat_id=-1001, out=True, delete=AsyncMock())

                async def send_file(*args, **kwargs):
                    media = kwargs.get("file") if "file" in kwargs else args[1]
                    self.assertNotIsInstance(media, (list, tuple))
                    if isinstance(media, (str, Path)):
                        captured["payload"] = Path(media).read_bytes()
                    elif isinstance(media, (bytes, bytearray)):
                        captured["payload"] = bytes(media)
                    else:
                        captured["payload"] = media.getvalue()
                    captured["caption"] = kwargs.get("caption", "")
                    return result

                client = NS(send_file=AsyncMock(side_effect=send_file),
                            send_message=AsyncMock(), delete_messages=AsyncMock())
                await module._show_result(
                    client, -1001, status,
                    "<h2>Offline complete</h2><table><tr><th>User</th><td>OfflineAlice</td></tr></table>",
                    "Offline complete", cleanup=cleanup, delay=90, log=Mock(),
                    poster={"title": "Offline result", "value": "100", "unit": "coins"},
                    style=self.expected_style)
                client.send_file.assert_awaited_once()
                client.send_message.assert_not_awaited()
                self.assertEqual(client.send_file.await_args.kwargs.get("reply_to"), 10)
                self.assertTrue(captured["payload"].startswith(b"\x89PNG\r\n\x1a\n"))
                with Image.open(BytesIO(captured["payload"])) as image:
                    self.assertEqual(image.size, (1000, 500))
                self.assertIn("OfflineAlice", captured["caption"])
                self.assertNotIn("<table", captured["caption"])
                status.delete.assert_awaited_once()
                self.assertEqual(cleanup.call_args.args[0].ids, [77])
                await cleanup.call_args.args[0].delete()
                client.delete_messages.assert_awaited_once_with(-1001, [77])

    async def test_send_cancel_propagates_without_edit_or_cleanup(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                status, cleanup = status_message(), Mock()
                with patch.object(module, "send_poster", AsyncMock(side_effect=asyncio.CancelledError)):
                    with self.assertRaises(asyncio.CancelledError):
                        await module._show_result(NS(), -1001, status, "rich", "done",
                                                  cleanup=cleanup, delay=90, log=Mock(), style=self.expected_style)
                status.delete.assert_not_awaited()
                status.edit.assert_not_awaited()
                cleanup.assert_not_called()

    async def test_cleanup_or_edit_failure_never_retries_result(self):
        for module in MODULES:
            for sent in (True, False):
                with self.subTest(module=module.__name__, sent=sent):
                    status, cleanup = status_message(), Mock()
                    status.delete.side_effect = RuntimeError("delete failed")
                    status.edit.side_effect = TimeoutError("edit failed")
                    delivery = NS(id=77, ids=[77], confirmed=True, delete=AsyncMock())

                    async def poster(*args, **kwargs):
                        if not sent:
                            raise TimeoutError("unknown send")
                        kwargs["on_sent"](delivery)
                        return delivery

                    send = AsyncMock(side_effect=poster)
                    with patch.object(module, "send_poster", send):
                        await module._show_result(NS(), -1001, status, "rich", "done",
                                                  cleanup=cleanup, delay=90, log=Mock(), style=self.expected_style)
                    send.assert_awaited_once()
                    if sent:
                        status.edit.assert_not_awaited()
                        self.assertEqual(cleanup.call_args_list[-1].args, (status, 90))
                    else:
                        status.delete.assert_not_awaited()
                        cleanup.assert_not_called()

    def test_metadata_preserves_estimates_and_partial_failure(self):
        rows = [("OfflineAlice", True, "ok"), ("OfflineBob", False, "rejected")]
        bean = hhan._poster_result([row[0] for row in rows], 100, "thanks", rows)
        sugar = u2._poster_result([row[0] for row in rows], "100", "thanks", rows)
        grain = pter._poster_result([row[0] for row in rows], 100, "thanks", rows)
        self.assertEqual(bean["theme"], "green")
        self.assertEqual(sugar["theme"], "indigo")
        for metadata in (bean, sugar, grain):
            self.assertEqual(metadata["value"], "1/2")
            self.assertIn(("未完成", "1 份"), metadata["details"])
            self.assertNotIn("实际到账", str(metadata))
        self.assertIn(("每份预计到账", "75 憨豆"), bean["details"])
        self.assertIn(("每份预计到账", "90.0 猫粮"), grain["details"])
        single = hhan._poster_result(["OfflineAlice"], 100, "thanks", rows[:1])
        self.assertIn(("预计到账", "75 憨豆"), single["details"])
        for module, amount in ((hhan, 100), (u2, "100"), (pter, 100)):
            failed = module._poster_result(["OfflineBob"], amount, "thanks", rows[1:])
            self.assertEqual(failed["value"], "未完成")
            self.assertEqual(failed["unit"], "")
            self.assertIn(("失败原因", "rejected"), failed["details"])

    async def run_command(self, module, command, *, rows=None, display_error=False,
                          failed_feedback=False, duplicate=False, real_poster=False):
        runtime = import_module(module.__package__ + "._command_runtime")
        ctx, trace = self.context(), []
        self.addAsyncCleanup(ctx.close)
        status = status_message(trace)
        event = command_event(command, status)
        event.client.send_file = AsyncMock(return_value=NS(id=77, chat_id=-1001, out=True, delete=AsyncMock()))
        original_poster = module.send_poster
        if failed_feedback:
            status.edit.side_effect = TimeoutError("first feedback unknown")
        outcomes = list(rows or [(True, "confirmed")])

        async def business(*args, **kwargs):
            trace.append("gift")
            return outcomes.pop(0)

        gift = AsyncMock(side_effect=business)
        delivery = NS(id=77, ids=[77], confirmed=True, delete=AsyncMock())

        async def poster(*args, **kwargs):
            trace.append("poster")
            if display_error:
                raise TimeoutError("unknown Telegram receipt")
            if real_poster:
                return await original_poster(*args, **kwargs)
            kwargs["on_sent"](delivery)
            return delivery

        with patch.object(runtime.CommandTasks, "cleanup_later", Mock()) as cleanup, \
                patch.object(module, "_gift", gift), \
                patch.object(module, "send_poster", AsyncMock(side_effect=poster)) as send:
            await module.setup(ctx)
            handler = ctx.handlers["u2_gift" if module is u2 else "gift_command"]
            await handler(event)
            if duplicate:
                await handler(event)
            await ctx.drain()
        return ctx, status, gift, send, cleanup, trace

    async def test_single_feedback_precedes_gift_and_duplicate_event_is_ignored(self):
        for module, command in SINGLE_COMMANDS:
            with self.subTest(module=module.__name__):
                ctx, status, gift, send, cleanup, trace = await self.run_command(
                    module, command, duplicate=True)
                self.assertEqual(trace, ["edit", "gift", "poster", "delete"])
                gift.assert_awaited_once()
                send.assert_awaited_once()
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                self.assertIn("&lt;note&gt;", send.await_args.args[2])
                self.assertEqual(send.await_args.kwargs["reply_to"], 10)
                self.assertEqual(send.await_args.kwargs["value"], "100")
                self.assertEqual(sum(key == module._KV_LAST for key, _ in ctx.storage.writes), 1)
                self.assertEqual(cleanup.call_count, 1)

    async def test_batch_retains_order_failure_reason_and_cooldown_attempt_updates(self):
        for module, command, expected in BATCH_COMMANDS:
            with self.subTest(module=module.__name__):
                ctx, _, gift, send, _, trace = await self.run_command(
                    module, command, rows=[(True, "ok"), (False, "<rejected>")])
                self.assertEqual([call.args[1] for call in gift.await_args_list], expected)
                self.assertEqual(trace, ["edit", "gift", "gift", "poster", "delete"])
                self.assertIn("成功 1/2", send.await_args.args[2])
                self.assertIn("&lt;rejected&gt;", send.await_args.args[2])
                self.assertEqual(send.await_args.kwargs["value"], "1/2")
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                self.assertEqual(sum(key == module._KV_LAST for key, _ in ctx.storage.writes), 2)
                if module is pter:
                    self.assertEqual(ctx.storage.values["dashboard_summary"], {"success": 1, "failed": 1})

    async def test_unknown_poster_outcome_does_not_repeat_gift(self):
        for module, command in SINGLE_COMMANDS:
            with self.subTest(module=module.__name__):
                ctx, status, gift, send, _, trace = await self.run_command(
                    module, command, display_error=True)
                gift.assert_awaited_once()
                send.assert_awaited_once()
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                self.assertEqual(trace, ["edit", "gift", "poster", "edit"])
                status.delete.assert_not_awaited()
                self.assertIn("100", status.edit.await_args.args[0])
                self.assertEqual(status.edit.await_args.kwargs, {"parse_mode": None})
                self.assertEqual(sum(key == module._KV_LAST for key, _ in ctx.storage.writes), 1)

    async def test_failed_first_feedback_never_starts_gift_or_poster(self):
        for module, command in SINGLE_COMMANDS:
            with self.subTest(module=module.__name__):
                ctx, status, gift, send, _, _ = await self.run_command(
                    module, command, failed_feedback=True)
                gift.assert_not_awaited()
                send.assert_not_awaited()
                status.delete.assert_not_awaited()
                self.assertEqual(ctx.storage.writes, [])

    async def test_cancellation_releases_busy_claim_without_submitting_remaining_gifts(self):
        for module, command, _ in BATCH_COMMANDS:
            with self.subTest(module=module.__name__):
                ctx, started = self.context(), asyncio.Event()
                self.addAsyncCleanup(ctx.close)
                waiting = asyncio.Event()

                async def business(*args, **kwargs):
                    started.set()
                    await waiting.wait()
                    return True, "confirmed"

                gift = AsyncMock(side_effect=business)
                send = AsyncMock()
                runtime = import_module(module.__package__ + "._command_runtime")
                with patch.object(runtime.CommandTasks, "cleanup_later", Mock()), \
                        patch.object(module, "_gift", gift), patch.object(module, "send_poster", send):
                    await module.setup(ctx)
                    handler = ctx.handlers["u2_gift" if module is u2 else "gift_command"]
                    first = status_message()
                    await handler(command_event(command, first, event_id=10))
                    await asyncio.wait_for(started.wait(), 1)
                    blocked = status_message()
                    await handler(command_event(command, blocked, event_id=11))
                    self.assertEqual(gift.await_count, 1)
                    blocked.edit.assert_awaited_once()
                    running = [task for task in ctx.tasks if not task.done()]
                    for task in running:
                        task.cancel()
                    await asyncio.gather(*running, return_exceptions=True)
                    self.assertEqual(ctx.storage.writes, [])
                    first.delete.assert_not_awaited()
                    send.assert_not_awaited()
                    # A fresh event can start after cancellation: the busy claim was released.
                    started.clear()
                    await handler(command_event(command, status_message(), event_id=12))
                    await asyncio.wait_for(started.wait(), 1)
                    self.assertEqual(gift.await_count, 2)
                    self.assertEqual(ctx.storage.writes, [])

    async def test_long_batch_previews_three_recipients_but_executes_every_gift_once(self):
        for module, command, _ in BATCH_COMMANDS:
            with self.subTest(module=module.__name__):
                users = [str(900000 + index) if module is u2 else f"Gift{index:03}"
                         for index in range(1, 41)]
                text = command.split()[0] + " " + " ".join(users) + " 100 thanks"
                ctx, status, gift, send, cleanup, trace = await self.run_command(
                    module, text, rows=[(True, "confirmed")] * len(users), real_poster=True)
                self.assertEqual([call.args[1] for call in gift.await_args_list], users)
                self.assertEqual(gift.await_count, 40)
                self.assertEqual(sum(key == module._KV_LAST for key, _ in ctx.storage.writes), 40)
                send.assert_awaited_once()
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                api = send.await_args.args[0]
                api.send_file.assert_awaited_once()
                api.send_message.assert_not_awaited()
                media = api.send_file.await_args.args[1]
                self.assertNotIsInstance(media, (tuple, list))
                self.assertEqual(getattr(media, "name", ""), "awbothub-poster.png")
                with Image.open(BytesIO(media.getvalue())) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertEqual(image.size, (1000, 500))
                caption = api.send_file.await_args.kwargs["caption"]
                for username in users[:3]:
                    self.assertIn(username, caption)
                self.assertNotIn(users[3], caption)
                self.assertNotIn(users[-1], caption)
                self.assertIn("共 40 项", caption)
                self.assertIn("前 3 项", caption)
                self.assertLessEqual(len(caption.encode("utf-8")), 1024)
                self.assertEqual(trace.count("gift"), 40)
                self.assertEqual(trace[-2:], ["poster", "delete"])
                status.delete.assert_awaited_once()
                cleanup.assert_called_once()


class ReceiptGiftPosterTests(GiftPosterTests):
    expected_style = "receipt"


if __name__ == "__main__":
    unittest.main()

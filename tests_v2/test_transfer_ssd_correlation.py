"""SSD correlation regression tests. Offline; never use a Telegram client."""
from __future__ import annotations

import copy
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, patch

from telethon.tl import types as tl
from telethon.tl.custom.messagebutton import MessageButton

from plugins_v2.transfer import core
from plugins_v2.transfer._ssd_requests import SSDRequests
from tests_v2.test_transfer_command_fast_path import Context, message


CHAT = -1002014253433
BOT = 752250569
OWN = 111
OTHER = 222


def callback(label="确认", data=b"confirm:99"):
    if hasattr(tl, "KeyboardButtonCallback"):
        return tl.KeyboardButtonCallback(text=label, data=data)
    return tl.KeyboardInlineButton(
        text=label, type=tl.InlineButtonTypeCallback(data=data),
    )


def keyboard(rows):
    row_type = getattr(tl, "KeyboardInlineButtonRow", tl.KeyboardButtonRow)
    return tl.ReplyInlineMarkup(rows=[row_type(buttons=row) for row in rows])


def success(*, msg_id=101, reply_id=None, entities=True):
    text = "💸 转账完成\n甲 向 乙 转账 666 茉莉。\n含税 66.6 茉莉。"
    result = message(text=text, uid=BOT, msg_id=msg_id, chat=CHAT)
    result.reply_to_msg_id = reply_id
    result.entities = []
    if entities:
        for name, uid in (("甲", OWN), ("乙", OTHER)):
            offset = len(text[:text.index(name)].encode("utf-16-le")) // 2
            result.entities.append(tl.MessageEntityMentionName(
                offset=offset, length=1, user_id=uid,
            ))
    return result


class SSDButtonShapeTests(unittest.TestCase):
    def setUp(self):
        self.guard = patch(
            "socket.socket.connect", side_effect=AssertionError("network forbidden"),
        )
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def test_real_installed_telethon_callback_keeps_both_coordinates(self):
        rows = [[callback(), callback("取消转账")],
                [callback("确认并在五分钟内不再提醒")]]
        self.assertEqual(core._ssd_button_position(rows, "once"), (0, 0))
        self.assertEqual(core._ssd_button_position(rows, "5min"), (1, 0))

    def test_legacy_callback_shape_keeps_existing_coordinates(self):
        rows = [[NS(text="取消转账", data=b"cancel"),
                 NS(text="确认", data=b"confirm")]]
        self.assertEqual(core._ssd_button_position(rows, "once"), (0, 1))
        self.assertIsNone(core._ssd_button_position(rows, "5min"))

    def test_real_message_button_wrapper_is_supported(self):
        wrapped = MessageButton(None, callback(), None, None, 100)
        self.assertEqual(core._ssd_button_position([[wrapped]], "once"), (0, 0))

    def test_success_like_text_with_live_callback_is_still_pending(self):
        preview = success()
        preview.reply_markup = keyboard([[callback()]])
        self.assertTrue(core._ssd_confirmation_pending(preview))

    def test_multiple_confirm_buttons_still_block_premature_accounting(self):
        preview = success()
        preview.reply_markup = keyboard([[callback()], [callback('✅ 确认')]])
        self.assertTrue(core._ssd_confirmation_pending(preview))

    @unittest.skipUnless(hasattr(tl, "InlineButtonTypeUrl"), "new typed inline schema")
    def test_typed_url_cannot_be_promoted_by_forged_top_level_data(self):
        button = tl.KeyboardInlineButton(
            text="确认", type=tl.InlineButtonTypeUrl(url="https://example.invalid/"),
        )
        button.data = b"confirm"
        self.assertIsNone(core._ssd_button_position([[button]], "once"))


class SSDCorrelationFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.guard = patch(
            "socket.socket.connect", side_effect=AssertionError("network forbidden"),
        )
        self.guard.start()
        self.addCleanup(self.guard.stop)
        self.contexts = []
        self.ctx = await self.start_context()
        self.client = NS(
            me=NS(id=OWN, first_name="甲"),
            get_messages=AsyncMock(return_value=None),
        )

    async def asyncTearDown(self):
        for ctx in self.contexts:
            await self.stop_context(ctx)

    async def start_context(self, storage=None):
        ctx = Context()
        if storage is not None:
            ctx.storage = storage
        await core.setup(ctx)
        self.contexts.append(ctx)
        return ctx

    async def stop_context(self, ctx):
        for cleanup in ctx.cleanups:
            result = cleanup()
            if result is not None:
                await result
        ctx.cleanups.clear()
        await ctx.drain()

    def event(self, msg, *, outgoing=False):
        return NS(
            message=msg, chat_id=msg.chat_id, client=self.client,
            sender_id=OWN if outgoing else BOT,
            is_reply=bool(msg.reply_to_msg_id),
            get_sender=msg.get_sender, get_reply_message=msg.get_reply_message,
            out=outgoing,
        )

    async def seed(self, *, command_id=99, confirmation_id=100, ctx=None, topic=None):
        ctx = ctx or self.ctx
        previous_accounting = copy.deepcopy(ctx.storage.data.get("agg:springsunday"))
        target = message(uid=OTHER, msg_id=command_id - 1, chat=CHAT)
        command = message(
            text="+666", own=True, uid=OWN, msg_id=command_id,
            chat=CHAT, reply=target,
        )
        if topic is not None:
            command.reply_to = tl.MessageReplyHeader(
                forum_topic=True, reply_to_msg_id=target.id, reply_to_top_id=topic,
            )
        await ctx.handlers["cache_outgoing_reply"](self.event(command, outgoing=True))
        prompt = message(
            text="💸 请确认转账\n转出金额：666 茉莉\n预计税费：66.60 茉莉\n"
                 "预计到账：599.40 茉莉\n转账金额较大，请核对后确认！",
            uid=BOT, msg_id=confirmation_id, chat=CHAT, reply=command,
        )
        prompt.reply_markup = keyboard([
            [callback(), callback("取消转账")],
            [callback("确认并在五分钟内不再提醒")],
        ])
        await ctx.handlers["on_transfer_bot"](self.event(prompt))
        await ctx.drain()
        self.assertEqual(ctx.storage.data.get("agg:springsunday"), previous_accounting)
        return command, prompt

    async def dispatch(self, receipt, *, ctx=None, edited=False):
        ctx = ctx or self.ctx
        handlers = ctx.edited_handlers if edited else ctx.handlers
        await handlers["on_transfer_bot"](self.event(receipt))
        await ctx.drain()

    def total(self, ctx=None):
        ctx = ctx or self.ctx
        entry = ctx.storage.data.get("agg:springsunday", {}).get("out", {}).get(str(OTHER))
        return None if entry is None else (entry["count"], entry["total"])

    async def test_own_request_then_confirmation_preserves_actual_amount_and_ids(self):
        await self.seed()
        rows = self.ctx.storage.data["ssd:requests"]["items"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["command_id"], 99)
        self.assertEqual(rows[0]["confirmation_ids"], [100])
        self.assertEqual(rows[0]["amount"], "666")
        self.assertEqual((rows[0]["sender_id"], rows[0]["recipient_id"]), (OWN, OTHER))

    async def test_success_like_preview_with_live_buttons_never_records(self):
        command, _ = await self.seed()
        preview = success(msg_id=102)
        preview.reply_to_msg_id = command.id
        preview.get_reply_message.return_value = command
        preview.reply_markup = keyboard([[callback()]])
        await self.dispatch(preview)
        self.assertIsNone(self.total())
        self.assertIn(102, self.ctx.storage.data["ssd:requests"]["items"][0]["confirmation_ids"])

    async def test_success_reply_to_deleted_confirmation_records_once(self):
        await self.seed()
        receipt = success(reply_id=100)
        self.assertIsNone(await receipt.get_reply_message())
        await self.dispatch(receipt)
        await self.dispatch(receipt, edited=True)
        await self.dispatch(success(msg_id=102, reply_id=100))
        self.assertEqual(self.total(), (1, 666.0))

    async def test_deleted_confirmation_reference_without_identity_entities_still_records(self):
        await self.seed()
        await self.dispatch(success(reply_id=100, entities=False))
        self.assertEqual(self.total(), (1, 666.0))

    async def test_detached_success_after_deleted_confirmation_uses_verified_parties(self):
        await self.seed()
        await self.dispatch(success())
        self.assertEqual(self.total(), (1, 666.0))

    async def test_topic_root_success_preserves_source_and_records_only_once(self):
        await self.seed(topic=5)
        routed = success(reply_id=5)
        routed.reply_to = tl.MessageReplyHeader(
            forum_topic=True, reply_to_msg_id=5, reply_to_top_id=5,
        )
        await self.dispatch(routed)
        await self.dispatch(routed, edited=True)
        self.assertEqual(self.total(), (1, 666.0))

    async def test_correlated_success_sends_enabled_leaderboard_only_once(self):
        self.ctx.config['site_springsunday'] = ['on', 'lb_out']
        self.ctx.config['rank_output'] = 'text'
        target = NS(id=98, reply=AsyncMock(return_value=NS(id=900)))
        self.client.get_messages.return_value = target
        await self.seed()
        target.reply.assert_not_awaited()
        with patch.object(core, '_auto_delete', new_callable=AsyncMock) as delete, \
                patch.object(core, '_send_reply', AsyncMock(return_value=NS(id=900))) as send:
            await self.dispatch(success())
            await self.dispatch(success(), edited=True)
            self.assertEqual(self.total(), (1, 666.0))
            target.reply.assert_not_awaited()
            send.assert_awaited_once()
            self.assertIs(send.await_args.args[2], target)
            self.assertIn('<blockquote>', send.await_args.kwargs['text'])
            self.assertIn('666', send.await_args.kwargs['text'])
            delete.assert_awaited_once()

    async def test_restart_restores_confirmation_correlation_and_deduplication(self):
        await self.seed()
        await self.stop_context(self.ctx)
        restored = await self.start_context(self.ctx.storage)
        await self.dispatch(success(reply_id=100), ctx=restored)
        self.assertEqual(self.total(restored), (1, 666.0))
        await self.stop_context(restored)
        restarted = await self.start_context(restored.storage)
        await self.dispatch(success(reply_id=100), ctx=restarted)
        await self.dispatch(success(msg_id=102, reply_id=100), ctx=restarted)
        self.assertEqual(self.total(restarted), (1, 666.0))

    async def test_unknown_reply_does_not_fall_back_to_same_verified_parties(self):
        await self.seed()
        await self.dispatch(success(reply_id=10))
        self.assertIsNone(self.total())
        self.ctx.log.warning.assert_called()

    async def test_completed_and_pending_same_parties_amount_remain_ambiguous(self):
        await self.seed()
        await self.dispatch(success())
        self.assertEqual(self.total(), (1, 666.0))
        await self.seed(command_id=199, confirmation_id=200)
        await self.dispatch(success(msg_id=201))
        self.assertEqual(self.total(), (1, 666.0))
        self.ctx.log.warning.assert_called()

    async def test_old_success_resent_under_new_id_must_not_consume_pending_request(self):
        await self.seed()
        first = success()
        await self.dispatch(first)
        await self.seed(command_id=199, confirmation_id=200)
        duplicate = success(msg_id=202)
        self.assertEqual(duplicate.raw_text, first.raw_text)
        await self.dispatch(duplicate)
        self.assertEqual(self.total(), (1, 666.0))

    async def test_known_old_receipt_id_remains_bound_to_original_when_new_request_exists(self):
        await self.seed()
        await self.dispatch(success())
        await self.seed(command_id=199, confirmation_id=200)
        await self.dispatch(success(), edited=True)
        self.assertEqual(self.total(), (1, 666.0))
        requests = SSDRequests(self.ctx)
        await requests.initialize()
        original = requests.resolve(CHAT, OWN, 101, sender_id=OWN,
                                    recipient_id=OTHER, amount="666")
        self.assertEqual(original["command_id"], 99)


if __name__ == "__main__":
    unittest.main()

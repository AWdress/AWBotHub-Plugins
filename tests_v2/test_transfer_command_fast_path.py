"""Offline prefilter tests; successful receipts still require original identities."""
from __future__ import annotations

import asyncio
import copy
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.transfer import core


SSD_CHAT = -1002014253433
SKY_CHAT = -1001326208894
AUD_CHAT = -1002372175195


class Storage:
    def __init__(self):
        self.data = {}

    async def items(self):
        return list(self.data.items())

    async def get(self, key, default=None):
        return copy.deepcopy(self.data.get(key, default))

    async def set(self, key, value):
        self.data[key] = copy.deepcopy(value)


class Context:
    def __init__(self):
        self.config = {}
        self.storage = Storage()
        self.log = Mock()
        self.handlers = {}
        self.edited_handlers = {}
        self.cleanups = []
        self.tasks = []

    async def execute(self, operation, callback):
        return await callback()

    def create_task(self, coroutine, **options):
        task = asyncio.create_task(coroutine)
        self.tasks.append(task)
        return task

    async def drain(self):
        await asyncio.gather(*self.tasks)

    def on_message(self, **options):
        def register(handler):
            self.handlers[handler.__name__] = handler
            return handler
        return register

    def on_edited_message(self, **options):
        def register(handler):
            self.edited_handlers[handler.__name__] = handler
            return handler
        return register

    def on_api(self, *args, **options):
        return lambda handler: handler

    def add_cleanup(self, callback):
        self.cleanups.append(callback)


def message(*, text="hello", own=False, uid=None, msg_id=10, chat=SSD_CHAT, reply=None):
    sender = NS(id=uid or (111 if own else 222), is_self=own, first_name="Self" if own else "Other")
    result = NS(
        id=msg_id, chat_id=chat, raw_text=text, text=text, reply_to=None,
        reply_to_msg_id=getattr(reply, "id", None),
        get_sender=AsyncMock(return_value=sender), get_reply_message=AsyncMock(return_value=reply),
        edit=AsyncMock(), delete=AsyncMock(), reply=AsyncMock(), media=None,
    )
    result.edit.return_value = result
    return result


class TransferCommandFastPathTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ctx = Context()
        await core.setup(self.ctx)
        self.network_guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        self.network_guard.start()
        self.addCleanup(self.network_guard.stop)

    async def asyncTearDown(self):
        for cleanup in self.ctx.cleanups:
            result = cleanup()
            if result is not None:
                await result
        await asyncio.gather(*self.ctx.tasks, return_exceptions=True)

    def event(self, msg, *, own=True):
        return NS(
            message=msg, chat_id=msg.chat_id, client=NS(), is_reply=bool(msg.reply_to_msg_id),
            get_sender=msg.get_sender, get_reply_message=msg.get_reply_message, out=own,
        )

    def assert_no_identity_lookup(self, msg):
        msg.get_sender.assert_not_awaited()
        msg.get_reply_message.assert_not_awaited()

    async def test_unrelated_outgoing_command_in_ssd_chat_does_no_reply_chain_queries(self):
        for text in (".zf 3", ".ai 解释", ".生图 风景", "hello", "转账排行"):
            with self.subTest(text=text):
                msg = message(text=text, own=True, reply=message())
                event = self.event(msg)
                await self.ctx.handlers["cache_outgoing_reply"](event)
                await self.ctx.handlers["rank_command"](event)
                self.assert_no_identity_lookup(msg)
        self.assertNotIn("ssd:requests", self.ctx.storage.data)

    async def test_outside_configured_groups_skips_all_prepare_calls(self):
        msg = message(text="+5", own=True, chat=-100999999, reply=message())
        for name in ("cache_outgoing_reply", "cache_incoming_plus", "on_transfer_bot"):
            await self.ctx.handlers[name](self.event(msg))
        self.assert_no_identity_lookup(msg)

    async def test_rank_command_keeps_custom_name_arguments_and_needs_no_identity(self):
        self.ctx.config["rank_command"] = "榜单@Test"
        for text in (".榜单@Test SSD in", "/榜单@Test SSD in"):
            with self.subTest(text=text):
                msg = message(text=text, own=True, reply=message())
                with patch.object(core, "_do_rank_command", new_callable=AsyncMock) as rank:
                    await self.ctx.handlers["rank_command"](self.event(msg))
                    await self.ctx.drain()
                    rank.assert_awaited_once()
                    self.assertIs(rank.await_args.args[2], msg)
                    self.assertEqual(rank.await_args.args[3], ["SSD", "in"])
                self.assert_no_identity_lookup(msg)

    async def test_rank_empty_data_still_edits_result_without_identity(self):
        msg = message(text=".转账排行", own=True)
        await self.ctx.handlers["rank_command"](self.event(msg))
        await self.ctx.drain()
        self.assertEqual(msg.edit.await_args_list[-1].args[0], "暂无任何转账数据。")
        self.assert_no_identity_lookup(msg)

    async def test_unrelated_incoming_plus_cache_does_no_rpc(self):
        for chat in (SSD_CHAT, SKY_CHAT):
            msg = message(text=".other", chat=chat, reply=message())
            await self.ctx.handlers["cache_incoming_plus"](self.event(msg, own=False))
            self.assert_no_identity_lookup(msg)

    async def test_valid_fixed_and_random_ssd_requests_keep_verified_identity_chain(self):
        for text in ("+666", "+1-1000"):
            with self.subTest(text=text):
                target = message(msg_id=9)
                msg = message(text=text, own=True, reply=target, msg_id=20 if text == "+666" else 21)
                await self.ctx.handlers["cache_outgoing_reply"](self.event(msg))
                msg.get_sender.assert_awaited_once_with()
                msg.get_reply_message.assert_awaited_once_with()
                target.get_sender.assert_awaited_once_with()
                target.get_reply_message.assert_awaited_once_with()
                records = self.ctx.storage.data["ssd:requests"]["items"]
                row = next(row for row in records if row["command_id"] == msg.id)
                self.assertEqual((row["own_id"], row["recipient_id"], row["direction"]), (111, 222, "out"))
                self.assertEqual(row["amount"], "666" if text == "+666" else None)

    async def test_incoming_ssd_plus_still_verifies_reply_to_self(self):
        target = message(own=True, msg_id=9)
        msg = message(text="+10", reply=target)
        await self.ctx.handlers["cache_incoming_plus"](self.event(msg, own=False))
        records = self.ctx.storage.data["ssd:requests"]["items"]
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["direction"], records[0]["own_id"], records[0]["sender_id"]), ("in", 111, 222))

    async def test_ssd_self_to_self_request_is_not_cached(self):
        target = message(own=True, msg_id=9)
        msg = message(text="+5", own=True, reply=target)
        await self.ctx.handlers["cache_outgoing_reply"](self.event(msg))
        self.assertNotIn("ssd:requests", self.ctx.storage.data)

    async def test_hdsky_outgoing_reply_cache_keeps_legacy_semantics_without_prepare(self):
        target = message(chat=SKY_CHAT, msg_id=9)
        msg = message(text="+5", own=True, chat=SKY_CHAT, reply=target)
        await self.ctx.handlers["cache_outgoing_reply"](self.event(msg))
        self.assert_no_identity_lookup(msg)
        receipt = message(chat=SKY_CHAT, uid=8907007783)
        with patch.object(core, "_handle_hdsky", new_callable=AsyncMock) as handle:
            await self.ctx.handlers["on_transfer_bot"](self.event(receipt, own=False))
            self.assertEqual(handle.await_args.args[5], {SKY_CHAT: 9})

    async def test_hdsky_incoming_plus_still_verifies_self_recipient(self):
        target = message(own=True, msg_id=9, chat=SKY_CHAT)
        msg = message(text="+5", chat=SKY_CHAT, reply=target)
        await self.ctx.handlers["cache_incoming_plus"](self.event(msg, own=False))
        receipt = message(chat=SKY_CHAT, uid=8907007783)
        with patch.object(core, "_handle_hdsky", new_callable=AsyncMock) as handle:
            await self.ctx.handlers["on_transfer_bot"](self.event(receipt, own=False))
            cached_senders = handle.await_args.args[6]
            self.assertEqual(len(cached_senders), 1)
            self.assertEqual(cached_senders[0][:3], (5.0, 222, "Other"))

    async def test_bot_receipt_retains_sender_authentication_and_full_reply_chain(self):
        target = message(own=True, msg_id=8, chat=AUD_CHAT)
        request = message(msg_id=9, chat=AUD_CHAT, reply=target)
        receipt = message(text="成功", uid=2053736484, chat=AUD_CHAT, reply=request)
        with patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
            await self.ctx.handlers["on_transfer_bot"](self.event(receipt, own=False))
            handle.assert_awaited_once()
            prepared = handle.await_args.args[3]
            self.assertEqual(prepared._v2_sender.id, 2053736484)
            self.assertIs(prepared._v2_reply._v2_reply, target)
            self.assertTrue(target._v2_sender.is_self)
        spoof = message(text="成功", uid=123456, chat=AUD_CHAT)
        with patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
            await self.ctx.handlers["on_transfer_bot"](self.event(spoof, own=False))
            handle.assert_not_awaited()

    async def test_cancellation_of_valid_request_identity_rpc_propagates(self):
        msg = message(text="+5", own=True, reply=message())
        msg.get_sender.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.ctx.handlers["cache_outgoing_reply"](self.event(msg))
        self.assertNotIn("ssd:requests", self.ctx.storage.data)

    async def test_unrelated_edited_sender_is_rejected_before_full_reply_chain(self):
        for chat in (SSD_CHAT, SKY_CHAT, AUD_CHAT):
            with self.subTest(chat=chat):
                target = message(chat=chat)
                msg = message(text="命令结果", own=True, chat=chat, reply=target)
                event = self.event(msg)
                event.sender_id = 111
                await self.ctx.edited_handlers["on_transfer_bot"](event)
                self.assert_no_identity_lookup(msg)
                self.assert_no_identity_lookup(target)
        self.assertEqual(self.ctx.storage.data, {})

    async def test_matching_local_sender_keeps_full_entity_authentication(self):
        target = message(own=True, msg_id=8, chat=AUD_CHAT)
        request = message(msg_id=9, chat=AUD_CHAT, reply=target)
        msg = message(uid=2053736484, chat=AUD_CHAT, reply=request)
        event = self.event(msg, own=False)
        event.sender_id = 2053736484
        with patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
            await self.ctx.edited_handlers["on_transfer_bot"](event)
        handle.assert_awaited_once()
        msg.get_sender.assert_awaited_once_with()
        msg.get_reply_message.assert_awaited_once_with()
        request.get_sender.assert_awaited_once_with()
        target.get_sender.assert_awaited_once_with()

        spoof = message(uid=999, chat=AUD_CHAT)
        event = self.event(spoof, own=False)
        event.sender_id = 2053736484
        with patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
            await self.ctx.edited_handlers["on_transfer_bot"](event)
        spoof.get_sender.assert_awaited_once_with()
        handle.assert_not_awaited()

    async def test_unknown_zero_and_marked_channel_sender_keep_original_fallback(self):
        for sender_id in (None, 0, -1002053736484, "2053736484"):
            with self.subTest(sender_id=sender_id):
                msg = message(uid=2053736484, chat=AUD_CHAT)
                event = self.event(msg, own=False)
                event.sender_id = sender_id
                with patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
                    await self.ctx.edited_handlers["on_transfer_bot"](event)
                msg.get_sender.assert_awaited_once_with()
                handle.assert_awaited_once()

    async def test_unrestricted_site_keeps_entity_lookup_with_unmatched_known_sender(self):
        sites = core.build_active_sites(self.ctx.config)
        known_site = sites[AUD_CHAT][0]
        sites[AUD_CHAT] = [known_site, known_site._replace(bot_id=0, site_name="wildcard")]
        msg = message(uid=999, chat=AUD_CHAT)
        event = self.event(msg, own=False)
        event.sender_id = 999
        with patch.object(core, "build_active_sites", return_value=sites), \
                patch.object(core, "_handle_generic", new_callable=AsyncMock) as handle:
            await self.ctx.edited_handlers["on_transfer_bot"](event)
        msg.get_sender.assert_awaited_once_with()
        handle.assert_awaited_once()
        self.assertEqual(handle.await_args.args[4].site_name, "wildcard")

    async def test_matching_sender_identity_cancellation_still_propagates(self):
        msg = message(uid=2053736484, chat=AUD_CHAT)
        event = self.event(msg, own=False)
        event.sender_id = 2053736484
        msg.get_sender.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.ctx.edited_handlers["on_transfer_bot"](event)


if __name__ == "__main__":
    unittest.main()

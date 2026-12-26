"""Offline final-result cards, pet artwork and irreversible-operation boundaries."""
from __future__ import annotations

import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.digital_pet import core as pet
from plugins_v2.zhuque_lottery import core as zhuque
from tests_v2.test_public_game_posters import CHAT, Context, delivery, message


class PetPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        self.contexts = []
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)

    async def asyncTearDown(self):
        for ctx in self.contexts:
            await pet.teardown(ctx)
            await ctx.close()

    async def context(self, current_pet=None, **config):
        ctx = Context({"auto_delete_replies": False, "random_events_enabled": False, **config})
        if self.expected_style != "poster":
            ctx.config["message_style"] = self.expected_style
        ctx.bot = SimpleNamespace(send_message=AsyncMock(), send_file=AsyncMock())
        ctx.cron = {}
        ctx.schedule_interval = lambda name, callback, **kwargs: ctx.cron.update({name: callback})
        ctx.storage.items.return_value = ({
            "pet_7": json.dumps(current_pet.to_dict()), "pet_owners_list": "[7]",
        } if current_pet else {})
        self.contexts.append(ctx)
        await pet.setup(ctx)
        return ctx

    def event(self, text):
        item = message(70, text, out=True)
        client = SimpleNamespace(send_file=AsyncMock(return_value=message(90)), send_message=AsyncMock())
        return SimpleNamespace(message=item, client=client, chat_id=CHAT, raw_text=text,
                               get_sender=AsyncMock(return_value=SimpleNamespace(id=7)))

    async def command(self, ctx, event):
        await ctx.handlers["pet_commands"](event)
        await ctx.finish_command("digital-pet-command")

    async def test_adoption_uses_one_card_and_removes_processing_message(self):
        ctx = await self.context()
        event = self.event(".领养 新朋友")
        with patch.object(pet, "send_poster", AsyncMock(return_value=delivery())) as send:
            await self.command(ctx, event)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertIn("新朋友", send.await_args.args[2])
        event.message.edit.assert_awaited_once_with("处理中…")
        event.message.delete.assert_awaited_once()
        event.client.send_file.assert_not_awaited()
        event.client.send_message.assert_not_awaited()
        self.assertTrue(any(call.args[0] == "pet_7" for call in ctx.storage.set.await_args_list))

    async def test_inventory_and_item_result_use_one_card_and_keep_state_change(self):
        for command in (".背包", ".使用 零食"):
            with self.subTest(command=command):
                current = pet.Pet(7, "小白", "电子狗 🐕", inventory={"零食": 2})
                ctx = await self.context(current)
                event = self.event(command)
                with patch.object(pet, "send_poster", AsyncMock(return_value=delivery())) as send:
                    await self.command(ctx, event)
                send.assert_awaited_once()
                self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
                self.assertIn("零食", send.await_args.args[2])
                event.client.send_message.assert_not_awaited()
                event.message.delete.assert_awaited_once()
                if command.startswith(".使用"):
                    saved = next(call.args[1] for call in reversed(ctx.storage.set.await_args_list)
                                 if call.args[0] == "pet_7")
                    self.assertEqual(json.loads(saved)["inventory"]["零食"], 1)

    async def test_level_up_is_in_original_action_image_caption(self):
        current = pet.Pet(7, "小白", "电子狗 🐕", xp=95)
        ctx = await self.context(current)
        event = self.event(".喂食")
        with patch.object(pet, "send_poster", AsyncMock()) as send:
            await self.command(ctx, event)
        event.client.send_file.assert_awaited_once()
        self.assertTrue(str(event.client.send_file.await_args.args[1]).endswith("dog_feed.png"))
        caption = event.client.send_file.await_args.kwargs["caption"]
        self.assertIn("升级了", caption)
        self.assertIn("**2** 级", caption)
        self.assertIn("快乐度额外 +8", caption)
        event.message.edit.assert_awaited_once_with("处理中…")
        event.message.delete.assert_awaited_once()
        send.assert_not_awaited()

    async def test_interaction_without_art_keeps_upgrade_and_result_in_one_card(self):
        ctx = await self.context(pet.Pet(7, "小白", "电子狗 🐕", xp=95), use_fullbody_art=False)
        event = self.event(".喂食")
        with patch.object(pet, "send_poster", AsyncMock(return_value=delivery())) as send:
            await self.command(ctx, event)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertIn("升级了", send.await_args.args[2])
        self.assertIn("升级奖励", send.await_args.args[2])
        event.client.send_file.assert_not_awaited()
        event.message.edit.assert_awaited_once_with("处理中…")

    async def test_uncertain_art_send_never_sends_replacement_card(self):
        ctx = await self.context(pet.Pet(7, "小白", "电子狗 🐕", xp=95))
        event = self.event(".喂食")
        event.client.send_file.side_effect = TimeoutError
        with patch.object(pet, "send_poster", AsyncMock()) as send:
            await self.command(ctx, event)
        event.client.send_file.assert_awaited_once()
        send.assert_not_awaited()
        event.message.delete.assert_not_awaited()

    async def test_existing_status_and_profile_art_are_preserved(self):
        for command, suffix in ((".状态", "dog_normal.png"), (".档案", "dog_stage1.png")):
            with self.subTest(command=command):
                ctx = await self.context(pet.Pet(7, "小白", "电子狗 🐕"))
                event = self.event(command)
                with patch.object(pet, "send_poster", AsyncMock()) as send:
                    await self.command(ctx, event)
                event.client.send_file.assert_awaited_once()
                self.assertTrue(str(event.client.send_file.await_args.args[1]).endswith(suffix))
                send.assert_not_awaited()

    async def test_periodic_brief_is_one_card_with_same_owner(self):
        ctx = await self.context(pet.Pet(7, "小白", "电子狗 🐕"), daily_brief_chance_percent=100)
        with patch.object(pet, "send_poster", AsyncMock(return_value=delivery())) as send, \
                patch.object(pet.asyncio, "sleep", AsyncMock()):
            await ctx.cron["宠物状态与提醒"]()
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertEqual(send.await_args.args[:2], (ctx.bot, 7))
        self.assertIn("近况播报", send.await_args.args[2])
        ctx.bot.send_message.assert_not_awaited()

    async def test_uncertain_heartbeat_never_falls_back_or_sends_after_teardown(self):
        ctx = await self.context(pet.Pet(7, "小白", "电子狗 🐕"), daily_brief_chance_percent=100)
        with patch.object(pet, "send_poster", AsyncMock(side_effect=TimeoutError)) as send, \
                patch.object(pet.asyncio, "sleep", AsyncMock()):
            await ctx.cron["宠物状态与提醒"]()
            await pet.teardown(ctx)
            await ctx.cron["宠物状态与提醒"]()
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        ctx.bot.send_message.assert_not_awaited()

    async def test_result_card_cleanup_uses_delivery_and_configured_delay(self):
        ctx = await self.context(auto_delete_replies=True, delete_delay_seconds=12)
        event = self.event(".领养 小白")
        card = delivery()
        with patch.object(pet, "send_poster", AsyncMock(return_value=card)), \
                patch.object(pet.asyncio, "sleep", AsyncMock()) as sleep:
            await self.command(ctx, event)
            cleanup = next(task for task in ctx.tasks if task.get_name() == "digital-pet-photo-cleanup")
            await cleanup
        sleep.assert_awaited_once_with(12)
        card.delete.assert_awaited_once()


class ZhuquePosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        self.client = SimpleNamespace(send_message=AsyncMock(), send_file=AsyncMock())
        self.ctx = SimpleNamespace(config={"owner_notify": False, "prize_tasks": 2}, user=self.client,
                                   log=Mock(), notify=AsyncMock())
        if self.expected_style != "poster":
            self.ctx.config["message_style"] = self.expected_style
        self.message = message()
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)

    async def test_query_sends_one_card_and_escapes_display_name(self):
        api = SimpleNamespace(get_info=AsyncMock(return_value={
            "id": 7, "username": "<Alice>", "name": "等级", "bonus": 12345,
            "upload": 2 * 1024 ** 4, "download": 1024 ** 4,
        }))
        with patch.object(zhuque, "send_poster", AsyncMock(return_value=delivery())) as send:
            await zhuque._handle_getinfo(self.ctx, lambda: api, self.message,
                                         status=self.message, client=self.client)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertEqual(send.await_args.args[:2], (self.client, CHAT))
        self.assertIn("&lt;Alice&gt;", send.await_args.args[2])
        self.assertIn("2.00 TiB", send.await_args.args[2])
        self.message.edit.assert_not_awaited()
        self.message.delete.assert_awaited_once()

    async def test_spin_keeps_each_progress_edit_then_sends_one_final_card(self):
        api = SimpleNamespace(spin_once=AsyncMock(return_value=7))
        order = []
        self.message.edit.side_effect = lambda text: order.append("progress")

        async def send(*args, **kwargs):
            order.append("poster")
            return delivery()

        self.message.delete.side_effect = lambda: order.append("delete")
        with patch.object(zhuque, "send_poster", AsyncMock(side_effect=send)) as poster:
            stats = await zhuque._spin_wheel(self.ctx, api, 501, self.client, self.message)
        self.assertEqual(order, ["progress", "progress", "poster", "delete"])
        self.assertEqual(api.spin_once.await_count, 501)
        self.assertEqual(stats["cost"], 501 * zhuque.SPIN_COST)
        poster.assert_awaited_once()
        self.assertEqual(poster.await_args.kwargs["style"], self.expected_style)
        self.assertIn("成功 501 次", poster.await_args.args[2])
        self.client.send_message.assert_not_awaited()

    async def test_unknown_final_spin_send_never_spins_or_sends_again(self):
        api = SimpleNamespace(spin_once=AsyncMock(return_value=5))
        with patch.object(zhuque, "send_poster", AsyncMock(side_effect=TimeoutError)) as send:
            with self.assertRaises(TimeoutError):
                await zhuque._spin_wheel(self.ctx, api, 1, self.client, self.message)
        api.spin_once.assert_awaited_once()
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.message.delete.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_recycle_preserves_amount_and_sends_one_final_card(self):
        api = SimpleNamespace(list_backpack=AsyncMock(return_value={2: 4}),
                              recycle_card=AsyncMock(return_value=4))
        with patch.object(zhuque, "send_poster", AsyncMock(return_value=delivery())) as send:
            await zhuque._handle_card(self.ctx, lambda: api, self.message, ["2", "10"],
                                      status=self.message, client=self.client)
        api.recycle_card.assert_awaited_once_with(2, 4)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertIn("回收 4/4 张", send.await_args.args[2])
        self.assertIn("320,000", send.await_args.args[2])
        self.message.delete.assert_awaited_once()
        self.message.edit.assert_not_awaited()

    async def test_unknown_recycle_receipt_never_replays_recycle(self):
        api = SimpleNamespace(list_backpack=AsyncMock(return_value={2: 4}),
                              recycle_card=AsyncMock(return_value=4))
        with patch.object(zhuque, "send_poster", AsyncMock(side_effect=TimeoutError)) as send:
            with self.assertRaises(TimeoutError):
                await zhuque._handle_card(self.ctx, lambda: api, self.message, ["2", "10"],
                                          status=self.message, client=self.client)
        api.recycle_card.assert_awaited_once_with(2, 4)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.client.send_message.assert_not_awaited()


class ReceiptPetPosterTests(PetPosterTests):
    expected_style = "receipt"


class ReceiptZhuquePosterTests(ZhuquePosterTests):
    expected_style = "receipt"


if __name__ == "__main__":
    unittest.main()

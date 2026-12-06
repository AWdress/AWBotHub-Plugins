"""Offline checks for public cards, stable payment anchors and command cleanup."""
from __future__ import annotations

import asyncio
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
from PIL import Image

from plugins_v2.bomb_game import game as bomb
from plugins_v2.bomb_game import state as bomb_state
from plugins_v2.keyword_auto_reply import core as keyword
from plugins_v2.quiz_game import core as quiz


CHAT = -100123


def delivery(message_id=501, chat_id=CHAT):
    return SimpleNamespace(id=message_id, ids=[message_id] if message_id else [],
                           _chat_id=chat_id, confirmed=bool(message_id), delete=AsyncMock())


def message(message_id=20, text="", *, out=False):
    value = SimpleNamespace(id=message_id, chat_id=CHAT, text=text, raw_text=text,
                            out=out, media=None, edit=AsyncMock(), delete=AsyncMock(), reply=AsyncMock())
    value.edit.return_value = value
    return value


class Context:
    def __init__(self, config=None):
        self.config = config or {}
        self.log = Mock()
        self.storage = SimpleNamespace(get=AsyncMock(return_value=[]), items=AsyncMock(return_value={}),
                                       set=AsyncMock(), delete=AsyncMock())
        self.handlers = {}
        self.tasks = []
        self.cleanups = []

    def on_message(self, **kwargs):
        def register(callback):
            self.handlers[callback.__name__] = callback
            return callback
        return register

    def on_api(self, *args, **kwargs):
        return lambda callback: callback

    def add_cleanup(self, callback):
        self.cleanups.append(callback)

    def create_task(self, coroutine, *, name=None):
        task = asyncio.create_task(coroutine, name=name)
        self.tasks.append(task)
        return task

    async def execute(self, operation, callback):
        return await callback()

    async def close(self):
        for task in self.tasks:
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)

    async def finish_command(self, name):
        await asyncio.gather(*(task for task in self.tasks if task.get_name() == name))


class BombPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.ctx = Context({"auto_delete_enabled": False})
        self.state = SimpleNamespace(
            start_game=AsyncMock(return_value=True), end_game=AsyncMock(),
            is_game_active=Mock(return_value=False), get_wait_time=Mock(return_value=60),
            get_entry_fee=Mock(return_value=888), set_start_message_id=AsyncMock(),
            get_start_message_id=Mock(return_value=501),
            get_pool_info=Mock(return_value={"amount": 2000, "participants": 2,
                                             "pool_ratio": 0.5, "entry_fee": 888}),
            get_participant_ids=Mock(return_value=[2, 3]),
        )
        self.game = bomb.NumberBombGame(self.ctx, self.state, set())
        self.game._track = lambda coroutine: coroutine.close()
        self.client = SimpleNamespace(send_message=AsyncMock(), delete_messages=AsyncMock(),
                                      get_entity=AsyncMock(return_value=SimpleNamespace(first_name="Alice", last_name="")))
        self.message = message()
        self.message._bomb_sender = SimpleNamespace(id=7, first_name="Alice")

    async def test_start_stores_single_photo_as_payment_reply_anchor(self):
        with patch.object(bomb, "send_poster", AsyncMock(return_value=delivery())) as send:
            self.assertTrue(await self.game.start_game(self.client, self.message, 7))
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.state.set_start_message_id.assert_awaited_once_with(CHAT, 501)
        self.assertIn("回复", send.await_args.args[2])
        self.assertIn("<code>+888</code>", send.await_args.args[2])
        self.client.send_message.assert_not_awaited()

    async def test_participant_refresh_edits_existing_anchor_only(self):
        with patch.object(bomb, "edit_poster", AsyncMock(return_value=delivery())) as edit, \
                patch.object(bomb, "send_poster", AsyncMock()) as send:
            await self.game.update_start_message_with_participants(self.client, CHAT)
        edit.assert_awaited_once()
        self.assertEqual(edit.await_args.kwargs["style"], self.expected_style)
        self.assertEqual(edit.await_args.args[:3], (self.client, CHAT, 501))
        self.assertIn("Alice", edit.await_args.args[3])
        self.state.set_start_message_id.assert_not_awaited()
        send.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_unknown_photo_result_is_not_retried_or_used_as_anchor(self):
        with patch.object(bomb, "send_poster", AsyncMock(return_value=delivery(None))) as send:
            self.assertFalse(await self.game.start_game(self.client, self.message, 7))
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.state.set_start_message_id.assert_not_awaited()
        self.state.end_game.assert_awaited_once_with(CHAT)
        self.client.send_message.assert_not_awaited()

    async def test_uncertain_participant_edit_never_reposts_payment_anchor(self):
        with patch.object(bomb, "edit_poster", AsyncMock(side_effect=TimeoutError)) as edit, \
                patch.object(bomb, "send_poster", AsyncMock()) as send:
            await self.game.update_start_message_with_participants(self.client, CHAT)
        edit.assert_awaited_once()
        self.assertEqual(edit.await_args.kwargs["style"], self.expected_style)
        send.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_settlement_keeps_plain_payment_and_one_result_card(self):
        self.state.get_game_info = Mock(return_value={"continuous": False, "admin_id": 7})
        self.state.calculate_pool_reward = Mock(return_value=(1000, 1000))
        self.state.get_last_game_message_id = Mock(return_value=300)
        self.state.end_game_and_cleanup = AsyncMock()
        with patch.object(bomb, "send_poster", AsyncMock(return_value=delivery())) as send:
            await self.game.handle_bomb_explosion_with_pool(self.client, self.message, CHAT, 7, 42)
        self.message.reply.assert_awaited_once_with("+1000")
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.state.end_game_and_cleanup.assert_awaited_once_with(self.client, CHAT, 7)
        self.client.send_message.assert_not_awaited()

    async def test_receipt_timeout_does_not_leave_paid_game_open(self):
        self.state.get_game_info = Mock(return_value={"continuous": False, "admin_id": 7})
        self.state.calculate_pool_reward = Mock(return_value=(1000, 1000))
        self.state.get_last_game_message_id = Mock(return_value=None)
        self.state.end_game_and_cleanup = AsyncMock()
        with patch.object(bomb, "send_poster", AsyncMock(side_effect=TimeoutError)) as send:
            await self.game.handle_bomb_explosion_with_pool(self.client, self.message, CHAT, 7, 42)
        self.message.reply.assert_awaited_once_with("+1000")
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.state.end_game_and_cleanup.assert_awaited_once_with(self.client, CHAT, 7)

    async def test_no_delete_group_applies_to_delivery_wrapper(self):
        self.ctx.config.update({"auto_delete_enabled": True, "no_delete_groups": str(CHAT)})
        track = Mock()
        self.game._track = track
        await self.game._schedule_auto_delete(delivery())
        track.assert_not_called()

    async def test_refund_commands_stay_plain_and_summary_is_single_card(self):
        state = bomb_state.GameStateManager(self.ctx)
        info = {"pool_amount": 100, "participants": {
            "2": {"amount": 40, "message_id": 80}, "3": {"amount": 60, "message_id": 81},
        }}
        with patch.object(bomb_state, "send_poster", AsyncMock(return_value=delivery())) as send:
            self.assertTrue(await state._return_pool_to_participants(self.client, CHAT, info))
        self.assertEqual(self.client.send_message.await_count, 2)
        self.client.send_message.assert_any_await(CHAT, "+40", reply_to=80)
        self.client.send_message.assert_any_await(CHAT, "+60", reply_to=81)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)

    async def test_refund_receipt_timeout_does_not_mark_paid_refund_for_retry(self):
        state = bomb_state.GameStateManager(self.ctx)
        info = {"pool_amount": 40, "participants": {"2": {"amount": 40, "message_id": 80}}}
        with patch.object(bomb_state, "send_poster", AsyncMock(side_effect=TimeoutError)) as send:
            self.assertTrue(await state._return_pool_to_participants(self.client, CHAT, info))
        self.client.send_message.assert_awaited_once_with(CHAT, "+40", reply_to=80)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)

    async def test_long_participant_list_keeps_payment_anchor_and_compact_three_name_preview(self):
        participants = list(range(1, 41))
        self.state.get_participant_ids.return_value = participants
        self.state.get_pool_info.return_value.update({"amount": 40 * 888, "participants": 40})
        self.client.get_entity.side_effect = lambda uid: SimpleNamespace(first_name=f"Member{uid:03}", last_name="")
        self.client.edit_message = AsyncMock(return_value=message(501, out=True))
        with patch.object(bomb, "edit_poster", wraps=bomb.edit_poster) as edit, \
                patch.object(bomb, "send_poster", AsyncMock()) as send:
            await self.game.update_start_message_with_participants(self.client, CHAT)
        edit.assert_awaited_once()
        self.assertEqual(edit.await_args.kwargs["style"], self.expected_style)
        self.client.edit_message.assert_awaited_once()
        args, options = self.client.edit_message.await_args
        self.assertEqual(args[:2], (CHAT, 501))
        caption = args[2]
        for name in ("Member001", "Member002", "Member003"):
            self.assertIn(name, caption)
        self.assertNotIn("Member004", caption)
        self.assertNotIn("Member040", caption)
        self.assertIn("共 40 项", caption)
        self.assertIn("<code>+888</code>", caption)
        with Image.open(BytesIO(options["file"].getvalue())) as image:
            self.assertEqual(image.size, (1000, 500))
        self.assertEqual(self.state.get_participant_ids.return_value, participants)
        self.state.set_start_message_id.assert_not_awaited()
        send.assert_not_awaited()
        self.client.send_message.assert_not_awaited()


class QuizPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.ctx = Context()
        quiz._active.clear()
        quiz._starting.clear()
        quiz._cancelled_starts.clear()
        quiz._tasks.clear()
        await quiz.setup(self.ctx)
        self.client = SimpleNamespace(send_message=AsyncMock(), send_file=AsyncMock())

    async def asyncTearDown(self):
        await self.ctx.close()
        quiz._active.clear()
        quiz._tasks.clear()

    def event(self, text, *, out=False):
        item = message(text=text, out=out)
        return SimpleNamespace(message=item, client=self.client, chat_id=CHAT, is_group=True, out=out,
                               get_sender=AsyncMock(return_value=SimpleNamespace(id=2, first_name="Alice")),
                               get_chat=AsyncMock(return_value=SimpleNamespace(title="Game group")))

    def running_game(self):
        question = message(10, "Question")
        quiz._active[CHAT] = {
            "chat_id": CHAT, "q": "Question", "a": "Answer", "aliases": [], "task": None,
            "round": 1, "total_rounds": 1, "scores": {}, "last_winner_id": 0, "streak_count": 0,
            "answering": False, "messages": [question], "question_msg": question,
        }
        return question

    async def test_final_correct_answer_preserves_payment_and_cleans_question(self):
        question = self.running_game()
        event = self.event("Answer")
        reward = message(30, "+500")
        event.message.reply.return_value = reward
        with patch.object(quiz, "send_poster", AsyncMock(return_value=delivery())) as send:
            await self.ctx.handlers["on_group_message"](event)
        event.message.reply.assert_awaited_once_with("+500")
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertIn("Alice 500魔力", send.await_args.args[2])
        self.assertNotIn(CHAT, quiz._active)
        self.assertGreaterEqual(question.delete.await_count, 1)
        reward.delete.assert_awaited_once()
        self.client.send_message.assert_not_awaited()

    async def test_picture_question_keeps_original_clue_media_and_one_caption(self):
        self.ctx.config["question_count"] = 1
        event = self.event("开启答题", out=True)
        clue = message(90, "question caption")
        self.client.send_file.return_value = clue
        question = {"q": "这段文字应当隐藏", "a": "Answer", "image_path": "original-clue.png"}
        with patch.object(quiz, "fetch_from_ai", AsyncMock(return_value=[question])), \
                patch.object(quiz, "send_poster", AsyncMock()) as send:
            await self.ctx.handlers["on_owner_command"](event)
            await self.ctx.finish_command("quiz-game-command")
        self.client.send_file.assert_awaited_once()
        self.assertEqual(self.client.send_file.await_args.args, (CHAT, "original-clue.png"))
        caption = self.client.send_file.await_args.kwargs["caption"]
        self.assertIn("观察图片中的线索", caption)
        self.assertNotIn("这段文字应当隐藏", caption)
        self.assertIs(quiz._active[CHAT]["question_msg"], clue)
        send.assert_not_awaited()

    async def test_owner_stop_emits_one_card_and_removes_processing_message(self):
        self.running_game()
        event = self.event("结束答题", out=True)
        with patch.object(quiz, "send_poster", AsyncMock(return_value=delivery())) as send:
            await self.ctx.handlers["on_owner_command"](event)
            await self.ctx.finish_command("quiz-game-command")
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        event.message.delete.assert_awaited_once()
        self.client.send_message.assert_not_awaited()

    async def test_uncertain_final_poster_is_never_resent_as_text(self):
        self.running_game()
        event = self.event("Answer")
        event.message.reply.return_value = message(30, "+500")
        with patch.object(quiz, "send_poster", AsyncMock(side_effect=TimeoutError)) as send:
            with self.assertRaises(TimeoutError):
                await self.ctx.handlers["on_group_message"](event)
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        event.message.reply.assert_awaited_once_with("+500")
        self.client.send_message.assert_not_awaited()


class KeywordPosterTests(unittest.IsolatedAsyncioTestCase):
    expected_style = "poster"

    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.ctx = Context({"delete_after": 60})
        await keyword.setup(self.ctx)
        keyword._storage_state[keyword._LEADERBOARD_KV_KEY] = [
            {"account": "7", "chat_id": CHAT, "user_id": 2, "name": "Alice", "count": 10, "last_time": 1},
        ]
        self.client = SimpleNamespace(me=SimpleNamespace(id=7), send_message=AsyncMock(),
                                      get_entity=AsyncMock(return_value=SimpleNamespace(id=2, first_name="Alice", last_name="")))

    async def asyncTearDown(self):
        await self.ctx.close()
        keyword._pending_tasks.clear()
        keyword._storage_tasks.clear()

    async def test_leaderboard_keeps_reply_target_and_deletes_delivered_card(self):
        item = message(70, ".羊毛榜", out=True)
        event = SimpleNamespace(message=item, client=self.client, chat_id=CHAT, is_group=True,
                                get_sender=AsyncMock(return_value=SimpleNamespace(id=7)))
        card = delivery()
        with patch.object(keyword, "send_poster", AsyncMock(return_value=card)) as send, \
                patch.object(keyword.asyncio, "sleep", AsyncMock()):
            await self.ctx.handlers["leaderboard_command"](event)
            await self.ctx.finish_command("keyword-rank-command")
            cleanup = next(task for task in self.ctx.tasks if task.get_name() == "关键词回复自动删除")
            await cleanup
        send.assert_awaited_once()
        self.assertEqual(send.await_args.kwargs["style"], self.expected_style)
        self.assertEqual(send.await_args.kwargs["reply_to"], 70)
        self.assertIn("Alice", send.await_args.args[2])
        self.client.send_message.assert_not_awaited()
        item.delete.assert_awaited_once()
        # The ordinary cleanup uses the delivery wrapper's exact IDs, without
        # scanning unrelated messages or sending a separate caption message.
        card.delete.assert_awaited_once()


class ReceiptBombPosterTests(BombPosterTests):
    """The alternate visual style must not alter payment or reply anchors."""
    expected_style = "receipt"

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.ctx.config["message_style"] = self.expected_style


class ReceiptQuizPosterTests(QuizPosterTests):
    expected_style = "receipt"

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.ctx.config["message_style"] = self.expected_style


class ReceiptKeywordPosterTests(KeywordPosterTests):
    expected_style = "receipt"

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.ctx.config["message_style"] = self.expected_style


if __name__ == "__main__":
    unittest.main()

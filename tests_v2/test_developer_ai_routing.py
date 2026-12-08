"""Bounded developer-assistant AI routing, using fake Bot/model/auth callbacks only."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.platform_release.interactions import DeveloperAssistant, STATE_KEY
from tests_v2.test_developer_docs_routing import BOT, CHAT, SENDER, TOKEN, Context


QUESTION = "平台中的一个新功能要怎样配置才合理？"
ANSWER = "<b>配置建议</b>\n先查看对应设置，再核对使用手册。"


class AIContext(Context):
    def __init__(self, config=None, storage=None):
        values = {
            "wiki_enabled": False, "keyword_enabled": False,
            "bug_feedback_enabled": False, "ai_enabled": True,
            "ai_requests_per_minute": 120,
        }
        values.update(config or {})
        super().__init__(values, storage)
        self.created_tasks = []
        self.task_names = []
        self.execute = AsyncMock(side_effect=self._execute)
        self.ai = NS(is_available=Mock(return_value=True))

    @staticmethod
    async def _execute(operation, callback):
        if operation != "assistant:ai-reply":
            raise AssertionError("unexpected operation name")
        return await callback()

    def create_task(self, coroutine, *, name):
        # This is the fake platform owner of plugin tasks, not plugin code.
        task = asyncio.create_task(coroutine, name=name)
        self.created_tasks.append(task)
        self.task_names.append(name)
        return task


class DeveloperAIRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        for target in (
            "socket.socket.connect", "socket.socket.connect_ex",
            "socket.create_connection", "urllib.request.urlopen",
            "httpx.AsyncClient.request", "httpx.Client.request",
        ):
            guard = patch(target, side_effect=AssertionError("AI routing must stay offline"))
            guarded_call = guard.start()
            self.addCleanup(guard.stop)
            self.addCleanup(guarded_call.assert_not_called)
        self.ctx, self.publisher, self.assistant = self.make_assistant()
        await self.assistant.load()

    def make_assistant(self, config=None, storage=None):
        context = AIContext(config, storage)
        publisher = NS(lock=asyncio.Lock(), next_message_id=10000, sent_ids=[])
        publisher._bot_id = AsyncMock(return_value=BOT)
        publisher._fetch_latest = AsyncMock(side_effect=AssertionError("not a release operation"))

        async def send(token, method, payload):
            self.assertEqual(token, TOKEN)
            self.assertEqual(method, "sendMessage")
            publisher.next_message_id += 1
            publisher.sent_ids.append(publisher.next_message_id)
            return {"message_id": publisher.next_message_id}

        publisher._bot = AsyncMock(side_effect=send)
        assistant = DeveloperAssistant(context, publisher)
        assistant.ai.answer = AsyncMock(return_value=ANSWER)
        self.addAsyncCleanup(assistant.close)
        return context, publisher, assistant

    @staticmethod
    def event(text=QUESTION, *, message_id=101, chat_id=CHAT, private=False, sender_id=SENDER):
        message = NS(
            out=False, post=False, action=None, edit_date=None, reply_to=None,
            date=datetime.now(timezone.utc),
        )
        return NS(
            message=message, raw_text=text, sender_id=sender_id, id=message_id,
            chat_id=chat_id, is_private=private, out=False,
            chat=NS(forum=False),
            client=NS(get_me=AsyncMock(return_value=NS(bot=True, id=BOT, username="DocsBot"))),
            get_sender=AsyncMock(return_value=NS(bot=False, is_self=False)),
            get_chat=AsyncMock(return_value=NS(username="allowed_docs", forum=False)),
        )

    async def drain(self, assistant=None):
        await asyncio.wait_for((assistant or self.assistant).ai_queue.join(), timeout=2)

    def assert_sent(self, publisher=None, *, text=ANSWER, event_id=101, chat_id=CHAT):
        publisher = publisher or self.publisher
        publisher._bot.assert_awaited_once()
        token, method, payload = publisher._bot.await_args.args
        self.assertEqual((token, method), (TOKEN, "sendMessage"))
        self.assertEqual(payload["text"], text)
        self.assertEqual(payload["parse_mode"], "HTML")
        self.assertEqual(payload["chat_id"], chat_id)
        self.assertEqual(payload["reply_parameters"]["message_id"], event_id)
        return payload

    async def test_ai_is_independent_of_wiki_and_runs_under_execute(self):
        self.assertTrue(self.assistant.enabled)
        with patch.object(self.assistant.wiki, "answer", AsyncMock()) as wiki_answer:
            await self.assistant.handle(self.event())
            await self.drain()
        self.assistant.ai.answer.assert_awaited_once_with(QUESTION)
        wiki_answer.assert_not_awaited()
        self.assert_sent()
        self.ctx.execute.assert_awaited_once()
        self.assertEqual(self.ctx.execute.await_args.args[0], "assistant:ai-reply")
        self.assertEqual(len(self.ctx.created_tasks), 1)
        self.ctx.ai.is_available.assert_any_call("text")

    async def test_disabled_ai_never_starts_a_worker_or_model(self):
        self.ctx.config["ai_enabled"] = False
        self.assertFalse(self.assistant.enabled)
        await self.assistant.handle(self.event())
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()
        self.assertFalse(self.ctx.created_tasks)
        self.publisher._bot.assert_not_awaited()

    async def test_custom_keyword_has_priority_over_wiki_and_ai(self):
        self.ctx.config.update(
            wiki_enabled=True, keyword_enabled=True,
            keyword_rules=[{"keywords": "开发文档", "match": "exact", "reply": "自定义入口"}],
        )
        await self.assistant.handle(self.event("开发文档"))
        await self.drain()
        self.assert_sent(text="自定义入口")
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()

    async def test_known_documentation_is_answered_locally(self):
        self.ctx.config["wiki_enabled"] = True
        await self.assistant.handle(self.event("开发文档"))
        await self.drain()
        self.publisher._bot.assert_awaited_once()
        self.assertIn("Plugin-Development", self.publisher._bot.await_args.args[2]["text"])
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()

    async def test_unknown_addressed_private_or_plain_questions_go_to_ai_with_wiki_enabled(self):
        self.ctx.config["wiki_enabled"] = True
        with patch.object(self.assistant.wiki, "should_answer", return_value=False), \
                patch.object(self.assistant.wiki, "answer", AsyncMock()) as wiki_answer:
            cases = (
                (QUESTION, CHAT, False),
                ("@DocsBot " + QUESTION, CHAT, False),
                (QUESTION, SENDER, True),
            )
            for index, (text, chat_id, private) in enumerate(cases):
                with self.subTest(text=text, private=private):
                    self.publisher._bot.reset_mock()
                    self.assistant.ai.answer.reset_mock()
                    await self.assistant.handle(self.event(
                        text, message_id=201 + index, chat_id=chat_id, private=private))
                    await self.drain()
                    self.assistant.ai.answer.assert_awaited_once_with(QUESTION)
                    self.assert_sent(event_id=201 + index, chat_id=chat_id)
            wiki_answer.assert_not_awaited()

    async def test_bug_feedback_prefix_is_never_sent_to_ai(self):
        self.ctx.config["bug_feedback_enabled"] = True
        with patch.object(self.assistant, "_feedback", AsyncMock()) as feedback:
            await self.assistant.handle(self.event("#bug反馈 版本更新后按钮不显示"))
        feedback.assert_awaited_once()
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()

    async def test_unknown_bug_question_goes_to_ai_without_forced_feedback_prompt(self):
        self.ctx.config["bug_feedback_enabled"] = True
        self.assistant.ai.answer.return_value = None
        await self.assistant.handle(self.event("大家的项目今天也失败了吗"))
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once()
        self.publisher._bot.assert_not_awaited()

    async def test_none_is_silent_and_does_not_claim_the_message(self):
        self.assistant.ai.answer.return_value = None
        event = self.event("大家晚上好")
        await self.assistant.handle(event)
        await self.drain()
        await self.assistant.handle(event)
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once_with("大家晚上好")
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])
        self.assertFalse(self.assistant.state["replies"])

    async def test_scope_rules_are_preserved_for_groups_and_private_events(self):
        cases = (
            ({"reply_chats": str(CHAT), "targets": ""}, CHAT, False, True),
            ({"reply_chats": "-1000000000999", "targets": str(CHAT)}, CHAT, False, False),
            ({"reply_chats": "", "targets": str(CHAT)}, CHAT, False, True),
            ({"reply_chats": "@allowed_docs", "targets": ""}, CHAT, False, True),
            ({"reply_chats": "@other_docs", "targets": ""}, CHAT, False, False),
            ({"reply_chats": "", "targets": ""}, CHAT, False, False),
            ({"reply_chats": "", "targets": ""}, SENDER, True, True),
            ({"reply_chats": "", "targets": ""}, SENDER, False, False),
        )
        for index, (config, chat_id, private, allowed) in enumerate(cases):
            with self.subTest(config=config, private=private):
                self.ctx.config.update(config)
                self.publisher._bot.reset_mock()
                self.assistant.ai.answer.reset_mock()
                await self.assistant.handle(self.event(
                    message_id=301 + index, chat_id=chat_id, private=private))
                await self.drain()
                if allowed:
                    self.assistant.ai.answer.assert_awaited_once()
                    self.assert_sent(event_id=301 + index, chat_id=chat_id)
                else:
                    self.assistant.ai.answer.assert_not_awaited()
                    self.publisher._bot.assert_not_awaited()

    async def test_bot_self_outgoing_edited_or_service_messages_never_reach_ai(self):
        cases = ("sender_bot", "sender_self", "event_out", "message_out", "edited", "post", "action", "our_sender")
        for index, case in enumerate(cases):
            event = self.event(message_id=401 + index)
            if case == "sender_bot":
                event.get_sender.return_value.bot = True
            elif case == "sender_self":
                event.get_sender.return_value.is_self = True
            elif case == "event_out":
                event.out = True
            elif case == "message_out":
                event.message.out = True
            elif case == "edited":
                event.message.edit_date = datetime.now(timezone.utc)
            elif case == "post":
                event.message.post = True
            elif case == "action":
                event.message.action = NS()
            else:
                event.sender_id = BOT
            await self.assistant.handle(event)
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()

    async def test_other_bot_mentions_and_unrelated_commands_are_not_claimed(self):
        for index, text in enumerate((
            "/help", "/start", "/command@OtherBot 参数", "/wiki@OtherBot 文档",
            "@OtherBot " + QUESTION, ".zf 3", ".ai 问题", ".生图 夕阳",
        )):
            await self.assistant.handle(self.event(text, message_id=501 + index))
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])

    async def test_selected_bot_identity_must_match_receiving_client(self):
        for index, identity in enumerate((NS(bot=True, id=BOT + 1), NS(bot=False, id=BOT))):
            event = self.event(message_id=601 + index)
            event.client.get_me.return_value = identity
            await self.assistant.handle(event)
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()

    async def test_question_is_redacted_before_model_and_no_conversation_history_is_sent(self):
        question = QUESTION + " api_key=sk-private-key password=private-password Cookie: session=private-cookie"
        await self.assistant.handle(self.event(question))
        await self.drain()
        call = self.assistant.ai.answer.await_args
        self.assertEqual(len(call.args), 1)
        self.assertFalse(call.kwargs)
        self.assertIn(QUESTION, call.args[0])
        for secret in ("sk-private-key", "private-password", "private-cookie"):
            self.assertNotIn(secret, call.args[0])
        self.assert_sent()

    async def test_duplicate_pending_message_runs_once_and_persisted_claim_survives_reload(self):
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return ANSWER

        self.assistant.ai.answer.side_effect = model
        event = self.event()
        await self.assistant.handle(event)
        await asyncio.wait_for(started.wait(), timeout=1)
        await self.assistant.handle(event)
        release.set()
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once()
        self.assert_sent()
        _, publisher, assistant = self.make_assistant(storage=self.ctx.storage)
        await assistant.handle(event)
        await self.drain(assistant)
        assistant.ai.answer.assert_not_awaited()
        publisher._bot.assert_not_awaited()

    async def test_existing_user_cooldown_suppresses_more_than_one_reply(self):
        self.ctx.config["reply_cooldown"] = 300
        await self.assistant.handle(self.event(message_id=701))
        await self.drain()
        await self.assistant.handle(self.event(message_id=702))
        await self.drain()
        self.assert_sent(event_id=701)

    async def test_cooldown_is_rechecked_after_slow_model(self):
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return ANSWER

        self.ctx.config["reply_cooldown"] = 300
        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event())
        await asyncio.wait_for(started.wait(), timeout=1)
        self.ctx.config.update(keyword_enabled=True, keyword_rules=[{
            "keywords": "快速自定义", "match": "exact", "reply": "先回复自定义"}])
        await self.assistant.handle(self.event("快速自定义", message_id=703))
        release.set()
        await self.drain()
        self.assert_sent(text="先回复自定义", event_id=703)

    async def test_per_minute_admission_budget_bounds_even_silent_model_calls(self):
        self.ctx.config["ai_requests_per_minute"] = 2
        self.assistant.ai.answer.return_value = None
        for index in range(5):
            await self.assistant.handle(self.event(message_id=801 + index, sender_id=SENDER + index))
            await self.drain()
        self.assertEqual(self.assistant.ai.answer.await_count, 2)
        self.publisher._bot.assert_not_awaited()

    async def test_actual_model_budget_is_not_reset_by_a_new_admission_window(self):
        self.ctx.config["ai_requests_per_minute"] = 2
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return None

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event(message_id=851))
        await asyncio.wait_for(started.wait(), timeout=1)
        await self.assistant.handle(self.event(message_id=852, sender_id=SENDER + 1))
        # Admission and actual execution occur at different times. Renew just
        # the admission window while actual model calls are still recent, as
        # happens when a queue drains after work was accepted in an older window.
        self.assistant.ai_budget.clear()
        await self.assistant.handle(self.event(message_id=853, sender_id=SENDER + 2))
        await self.assistant.handle(self.event(message_id=854, sender_id=SENDER + 3))
        self.assertEqual(self.assistant.ai_queue.qsize(), 3)
        release.set()
        await self.drain()
        self.assertEqual(self.assistant.ai.answer.await_count, 2)
        self.assertEqual(len(self.assistant.ai_calls), 2)
        self.publisher._bot.assert_not_awaited()

    async def test_slow_model_does_not_block_handler_and_queue_has_fixed_capacity(self):
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return None

        self.assistant.ai.answer.side_effect = model
        await asyncio.wait_for(self.assistant.handle(self.event()), timeout=0.5)
        await asyncio.wait_for(started.wait(), timeout=1)
        for index in range(25):
            await asyncio.wait_for(self.assistant.handle(
                self.event(message_id=901 + index, sender_id=SENDER + index + 1)), timeout=0.5)
        self.assertEqual(self.assistant.ai_queue.maxsize, 20)
        self.assertLessEqual(self.assistant.ai_queue.qsize(), 20)
        self.assertEqual(self.assistant.ai.answer.await_count, 1)
        self.assertEqual(len(self.ctx.created_tasks), 1)
        release.set()
        await self.drain()
        self.assertLessEqual(self.assistant.ai.answer.await_count, 21)

    async def test_slow_model_in_one_group_does_not_delay_local_reply_in_another(self):
        other_chat = CHAT - 1
        self.ctx.config.update(
            reply_chats=f"{CHAT},{other_chat}", keyword_enabled=True,
            keyword_rules=[{"keywords": "本地回答", "match": "exact", "reply": "不等模型"}],
        )
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return ANSWER

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event())
        await asyncio.wait_for(started.wait(), timeout=1)
        await asyncio.wait_for(self.assistant.handle(self.event(
            "本地回答", message_id=950, chat_id=other_chat)), timeout=0.5)
        self.assert_sent(text="不等模型", event_id=950, chat_id=other_chat)
        release.set()
        await self.drain()
        self.assertEqual(self.publisher._bot.await_count, 2)
        self.assertEqual(self.publisher._bot.await_args.args[2]["chat_id"], CHAT)

    async def test_execute_authorization_refusal_never_calls_model_or_sends(self):
        self.ctx.execute.side_effect = None
        self.ctx.execute.return_value = None
        await self.assistant.handle(self.event())
        await self.drain()
        self.ctx.execute.assert_awaited_once()
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()

    async def test_task_capacity_refusal_does_not_enqueue_or_leave_an_orphan(self):
        self.ctx.create_task = Mock(side_effect=RuntimeError("private-resource-error"))
        await self.assistant.handle(self.event())
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()
        self.assertTrue(self.assistant.ai_queue.empty())
        self.assertIsNone(self.assistant.ai_task)
        self.assertNotIn("private-resource-error", repr(self.ctx.log.mock_calls))

    async def test_unavailable_platform_ai_is_silent_and_does_not_start_worker(self):
        self.ctx.ai.is_available.return_value = False
        await self.assistant.handle(self.event())
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.ctx.created_tasks)
        self.ctx.ai.is_available.assert_any_call("text")

    async def test_platform_ai_capability_check_failure_is_fail_closed_and_does_not_leak(self):
        self.ctx.ai.is_available.side_effect = RuntimeError("private-platform-ai-error")
        await self.assistant.handle(self.event())
        await self.drain()
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.ctx.created_tasks)
        self.assertNotIn("private-platform-ai-error", repr(self.ctx.log.mock_calls))

    async def test_model_exception_does_not_leak_content_or_stop_worker(self):
        private = "private-token-and-chat-content"
        self.assistant.ai.answer.side_effect = [RuntimeError(private), ANSWER]
        await self.assistant.handle(self.event(QUESTION + private))
        await self.drain()
        self.publisher._bot.assert_not_awaited()
        self.assertNotIn(private, repr(self.ctx.log.mock_calls))
        # Transport failures intentionally back off rather than retrying/costing
        # each later group message. Simulate that backoff expiring, without sleep.
        await self.assistant.handle(self.event(message_id=1002))
        await self.drain()
        self.publisher._bot.assert_not_awaited()
        self.assertEqual(self.assistant.ai.answer.await_count, 1)
        self.assistant.ai_backoff_until = 0
        await self.assistant.handle(self.event(message_id=1003))
        await self.drain()
        self.assert_sent(event_id=1003)

    async def test_first_model_failure_discards_already_queued_work_during_backoff(self):
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            raise RuntimeError("private-provider-error")

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event(message_id=1051))
        await asyncio.wait_for(started.wait(), timeout=1)
        for index in range(3):
            await self.assistant.handle(self.event(
                message_id=1052 + index, sender_id=SENDER + index + 1))
        self.assertEqual(self.assistant.ai_queue.qsize(), 3)
        release.set()
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once()
        self.assertTrue(self.assistant.ai_queue.empty())
        self.assertFalse(self.assistant.ai_pending)
        self.publisher._bot.assert_not_awaited()
        self.assertNotIn("private-provider-error", repr(self.ctx.log.mock_calls))

    async def test_ai_only_empty_wiki_commands_or_own_mention_get_short_local_prompt(self):
        prompt = "请在后面写出问题，例如：<code>/wiki 企微回调怎么设置</code>。"
        for index, text in enumerate(("/wiki", "/问答", "/提问", "@DocsBot")):
            with self.subTest(text=text):
                self.publisher._bot.reset_mock()
                await self.assistant.handle(self.event(text, message_id=1081 + index))
                await self.drain()
                self.assert_sent(text=prompt, event_id=1081 + index)
        self.assistant.ai.answer.assert_not_awaited()
        self.ctx.execute.assert_not_awaited()

    async def test_ai_replies_never_schedule_deletion_of_original_user_question(self):
        event = self.event()
        await self.assistant.handle(event)
        await self.drain()
        records = self.ctx.storage.values[STATE_KEY]["replies"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["kind"], "temporary_reply")
        self.assertEqual(records[0]["message_id"], self.publisher.sent_ids[0])
        self.assertNotEqual(records[0]["message_id"], event.id)

    async def test_changed_ai_switch_or_group_scope_prevents_late_send(self):
        for update in ({"ai_enabled": False}, {"reply_chats": "-1000000000999"}):
            with self.subTest(update=update):
                context, publisher, assistant = self.make_assistant()
                started, release = asyncio.Event(), asyncio.Event()

                async def model(question):
                    started.set()
                    await release.wait()
                    return ANSWER

                assistant.ai.answer.side_effect = model
                await assistant.handle(self.event())
                await asyncio.wait_for(started.wait(), timeout=1)
                context.config.update(update)
                release.set()
                await self.drain(assistant)
                publisher._bot.assert_not_awaited()

    async def test_queued_questions_are_discarded_after_ai_permission_revocation(self):
        started, release = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            await release.wait()
            return ANSWER

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event(message_id=1121))
        await asyncio.wait_for(started.wait(), timeout=1)
        await self.assistant.handle(self.event(message_id=1122, sender_id=SENDER + 1))
        self.assertEqual(self.assistant.ai_queue.qsize(), 1)
        self.ctx.ai.is_available.return_value = False
        release.set()
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])

    async def test_queued_questions_are_discarded_after_scope_or_timeout_changes(self):
        for update in (
            {"ai_timeout_seconds": 45},
            {"reply_chats": f"{CHAT},{CHAT - 1}"},
        ):
            with self.subTest(config_field=next(iter(update))):
                context, publisher, assistant = self.make_assistant()
                started, release = asyncio.Event(), asyncio.Event()

                async def model(question):
                    started.set()
                    await release.wait()
                    return ANSWER

                assistant.ai.answer.side_effect = model
                await assistant.handle(self.event(message_id=1131))
                await asyncio.wait_for(started.wait(), timeout=1)
                await assistant.handle(self.event(message_id=1132, sender_id=SENDER + 1))
                self.assertEqual(assistant.ai_queue.qsize(), 1)
                context.config.update(update)
                release.set()
                await self.drain(assistant)
                assistant.ai.answer.assert_awaited_once()
                publisher._bot.assert_not_awaited()
                self.assertFalse(assistant.state["recent"])

    async def test_inflight_answer_is_dropped_if_scope_or_ai_limits_change(self):
        for update in (
            {"ai_timeout_seconds": 45},
            {"ai_max_tokens": 800},
            {"reply_chats": f"{CHAT},{CHAT - 1}"},
        ):
            with self.subTest(config_field=next(iter(update))):
                context, publisher, assistant = self.make_assistant()
                started, release = asyncio.Event(), asyncio.Event()

                async def model(question):
                    started.set()
                    await release.wait()
                    return ANSWER

                assistant.ai.answer.side_effect = model
                await assistant.handle(self.event())
                await asyncio.wait_for(started.wait(), timeout=1)
                context.config.update(update)
                release.set()
                await self.drain(assistant)
                assistant.ai.answer.assert_awaited_once()
                publisher._bot.assert_not_awaited()
                self.assertFalse(assistant.state["recent"])

    async def test_ai_permission_revocation_during_worker_identity_await_prevents_model_call(self):
        original_identity = self.assistant._identity
        calls = 0

        async def identity(event):
            nonlocal calls
            calls += 1
            result = await original_identity(event)
            if calls == 2:
                # Permission was valid at admission but can be revoked during
                # awaited identity checks, before the model call is reached.
                self.ctx.ai.is_available.return_value = False
            return result

        with patch.object(self.assistant, "_identity", side_effect=identity) as identity_call:
            await self.assistant.handle(self.event())
            await self.drain()
        self.assertEqual(identity_call.await_count, 2)
        self.assistant.ai.answer.assert_not_awaited()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])

    async def test_platform_ai_permission_revoked_after_model_return_prevents_send(self):
        async def model(question):
            self.ctx.ai.is_available.return_value = False
            return ANSWER

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event())
        await self.drain()
        self.assistant.ai.answer.assert_awaited_once()
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])

    async def test_disabled_ai_or_revoked_permission_waiting_for_reply_lock_does_not_send_prepared_answer(self):
        for revoke_permission in (False, True):
            with self.subTest(revoke_permission=revoke_permission):
                context, publisher, assistant = self.make_assistant()
                claimed = asyncio.Event()
                original_claim = assistant._claim

                async def claim(*args, **kwargs):
                    result = await original_claim(*args, **kwargs)
                    if result:
                        claimed.set()
                    return result

                await assistant.reply_lock.acquire()
                try:
                    with patch.object(assistant, "_claim", side_effect=claim):
                        await assistant.handle(self.event())
                        await asyncio.wait_for(claimed.wait(), timeout=1)
                        assistant.ai.answer.assert_awaited_once()
                        self.assertTrue(assistant.state["recent"])
                        publisher._bot.assert_not_awaited()
                        if revoke_permission:
                            context.ai.is_available.return_value = False
                        else:
                            context.config["ai_enabled"] = False
                finally:
                    assistant.reply_lock.release()
                await self.drain(assistant)
                publisher._bot.assert_not_awaited()

    async def test_close_cancels_active_model_and_drains_queue_without_orphan_sends(self):
        started, cancelled = asyncio.Event(), asyncio.Event()

        async def model(question):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.assistant.ai.answer.side_effect = model
        await self.assistant.handle(self.event())
        await asyncio.wait_for(started.wait(), timeout=1)
        await self.assistant.handle(self.event(message_id=1102, sender_id=SENDER + 1))
        await asyncio.wait_for(self.assistant.close(), timeout=1)
        self.assertTrue(cancelled.is_set())
        await self.drain()
        self.assertIsNone(self.assistant.ai_task)
        self.assertTrue(all(task.done() for task in self.ctx.created_tasks))
        await self.assistant.handle(self.event(message_id=1103))
        self.assistant.ai.answer.assert_awaited_once()
        self.publisher._bot.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

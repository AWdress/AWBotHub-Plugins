"""Documentation replies through the real event handler, with no network access."""
from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timezone
import html
import re
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.platform_release.interactions import DeveloperAssistant, STATE_KEY
from plugins_v2.platform_release.wiki import WIKI


CHAT = -1000000000123
BOT = 12345
SENDER = 67890
TOKEN = "offline-docs-test-token"


class Storage:
    def __init__(self):
        self.values = {}

    async def get(self, key, default=None):
        return copy.deepcopy(self.values.get(key, default))

    async def set(self, key, value):
        self.values[key] = copy.deepcopy(value)


class Context:
    def __init__(self, config=None, storage=None):
        self.config = {
            "wiki_enabled": True,
            "keyword_enabled": False,
            "bug_feedback_enabled": False,
            "reply_chats": str(CHAT),
            "targets": "",
            "reply_cooldown": 0,
            "reply_delete_seconds": 60,
        }
        self.config.update(config or {})
        self.storage = storage if storage is not None else Storage()
        self.settings = NS(
            bot_specs=lambda: [NS(id="default", token=TOKEN)],
            bot_routing={}, default_bot_id="default",
        )
        self.plugin_id = "platform_release"
        self.log = Mock()

    def update_config(self, values):
        self.config.update(values)


class DeveloperDocsRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        for target in (
            "socket.socket.connect", "socket.socket.connect_ex",
            "socket.create_connection", "urllib.request.urlopen",
            "httpx.AsyncClient.request", "httpx.Client.request",
        ):
            guard = patch(target, side_effect=AssertionError("documentation routing must stay offline"))
            guarded_call = guard.start()
            self.addCleanup(guard.stop)
            self.addCleanup(guarded_call.assert_not_called)
        self.ctx, self.publisher, self.assistant = self.make_assistant()
        await self.assistant.load()
        self.assertFalse(self.assistant.wiki.last_refresh_error, self.assistant.wiki.status_text)

    def make_assistant(self, config=None, storage=None):
        context = Context(config, storage)
        publisher = NS(lock=asyncio.Lock(), next_message_id=10000, sent_ids=[])
        publisher._bot_id = AsyncMock(return_value=BOT)
        publisher._fetch_latest = AsyncMock(side_effect=AssertionError("release lookup is unrelated"))

        async def send(token, method, payload):
            self.assertEqual(token, TOKEN)
            self.assertEqual(method, "sendMessage")
            publisher.next_message_id += 1
            publisher.sent_ids.append(publisher.next_message_id)
            return {"message_id": publisher.next_message_id}

        publisher._bot = AsyncMock(side_effect=send)
        assistant = DeveloperAssistant(context, publisher)
        self.addAsyncCleanup(assistant.close)
        return context, publisher, assistant

    @staticmethod
    def event(text, *, message_id=101, chat_id=CHAT, private=False):
        message = NS(
            out=False, post=False, action=None, edit_date=None, reply_to=None,
            date=datetime.now(timezone.utc),
        )
        return NS(
            message=message, raw_text=text, sender_id=SENDER, id=message_id,
            chat_id=chat_id, is_private=private, out=False,
            chat=NS(forum=False),
            client=NS(get_me=AsyncMock(return_value=NS(bot=True, id=BOT, username="DocsBot"))),
            get_sender=AsyncMock(return_value=NS(bot=False, is_self=False)),
            get_chat=AsyncMock(return_value=NS(username="allowed_docs", forum=False)),
        )

    def sent_payload(self, publisher=None):
        publisher = publisher or self.publisher
        publisher._bot.assert_awaited_once()
        self.assertEqual(publisher._bot.await_args.args[1], "sendMessage")
        return publisher._bot.await_args.args[2]

    def assert_document_link(self, payload, *, developer=False):
        text = payload["text"]
        links = [html.unescape(value) for value in re.findall(r'href="([^"]+)"', text)]
        if developer:
            guide = "https://github.com/AWdress/AWBotHub/blob/main/docs/PLUGIN_GUIDE.md"
            self.assertEqual(links, [
                WIKI + "/Plugin-Development", guide, guide + "#界面工具箱",
                guide + "#人形命令响应优化",
                "https://github.com/AWdress/AWBotHub/blob/main/docs/API.md",
            ], text)
            for old_file in ("SPEC.md", "PLUGIN_UI_SDK.md", "PLUGIN_COMMAND_LATENCY.md"):
                self.assertNotIn(old_file, text)
        else:
            self.assertEqual(links, [
                "https://www.awhub.cn/", "https://www.awhub.cn/#/wiki/start",
                "https://www.awhub.cn/#/wiki/installation",
            ], text)
        self.assertLessEqual(len(text.encode("utf-16-le")) // 2, 700)
        self.assertEqual(payload["parse_mode"], "HTML")
        self.assertTrue(payload["link_preview_options"]["is_disabled"])

    async def test_plain_and_spoken_document_requests_receive_short_official_entries(self):
        for number, (text, developer) in enumerate((
            ("文档", False), ("开发文档", True), ("求文档", False),
            ("发下开发文档", True), ("文档在哪", False),
        )):
            with self.subTest(text=text):
                self.publisher._bot.reset_mock()
                event = self.event(text, message_id=101 + number)
                await self.assistant.handle(event)
                payload = self.sent_payload()
                self.assert_document_link(payload, developer=developer)
                self.assertEqual(payload["chat_id"], CHAT)
                self.assertEqual(payload["reply_parameters"]["message_id"], event.id)
        self.publisher._fetch_latest.assert_not_awaited()

    async def test_disabled_wiki_does_not_reply_even_when_another_feature_is_enabled(self):
        self.ctx.config.update(wiki_enabled=False, keyword_enabled=True, keyword_rules=[])
        for number, text in enumerate(("文档", "开发文档", "/wiki 文档", "@DocsBot 开发文档")):
            await self.assistant.handle(self.event(text, message_id=201 + number))
        self.publisher._bot.assert_not_awaited()

    async def test_custom_keyword_reply_wins_with_wiki_enabled_or_disabled(self):
        for wiki_enabled in (True, False):
            with self.subTest(wiki_enabled=wiki_enabled):
                context, publisher, assistant = self.make_assistant({
                    "wiki_enabled": wiki_enabled, "keyword_enabled": True,
                    "keyword_rules": [{"keywords": "文档,开发文档", "match": "exact", "reply": "自定义 <文档>"}],
                })
                with patch.object(assistant.wiki, "answer", AsyncMock()) as wiki_answer:
                    await assistant.handle(self.event("开发文档"))
                payload = self.sent_payload(publisher)
                self.assertEqual(payload["text"], "自定义 &lt;文档&gt;")
                wiki_answer.assert_not_awaited()
                publisher._fetch_latest.assert_not_awaited()
                self.assertTrue(any(row["kind"] == "keyword_trigger"
                                    for row in context.storage.values[STATE_KEY]["replies"]))

    async def test_group_allowlist_and_target_fallback_are_respected(self):
        cases = (
            ({"reply_chats": str(CHAT), "targets": ""}, True),
            ({"reply_chats": "-1000000000999", "targets": str(CHAT)}, False),
            ({"reply_chats": "", "targets": str(CHAT)}, True),
            ({"reply_chats": "@allowed_docs", "targets": ""}, True),
            ({"reply_chats": "@other_docs", "targets": ""}, False),
            ({"reply_chats": "", "targets": ""}, False),
        )
        for number, (config, allowed) in enumerate(cases):
            with self.subTest(config=config):
                self.ctx.config.update(config)
                self.publisher._bot.reset_mock()
                await self.assistant.handle(self.event("文档", message_id=301 + number))
                if allowed:
                    self.assert_document_link(self.sent_payload())
                else:
                    self.publisher._bot.assert_not_awaited()

    async def test_private_chat_requires_a_real_private_event(self):
        await self.assistant.handle(self.event("文档", message_id=401, chat_id=SENDER, private=False))
        self.publisher._bot.assert_not_awaited()
        await self.assistant.handle(self.event("文档", message_id=402, chat_id=SENDER, private=True))
        self.assert_document_link(self.sent_payload())

    async def test_bot_self_outgoing_edited_and_service_messages_are_ignored(self):
        cases = ("sender_bot", "sender_self", "event_out", "message_out", "edited", "post", "action", "our_sender")
        for number, case in enumerate(cases):
            with self.subTest(case=case):
                event = self.event("文档", message_id=501 + number)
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
        self.publisher._bot.assert_not_awaited()

    async def test_receiving_client_must_match_the_selected_platform_bot(self):
        for number, identity in enumerate((NS(bot=True, id=BOT + 1), NS(bot=False, id=BOT))):
            with self.subTest(identity=identity):
                event = self.event("文档", message_id=601 + number)
                event.client.get_me.return_value = identity
                await self.assistant.handle(event)
        self.publisher._bot.assert_not_awaited()

    async def test_commands_for_other_bots_are_not_claimed(self):
        for number, text in enumerate((
            "/wiki@OtherBot 文档", "/问答@OtherBot 开发文档", "/提问@OtherBot 文档",
            "/文档@OtherBot", "@OtherBot 文档",
        )):
            with self.subTest(text=text):
                await self.assistant.handle(self.event(text, message_id=701 + number))
        self.publisher._bot.assert_not_awaited()
        self.assertFalse(self.assistant.state["recent"])

    async def test_current_bot_commands_and_mentions_can_request_documentation(self):
        for number, (text, developer) in enumerate((
            ("/wiki@DocsBot 文档", False), ("/问答@dOcSbOt 开发文档", True),
            ("@DocsBot 文档", False),
        )):
            with self.subTest(text=text):
                self.publisher._bot.reset_mock()
                await self.assistant.handle(self.event(text, message_id=801 + number))
                self.assert_document_link(self.sent_payload(), developer=developer)

    async def test_duplicate_message_is_blocked_in_memory_and_after_reload(self):
        event = self.event("文档")
        await self.assistant.handle(event)
        await self.assistant.handle(event)
        self.assert_document_link(self.sent_payload())
        _, publisher, assistant = self.make_assistant(storage=self.ctx.storage)
        await assistant.handle(event)
        publisher._bot.assert_not_awaited()

    async def test_document_requests_obey_the_reply_cooldown(self):
        self.ctx.config["reply_cooldown"] = 300
        await self.assistant.handle(self.event("文档", message_id=901))
        await self.assistant.handle(self.event("开发文档", message_id=902))
        self.assert_document_link(self.sent_payload())

    async def test_document_source_message_is_never_queued_for_deletion(self):
        event = self.event("开发文档")
        await self.assistant.handle(event)
        self.assert_document_link(self.sent_payload(), developer=True)
        replies = self.ctx.storage.values[STATE_KEY]["replies"]
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0]["kind"], "temporary_reply")
        self.assertNotEqual(replies[0]["message_id"], event.id)
        self.assertEqual(replies[0]["message_id"], self.publisher.sent_ids[0])

    async def test_casual_document_mentions_do_not_interrupt_the_group(self):
        for number, text in enumerate((
            "大家晚上好", "今天写完开发文档了", "这篇文档写得不错", "开发文档已经看过了",
        )):
            with self.subTest(text=text):
                await self.assistant.handle(self.event(text, message_id=1001 + number))
        self.publisher._bot.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

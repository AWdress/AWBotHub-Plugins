"""Explicit document entry keywords must work without network or AI."""
from __future__ import annotations

import html
import re
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from plugins_v2.platform_release import wiki


GUIDE = "https://github.com/AWdress/AWBotHub/blob/main/docs/PLUGIN_GUIDE.md"
DEVELOPMENT_LINKS = [
    wiki.PAGE_ROOT + "Plugin-Development",
    GUIDE,
    GUIDE + "#界面工具箱",
    GUIDE + "#人形命令响应优化",
    "https://github.com/AWdress/AWBotHub/blob/main/docs/API.md",
]


class DocumentationKeywordTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        for target in ("socket.socket.connect", "socket.socket.connect_ex",
                       "socket.create_connection", "socket.getaddrinfo",
                       "urllib.request.urlopen", "httpx.AsyncClient.request",
                       "httpx.Client.request"):
            guard = patch(target, side_effect=AssertionError("documents must stay offline"))
            guard.start()
            self.addCleanup(guard.stop)
        self.reader = AsyncMock(side_effect=AssertionError("remote reader forbidden"))
        self.library = wiki.WikiLibrary(SimpleNamespace(), reader=self.reader)
        await self.library.load()
        self.assertFalse(self.library.last_refresh_error, self.library.status_text)

    def links(self, answer):
        self.assertLessEqual(len(answer.encode("utf-16-le")) // 2, wiki.MAX_REPLY_UNITS)
        return [html.unescape(value) for value in re.findall(r'href="([^"]+)"', answer)]

    def assert_development_links(self, answer):
        self.assertEqual(self.links(answer), DEVELOPMENT_LINKS)
        for old_file in ("SPEC.md", "PLUGIN_UI_SDK.md", "PLUGIN_COMMAND_LATENCY.md"):
            self.assertNotIn(old_file, answer)
        self.assertIn("开发入门已内置", answer)
        self.assertIn("完整规范和接口请打开对应链接", answer)

    async def test_user_document_keywords_trigger_short_official_entry(self):
        for question in ("文档", "使用文档", "平台文档", "官方文档", "使用手册",
                         "手册", "wiki", "WIKI 文档", "AWBotHub 文档"):
            with self.subTest(question=question):
                self.assertTrue(self.library.should_answer(question))
                answer = await self.library.answer(question)
                links = self.links(answer)
                self.assertIn("AWBotHub 使用文档", answer)
                self.assertEqual(links, ["https://www.awhub.cn/",
                                        "https://www.awhub.cn/#/wiki/start",
                                        "https://www.awhub.cn/#/wiki/installation"])
                self.assertNotIn("PLUGIN_GUIDE", answer)
                self.assertIn(self.library.state["platform_version"], answer)
        self.reader.assert_not_called()

    async def test_development_keywords_link_full_specs_without_claiming_bundled(self):
        for question in ("开发文档", "开发者文档", "插件开发文档", "开发指南",
                         "插件开发指南", "开发规范", "插件开发规范", "AWBotHub 开发文档"):
            with self.subTest(question=question):
                self.assertTrue(self.library.should_answer(question))
                answer = await self.library.answer(question)
                self.assert_development_links(answer)
        self.reader.assert_not_called()

    async def test_explicit_natural_request_forms(self):
        for question, topic in (("求文档", "user"), ("求开发文档", "development"),
                                ("发下开发文档", "development"), ("请发一下文档", "user"),
                                ("麻烦给我个开发文档", "development"),
                                ("给个文档", "user"), ("有没有开发文档", "development"),
                                ("请给我发一下开发文档", "development"),
                                ("AWBotHub 的开发文档", "development"),
                                ("文档在哪", "user"), ("文档在哪里", "user"),
                                ("开发文档链接", "development"), ("开发文档发我看看", "development"),
                                ("  文 档？！  ", "user"), ("开发文档？", "development")):
            with self.subTest(question=question):
                self.assertEqual(wiki._documentation_topic(question), topic)
                self.assertTrue(self.library.should_answer(question))
                answer = await self.library.answer(question)
                if topic == "development":
                    self.assert_development_links(answer)
                else:
                    self.links(answer)

    async def test_document_mentions_in_casual_chat_are_not_entry_commands(self):
        for text in ("今天写完开发文档了", "这篇文档写得不错", "文档已更新，谢谢",
                     "我把文档发给你了", "明天一起写开发文档", "大家看看这份文档",
                     "今天吃什么呀", "开发文档太好看了"):
            with self.subTest(text=text):
                self.assertIsNone(wiki._documentation_topic(text))
                self.assertFalse(self.library.should_answer(text))

    async def test_specific_development_questions_keep_their_grounded_faq(self):
        for question, key in (("插件UI工具箱怎么接入", "dev-ui-toolbox"),
                              ("怎么开发一个 AWBotHub 插件？", "dev-start"),
                              ("开放 API 怎么启用和鉴权？", "api"),
                              ("ctx.storage 能执行 SQL 吗，插件数据库放哪里？", "dev-storage-sql")):
            with self.subTest(question=question):
                self.assertIsNone(wiki._documentation_topic(question))
                self.assertEqual(self.library._best_faq(question)["entry"]["id"], key)
                self.assertTrue(self.library.should_answer(question))
                self.links(await self.library.answer(question))

    async def test_commands_and_bot_addressing_remain_owned_by_event_router(self):
        for text in ("/wiki@OtherBot 文档", "@OtherBot 开发文档", "/docs", "/文档", "/wiki"):
            with self.subTest(text=text):
                self.assertIsNone(wiki._documentation_topic(text))

    async def test_untrusted_markup_cannot_become_an_official_entry(self):
        for text in ('文档 <a href="https://evil.invalid">入口</a>',
                     "https://evil.invalid/开发文档", "给@OtherBot发文档"):
            self.assertIsNone(wiki._documentation_topic(text))


if __name__ == "__main__":
    unittest.main()

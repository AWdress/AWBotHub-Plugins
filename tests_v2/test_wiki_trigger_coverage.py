"""Offline coverage for short help topics and ordinary group question forms."""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from plugins_v2.platform_release import wiki


class WikiTriggerCoverageTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        for target in ("socket.socket.connect", "socket.socket.connect_ex",
                       "socket.create_connection", "socket.getaddrinfo",
                       "urllib.request.urlopen", "httpx.AsyncClient.request",
                       "httpx.Client.request"):
            guard = patch(target, side_effect=AssertionError("keyword routing must stay offline"))
            guard.start()
            self.addCleanup(guard.stop)
        self.reader = AsyncMock(side_effect=AssertionError("remote reader forbidden"))
        self.library = wiki.WikiLibrary(SimpleNamespace(), reader=self.reader)
        await self.library.load()
        self.assertFalse(self.library.last_refresh_error, self.library.status_text)

    async def test_every_bundled_non_command_alias_can_trigger_with_polite_help_wrapper(self):
        for entry in self.library.faqs:
            for alias in entry["aliases"]:
                if alias.startswith(("/", "@", ".")):
                    continue  # The event router owns commands and Bot addressing.
                for question in (alias, "请问" + alias, "想了解" + alias):
                    with self.subTest(faq=entry["id"], question=question):
                        self.assertTrue(self.library.should_answer(question))
        self.reader.assert_not_called()

    async def test_short_synonyms_cover_supported_domains_and_request_forms(self):
        entry_ids = {entry["id"] for entry in self.library.faqs}
        self.assertTrue(set(wiki._SHORT_FAQ_ALIASES).issubset(entry_ids))
        self.assertGreaterEqual(len(wiki._SHORT_FAQ_ALIASES), 80)
        self.assertGreaterEqual(sum(map(len, wiki._SHORT_FAQ_ALIASES.values())), 250)
        for key, aliases in wiki._SHORT_FAQ_ALIASES.items():
            for alias in aliases:
                for question in (alias, "请问" + alias, alias + "怎么用", "想了解" + alias,
                                 "麻烦给我个" + alias + "教程"):
                    with self.subTest(faq=key, question=question):
                        self.assertTrue(self.library.should_answer(question))
                        result = self.library._best_faq(question)
                        self.assertIsNotNone(result)
                        self.assertEqual(result["entry"]["id"], key)
        self.reader.assert_not_called()

    async def test_new_natural_symptoms_choose_grounded_topic(self):
        for question, key in (
            ("Telegram可以扫码登陆吗", "tg-qr"),
            ("人形突然断线了，能自动重连吗", "tg-reconnect"),
            ("登录验证码一直没来", "otp"),
            ("二步验证的密码忘记了", "otp"),
            ("配置包恢复会包含全部数据吗", "config-backup"),
            ("pip安装依赖失败", "dependencies"),
            ("插件 FeatureNotFound tree builder lxml 报错", "dependencies"),
            ("插件无法调用AI，权限在哪里勾选", "ai-permission"),
            ("模型请求429限流报错", "ai-error"),
            ("AI调用一直等待卡住了", "ai-latency"),
            ("readyz返回503是什么意思", "service-health"),
            ("界面有更新，要更新容器吗", "ui-refresh"),
            ("插件数据库存放目录在哪里", "dev-storage-sql"),
            ("插件配置页开发怎么写Vue表单", "dev-config"),
            ("插件注册了定时任务怎么没有任务", "dev-schedule"),
        ):
            with self.subTest(question=question):
                self.assertTrue(self.library.should_answer(question))
                self.assertEqual(self.library._best_faq(question)["entry"]["id"], key)
                answer = await self.library.answer(question)
                self.assertIn("手册原文", answer)
                self.assertNotIn("暂未找到明确答案", answer)
                self.assertLessEqual(wiki._units(answer), wiki.MAX_REPLY_UNITS)

    async def test_help_website_manual_and_document_request_synonyms(self):
        for text in ("官网", "官方网站", "官网首页", "官网地址", "帮助", "帮助文档",
                     "使用指南", "入门指南", "用户手册", "操作手册", "说明书",
                     "请问文档", "问下文档", "求一下文档", "有文档吗", "文档发一下"):
            with self.subTest(text=text):
                self.assertTrue(self.library.should_answer(text))
                self.assertEqual(wiki._documentation_topic(text), "user")
                self.assertIn("https://www.awhub.cn/#/wiki/start", await self.library.answer(text))
        for text in ("开发手册", "插件开发手册", "有开发文档吗", "请问开发文档"):
            with self.subTest(text=text):
                self.assertTrue(self.library.should_answer(text))
                self.assertEqual(wiki._documentation_topic(text), "development")
                self.assertIn("PLUGIN_GUIDE.md", await self.library.answer(text))

    async def test_new_short_aliases_never_turn_mentions_into_commands(self):
        for text in (
            "我今天研究了一下代理", "模型太贵了", "这个背景很好看", "今天部署成功了",
            "明天再更新吧", "感谢，授权已收到", "我把插件发给你了", "刚刚换了新主题",
            "大家一起聊聊模型吧", "我也有一个nas", "昨晚重启了一下容器", "这份代码有很多接口",
            "以后再研究ui工具箱", "新手教程看完了，谢谢", "今天在群里讨论定时任务",
            "无关的银河轨道量子推进器怎么调", "大家晚上好", ".ai", ".生图", ".zf",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.library.should_answer(text))

    async def test_untrusted_wrappers_and_message_bounds_are_not_short_topics(self):
        for text in ("@OtherBot 代理", "/docs", "/代理", ".代理", "https://evil.invalid/代理",
                     '代理<a href="https://evil.invalid">教程</a>', "大家\n代理",
                     "请问" + "代理" * 100, "", None):
            with self.subTest(text=text):
                self.assertIsNone(wiki._short_request_core(text))


if __name__ == "__main__":
    unittest.main()

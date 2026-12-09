"""Bundled December Wiki provenance, grounded answers and offline-only safety."""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch
from urllib.parse import quote, unquote, urlsplit

from plugins_v2.platform_release import wiki


SOURCE = "https://github.com/AWdress/AWBotHub/wiki"
COMMIT = "69b834315bcf1b8551c982223c93f9b3d9bbb777"
VERSION = "v2.0.4.5"
DATE = "2026-12-09"
PAGE_FILES = {"系统授权": "System-License.md"}
# Independent pins from the upstream Wiki commit, normalized exactly as shipped.
HASHES = {
    "Accounts-and-Notifications": "2d44317e0c9f5856e8428129267ea1af2c39ea47105fe44cb49001ece685b8d9",
    "AI-Service": "0f123e8e56def78b1e9947ab2acad64a6fbd9aa679977f8e8ec0bd5964624a76",
    "Cookies-and-Browser": "9f2068f727116dd2f3ae7462e5717e9acccbfb459e2f4613e45a3b94faf9b618",
    "First-Run": "3d167a574a19ec25f7369c7cd10a36aba390c877b052cdd822c079b893ee9726",
    "Home": "3ea1a451e526e7f57c6dc91d0943594780af670c0287927dc454d052b64c073e",
    "Installation": "94efa1bd6205f4592c4dc20825f8bbac094b1a66bd1cb7dd1f8d73bc4f3a2cfc",
    "Maintenance": "51ef1214ff9184355d8adf0b09f093f175b2c916fb63f7ead2636d1e393768fc",
    "Open-API": "1207d9e21e41b5f403bf9de8d1751d09757cd146dfb79f49c3f4cdbbcfd074d9",
    "Plugin-Development": "36db27919fd1431930dd03a7c36a02b3fd6a70467e30db9064d955a1535152b2",
    "Plugins": "33e1527e763d8c508d923cdbf899ea072c4919f30913adba4223e1e1072ba749",
    "System-Assistant": "62aec79afa04c35938306dd16cc3fac87dad4a8a646b53d969b3926b28b2907d",
    "Troubleshooting": "196d602bac0eb10349bc7ad83763697e97821160e3401511268b4b696b32c0e7",
    "系统授权": "dfaab1c6447d0763d359ce08ef44d17d6beca3fc8a69c4763b4383e7f54c3d7c",
}
OLD_IDS = set("""
overview concepts install arm network-mode page-down admin save password tg-creds
tg-login otp proxy bot routes wecom wecom-callback bark webhook plugin-install
plugin-update plugin-upload cron dependencies v1-v2 cookie-sync remote-cookie
cookie-missing browser cloak-key ai-setup ai-model ai-permission ai-error ai-latency
config-backup full-backup update log-cleanup schedule browser-queue geoip memory
api api-switch api-logs dev-start dev-config dev-schedule assistant-start
assistant-confirm assistant-attachments assistant-images assistant-voice
assistant-tg-pair assistant-tg-mode assistant-wecom-pair assistant-wecom-confirm
assistant-memory assistant-skills assistant-reservations assistant-notifications
assistant-source assistant-docker-source assistant-issue assistant-web assistant-mcp
assistant-sandbox assistant-queue quick-open dashboard-layout appearance-local
memory-reclaim installation-stats api-boundaries dev-wecom-files dev-storage-sql
service-health plugin-organization dev-actions
""".split())


def plain(value):
    return html.unescape(re.sub(r"<[^>]+>", "", value))


class WikiSnapshotTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Block both direct sockets and the common HTTP entry points. A reader
        # is supplied to prove it remains a compatibility parameter only.
        for target in ("socket.socket.connect", "socket.socket.connect_ex",
                       "socket.create_connection", "urllib.request.urlopen",
                       "httpx.AsyncClient.request", "httpx.Client.request"):
            guard = patch(target, side_effect=AssertionError("Wiki must stay offline"))
            guard.start()
            self.addCleanup(guard.stop)
        self.reader = AsyncMock(side_effect=AssertionError("remote reader forbidden"))
        self.library = wiki.WikiLibrary(SimpleNamespace(), reader=self.reader)
        await self.library.load()
        self.assertFalse(self.library.last_refresh_error, self.library.status_text)

    def entry(self, key):
        return next(entry for entry in self.library.faqs if entry["id"] == key)

    def assert_source(self, answer, page=None):
        self.assertLessEqual(len(answer.encode("utf-16-le")) // 2, 700)
        links = re.findall(r'href="([^"]+)"', answer)
        self.assertTrue(links, answer)
        for link in links:
            parsed = urlsplit(html.unescape(link))
            self.assertEqual(parsed.scheme, "https")
            self.assertEqual(parsed.netloc, "github.com")
            self.assertTrue(parsed.path.startswith("/AWdress/AWBotHub/wiki/"), link)
            slug = unquote(parsed.path.rsplit("/", 1)[1])
            self.assertNotIn(".md", slug)
            self.assertIn(slug, HASHES)
            if page is not None:
                self.assertEqual(slug, page)
        self.assertIn(VERSION, answer)

    async def test_snapshot_has_current_official_provenance_and_exact_13_pages(self):
        manifest = json.loads((wiki.DOCS_DIR / "source.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(wiki.WIKI, SOURCE)
        self.assertEqual(wiki.PAGE_ROOT, SOURCE + "/")
        self.assertEqual(manifest["source"], SOURCE)
        self.assertEqual(manifest["source_commit"], COMMIT)
        self.assertEqual(manifest["snapshot_date"], DATE)
        self.assertEqual(manifest["platform_version"], VERSION)
        self.assertEqual(manifest["hash_normalization"], "utf8-lf-no-bom")
        self.assertEqual({row["slug"] for row in manifest["pages"]}, set(HASHES))
        self.assertEqual(len(manifest["pages"]), 13)
        self.assertEqual(set(self.library.state["pages"]), set(HASHES))
        self.assertIn(VERSION, self.library.status_text)
        self.assertIn(DATE, self.library.status_text)
        for row in manifest["pages"]:
            with self.subTest(page=row["slug"]):
                text = self.library.state["documents"][row["slug"]]["text"]
                self.assertEqual(row["file"], PAGE_FILES.get(row["slug"], row["slug"] + ".md"))
                self.assertEqual(row["sha256"], HASHES[row["slug"]])
                self.assertEqual(hashlib.sha256(text.encode("utf-8")).hexdigest(), HASHES[row["slug"]])

    async def test_package_paths_follow_market_ascii_policy(self):
        package = Path(wiki.__file__).parent
        for path in package.rglob("*"):
            with self.subTest(path=path.relative_to(package).as_posix()):
                self.assertFalse(path.is_symlink())
                for part in path.relative_to(package).parts:
                    self.assertFalse(part.startswith("."))
                    self.assertRegex(part, r"^[A-Za-z0-9_.-]+$")
        self.assertTrue((wiki.DOCS_DIR / "System-License.md").is_file())
        self.assertFalse((wiki.DOCS_DIR / "系统授权.md").exists())

    async def test_development_sources_use_the_unified_specification(self):
        development = self.library.state["documents"]["Plugin-Development"]["text"]
        troubleshooting = self.library.state["documents"]["Troubleshooting"]["text"]
        guide = "https://github.com/AWdress/AWBotHub/blob/main/docs/PLUGIN_GUIDE.md"
        self.assertIn("[插件开发规范（完整入口）](" + guide + ")", development)
        self.assertIn(guide + "#界面工具箱", development)
        self.assertIn(guide + "#vue--模块联邦配置界面可选", development)
        self.assertIn(guide + "#人形命令响应优化", troubleshooting)
        for old_file in ("SPEC.md", "PLUGIN_UI_SDK.md", "PLUGIN_COMMAND_LATENCY.md"):
            with self.subTest(old_file=old_file):
                self.assertNotIn(old_file, development + troubleshooting)

    async def test_local_filename_alias_cannot_be_changed_by_source_manifest(self):
        root = self.fixture()
        path = root / "wiki_docs" / "source.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        license_page = next(row for row in data["pages"] if row["slug"] == "系统授权")
        for filename in ("系统授权.md", "../System-License.md", "/System-License.md",
                         "nested/System-License.md", "Other.md", "System-License.md:stream"):
            with self.subTest(filename=filename):
                license_page["file"] = filename
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "文件名无效"):
                    wiki.WikiLibrary._read_builtin()

    async def test_every_faq_has_real_section_evidence_and_a_short_current_source(self):
        ids = {entry["id"] for entry in self.library.faqs}
        self.assertTrue(OLD_IDS.issubset(ids), OLD_IDS - ids)
        self.assertEqual(len(ids), len(self.library.faqs))
        self.assertGreater(len(ids), 80)
        for entry in self.library.faqs:
            with self.subTest(faq=entry["id"]):
                page = self.library.state["documents"][entry["page"]]["text"]
                heading = re.search(r"^(#{1,6})\s+" + re.escape(entry["section"]) + r"\s*$", page, re.M)
                self.assertIsNotNone(heading)
                rest = page[heading.end():]
                boundary = next((match.start() for match in re.finditer(r"^(#{1,6})\s+", rest, re.M)
                                 if len(match[1]) <= len(heading[1])), len(rest))
                evidence_text = wiki._normal(wiki._plain(rest[:boundary]))
                for evidence in entry["evidence"]:
                    self.assertIn(wiki._normal(evidence), evidence_text)
                answer = await self.library.answer(entry["question"])
                self.assert_source(answer, entry["page"])

    async def test_load_reread_search_and_answers_never_call_http_or_reader(self):
        self.assertTrue((await self.library.refresh(force=True))["ok"])
        await self.library.load()
        self.assertTrue(self.library.search("插件怎么配置"))
        for question in ("系统授权怎么填写", "透明主题怎么设置", "这个不存在的银河传送器怎么修复"):
            await self.library.answer(question)
        self.reader.assert_not_called()

    async def test_legacy_input_links_resolve_but_output_only_uses_current_wiki(self):
        for link in (SOURCE + "/系统授权", SOURCE + "/" + quote("系统授权"),
                     "https://github.com/AWdress/AWBotHub/blob/main/docs/guide/系统授权.md",
                     "https://github.com/AWdress/AWBotHub/tree/main/docs/guide/系统授权.md",
                     "https://github.com/AWdress/AWBotNest/wiki/系统授权", "系统授权.md"):
            with self.subTest(link=link):
                self.assertEqual(wiki._slug(link), "系统授权")
        for link in ("https://evil.example/Home", "https://github.com/evil/AWBotHub/wiki/Home",
                     "https://github.com/AWdress/AWBotHub/wiki/../Home", "../Home.md",
                     "//evil.example/Home", "https://github.com/AWdress/AWBotHub/wiki/_Sidebar.md"):
            with self.subTest(untrusted=link):
                self.assertNotIn(wiki._slug(link), HASHES)

    async def test_updated_natural_questions_select_the_correct_grounded_topic(self):
        cases = (
            ("界面偏好换浏览器会丢吗", "appearance-local"),
            ("手机和电脑首页布局是独立保存的吗", "dashboard-layout"),
            ("同一个插件怎么创建分身", "plugin-clones"),
            ("插件功能页侧栏入口怎么没显示", "plugin-pages"),
            ("插件仪表盘卡片怎么没出来", "plugin-dashboard"),
            ("透明主题怎么设置", "theme-glass"),
            ("系统授权长期有效还需要联网吗", "license-network"),
            ("换服务器怎么保留系统授权", "license-transfer"),
            ("插件UI工具箱怎么接入", "dev-ui-toolbox"),
            ("人形命令响应很慢怎么排查", "command-latency"),
            ("系统助手怎么发图片和文本附件", "assistant-images"),
            ("CloakBrowser通知渠道怎么绑定？", "routes"),
            ("CloakBrowser Preview内核支持ARM吗？", "browser-channels"),
            ("透明主题换浏览器后怎么丢了？", "appearance-local"),
            ("系统助手子助手怎么用？", "assistant-subagents"),
            ("激活码怎么绑定？", "license-setup"),
            ("系统授权怎么绑定？", "license-setup"),
            ("人形命令响应慢", "command-latency"),
            ("系统授权怎么解绑？", "license-transfer"),
        )
        for question, key in cases:
            with self.subTest(question=question):
                self.assertTrue(self.library.should_answer(question))
                matched = self.library._best_faq(question)
                self.assertIsNotNone(matched)
                self.assertEqual(matched["entry"]["id"], key)
                self.assert_source(await self.library.answer(question), self.entry(key)["page"])

    async def test_current_semantics_do_not_repeat_stale_snapshot_advice(self):
        cases = (
            ("appearance-local", ("系统", "浏览器"), ("仅保存在当前浏览器", "只保存在浏览器")),
            ("dashboard-layout", ("共用", "保存"), ("手机和电脑布局分别保存",)),
            ("plugin-clones", ("配置", "数据", "版本"), ("完全独立安装",)),
            ("plugin-pages", ("默认隐藏", "侧栏显示"), ("自动显示所有入口",)),
            ("plugin-dashboard", ("默认", "勾选", "保存"), ("新插件自动显示",)),
            ("theme-glass", ("透明", "保存"), ()),
            ("license-network", ("长期", "联网", "凭证"), ("可永久离线",)),
            ("license-transfer", ("备份", "旧实例", "解除"), ()),
            ("dev-ui-toolbox", ("host.ui", "host.confirm"), ()),
            ("command-latency", ("没有任何反馈", "处理中", "AI", "Telegram", "各阶段", "不能保证秒回"), ("一定秒回", "绝对瞬发")),
            ("assistant-images", ("3", "5 MiB", "8 MiB", "10000", "12 MiB"), ()),
            ("browser", ("内置",), ("必须填写 Key", "先安装内核")),
            ("cloak-key", ("不需要", "Key"), ("申请免费 Key",)),
        )
        for key, required, forbidden in cases:
            with self.subTest(faq=key):
                answer = plain(await self.library.answer(self.entry(key)["question"]))
                for value in required:
                    self.assertIn(value, answer)
                for value in forbidden:
                    self.assertNotIn(value, answer)

    async def test_casual_chat_resolution_and_other_assistants_are_not_hijacked(self):
        for text in ("大家晚上好", "今天吃什么呀", "这个模型便宜吗", "有人用过这个模型吗",
                     "这个主题哪个好看吗", "插件卡片漂亮吗",
                     "CookieCloud同步好了，谢谢", "代理配置好了", "插件更新好了，感谢"):
            with self.subTest(chat=text):
                self.assertFalse(self.library.should_answer(text))
        for text in ("AI助手怎么生图", "Telegram助手怎么自动转发", "开发者助手怎么更新wiki",
                     "NF助手的榜单怎么配置", "憨憨助手的赠豆怎么设置"):
            with self.subTest(other=text):
                match = self.library._best_faq(text)
                self.assertTrue(match is None or match["entry"]["page"] != "System-Assistant")
                self.assertFalse(any(row["slug"] == "System-Assistant" for row in self.library._answer_sections(text)))

    async def test_unknown_topic_has_no_invented_answer(self):
        question = "awbothub能自动校准火星轨道量子推进器吗"
        self.assertFalse(self.library.should_answer(question))
        answer = await self.library.answer(question)
        self.assertIn("暂未找到明确答案", answer)
        self.assertIn("不会猜测", answer)
        self.assertNotIn("•", answer)
        self.reader.assert_not_called()

    def fixture(self):
        directory = tempfile.TemporaryDirectory(prefix="awbothub-wiki-test-")
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        shutil.copytree(wiki.DOCS_DIR, root / "wiki_docs")
        shutil.copy2(Path(wiki.__file__).with_name("wiki_faq.json"), root / "wiki_faq.json")
        for name, value in (("DOCS_DIR", root / "wiki_docs"), ("__file__", str(root / "wiki.py"))):
            guard = patch.object(wiki, name, value)
            guard.start()
            self.addCleanup(guard.stop)
        return root

    async def test_bad_hash_is_explicitly_rejected_without_network_fallback(self):
        root = self.fixture()
        path = root / "wiki_docs" / "Home.md"
        path.write_text(path.read_text(encoding="utf-8-sig") + "\nUnauthorized addition\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "完整性校验"):
            wiki.WikiLibrary._read_builtin()
        result = await self.library.refresh(force=True)
        self.assertFalse(result["ok"])
        self.assertTrue(self.library.last_refresh_error)
        self.assertIn("继续使用已加载", result["message"])
        self.assert_source(await self.library.answer(self.entry("overview")["question"]), "Home")
        self.reader.assert_not_called()

    async def test_missing_page_fails_closed_and_never_reads_remote_docs(self):
        root = self.fixture()
        (root / "wiki_docs" / "System-License.md").unlink()
        fresh = wiki.WikiLibrary(SimpleNamespace(), reader=self.reader)
        result = await fresh.refresh(force=True)
        self.assertFalse(result["ok"])
        self.assertIsNone(fresh.state)
        self.assertIn("未请求网络文档", result["message"])
        self.assertIn("内置手册暂不可用", await fresh.answer("系统授权怎么填"))
        self.reader.assert_not_called()

    async def test_invalid_faq_evidence_is_explicitly_rejected(self):
        root = self.fixture()
        path = root / "wiki_faq.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data["entries"][0]["evidence"] = ["This sentence does not occur in the upstream Wiki."]
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "原文依据未匹配"):
            wiki.WikiLibrary._read_builtin()
        self.reader.assert_not_called()

    async def test_invalid_faq_section_is_explicitly_rejected(self):
        root = self.fixture()
        path = root / "wiki_faq.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data["entries"][0]["section"] = "A fabricated section"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "章节不存在"):
            wiki.WikiLibrary._read_builtin()

    async def test_source_manifest_cannot_load_a_different_repo_or_escape_docs_directory(self):
        root = self.fixture()
        path = root / "wiki_docs" / "source.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data["source"] = "https://github.com/evil/AWBotHub/wiki"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "来源清单无效"):
            wiki.WikiLibrary._read_builtin()
        data["source"] = SOURCE
        data["pages"][0]["slug"] = "../Home"
        data["pages"][0]["file"] = "../Home.md"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "文件名无效"):
            wiki.WikiLibrary._read_builtin()


if __name__ == "__main__":
    unittest.main()

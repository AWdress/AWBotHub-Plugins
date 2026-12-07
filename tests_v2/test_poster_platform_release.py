"""Release poster delivery with durable state and fake Bot API only."""
from __future__ import annotations

import asyncio
import copy
import html
from html.parser import HTMLParser
from io import BytesIO
import json
import re
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.platform_release import core


CHAT = -1000000000987
BOT = 123
KEY = f"{BOT}:{CHAT}"
TOKEN = "offline-test-token"


def release(body="修复已知问题。", *, rid=10, tag="v2.0.9", name="最新版本"):
    return core.normalize_release({
        "id": rid, "tag_name": tag, "name": name, "body": body,
        "published_at": "2026-12-06T01:00:00Z", "prerelease": False, "draft": False,
    })


class Storage:
    def __init__(self, value=None):
        self.value = copy.deepcopy(value)
        self.snapshots = []

    async def get(self, key, default=None):
        return copy.deepcopy(self.value if self.value is not None else default)

    async def set(self, key, value):
        self.value = copy.deepcopy(value)
        self.snapshots.append(copy.deepcopy(value))


class Context:
    def __init__(self, value=None):
        self.config = {"targets": str(CHAT)}
        self.settings = NS(bot_specs=lambda: [NS(id="default", token=TOKEN)], bot_routing={}, default_bot_id="default")
        self.plugin_id = "platform_release"
        self.storage = Storage(value)
        self.log = Mock()

    def update_config(self, values):
        self.config.update(values)


class ReleasePosterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        pause = patch.object(core.asyncio, "sleep", AsyncMock())
        pause.start()
        self.addCleanup(pause.stop)
        self.ctx = Context()
        self.release = release()
        self.pub = await self.publisher(self.ctx)

    async def publisher(self, context):
        publisher = core.ReleasePublisher(context)
        await publisher.load()

        async def latest():
            publisher.state["latest"] = copy.deepcopy(self.release)
            return self.release

        async def bot(token, method, payload, **kwargs):
            self.assertEqual(token, TOKEN)
            if method == "getMe":
                return {"id": BOT, "is_bot": True}
            if method == "getChat":
                return {"id": CHAT, "type": "supergroup", "title": "Offline group"}
            if method == "getChatMember":
                return {"status": "administrator", "can_pin_messages": True}
            if method == "sendPhoto":
                return {"message_id": 101, "chat": {"id": CHAT}}
            if method == "sendMessage":
                return {"message_id": 202, "chat": {"id": CHAT}}
            if method in {"editMessageMedia", "editMessageText"}:
                return {"message_id": payload["message_id"]}
            if method == "pinChatMessage":
                return True
            raise AssertionError(method)

        publisher._fetch_latest = AsyncMock(side_effect=latest)
        publisher._bot = AsyncMock(side_effect=bot)
        publisher._photo_bytes = AsyncMock(return_value=(b"offline png", core.render_photo_content(self.release)[0]))
        return publisher

    @staticmethod
    def calls(publisher, method):
        return [call for call in publisher._bot.await_args_list if call.args[1] == method]

    def legacy(self, *, inflight=None, parts=None, ids=None):
        parts = core.render_messages(self.release) if parts is None else parts
        ids = list(range(101, 101 + len(parts))) if ids is None else ids
        record = {"release_id": self.release["id"], "tag": self.release["tag"], "title": "Offline group",
                  "parts": list(parts), "message_ids": ids, "sent_parts": parts[:len(ids)],
                  "inflight": inflight, "pinned": True, "error": ""}
        self.pub.state["targets"][KEY] = record
        self.pub.state["aliases"][KEY] = KEY
        return record

    async def test_new_release_is_one_photo_then_pin_with_durable_media(self):
        result = await self.pub.check()
        self.assertTrue(result["ok"])
        self.assertEqual(len(self.calls(self.pub, "sendPhoto")), 1)
        self.assertFalse(self.calls(self.pub, "sendMessage"))
        photo = self.calls(self.pub, "sendPhoto")[0]
        self.assertIn("files", photo.kwargs)
        self.assertIn(self.release["url"], photo.args[2]["caption"])
        self.assertEqual(self.calls(self.pub, "pinChatMessage")[0].args[2]["message_id"], 101)
        record = self.pub.state["targets"][KEY]
        self.assertEqual(record["message_ids"], [101])
        self.assertEqual(record["sent_parts"], record["parts"])
        self.assertEqual(record["media"]["sent_digest"], core._photo_digest(self.release))
        self.assertEqual(record["media"]["style"], "poster")
        self.assertIsNone(record["inflight"])
        self.assertTrue(any(state["targets"].get(KEY, {}).get("inflight") == 0 for state in self.ctx.storage.snapshots))

    async def test_reload_does_not_render_or_send_completed_photo(self):
        await self.pub.check()
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.check())["ok"])
        self.assertFalse(self.calls(restored, "sendPhoto"))
        self.assertFalse(self.calls(restored, "editMessageMedia"))
        self.assertFalse(self.calls(restored, "pinChatMessage"))
        restored._photo_bytes.assert_not_awaited()

    async def test_old_flattened_caption_edits_pinned_original_once_and_survives_reload(self):
        self.release = release("改进 Telegram 插件命令调度。\n\n- 新增可选事件优先级。\n- 保留原有资源限制。")
        await self.pub.check()
        original = self.pub.state["targets"][KEY]
        old_caption = (
            "<b>AWBotHub v2.0.9 · 正式发布</b>\n2026-12-06 09:00（北京时间）\n\n"
            "更新内容：\n" + html.escape(re.sub(r"\s+", " ", self.release["body"]).strip())
            + '\n\n<a href="' + self.release["url"] + '">GitHub 完整发布说明</a>'
        )
        original["parts"] = [old_caption]
        original["sent_parts"] = [old_caption]
        self.assertTrue(original["pinned"])
        original_digest = original["media"]["sent_digest"]
        await self.pub._save()

        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.check())["ok"])
        edits = self.calls(restored, "editMessageMedia")
        self.assertEqual(len(edits), 1)
        self.assertEqual(edits[0].args[2]["message_id"], 101)
        updated = restored.state["targets"][KEY]
        self.assertEqual(updated["message_ids"], [101])
        self.assertEqual(updated["parts"], updated["sent_parts"])
        self.assertNotEqual(updated["parts"], [old_caption])
        self.assertEqual(updated["media"]["sent_digest"], original_digest)
        self.assertTrue(updated["pinned"])
        for method in ("sendPhoto", "sendMessage", "editMessageText", "pinChatMessage"):
            self.assertFalse(self.calls(restored, method), method)

        again = await self.publisher(self.ctx)
        self.assertTrue((await again.check())["ok"])
        for method in ("sendPhoto", "sendMessage", "editMessageMedia", "editMessageText", "pinChatMessage"):
            self.assertFalse(self.calls(again, method), method)
        again._photo_bytes.assert_not_awaited()

    async def test_style_switch_edits_original_media_once_and_survives_reload(self):
        await self.pub.check()
        digest = self.pub.state['targets'][KEY]['media']['digest']
        for style in ('receipt', 'poster'):
            with self.subTest(style=style):
                self.ctx.config['message_style'] = style
                self.pub._bot.reset_mock()
                self.pub._photo_bytes.reset_mock()
                self.assertTrue((await self.pub.check())['ok'])
                edits = self.calls(self.pub, 'editMessageMedia')
                self.assertEqual(len(edits), 1)
                self.assertEqual(edits[0].args[2]['message_id'], 101)
                self.assertFalse(self.calls(self.pub, 'sendPhoto'))
                self.assertFalse(self.calls(self.pub, 'sendMessage'))
                self.assertFalse(self.calls(self.pub, 'pinChatMessage'))
                self.pub._photo_bytes.assert_awaited_once_with(self.release, style=style)
                media = self.pub.state['targets'][KEY]['media']
                self.assertEqual(media['style'], style)
                self.assertEqual(media['digest'], digest)
                self.assertEqual(media['sent_digest'], digest)
                self.pub = await self.publisher(self.ctx)
                self.assertTrue((await self.pub.check())['ok'])
                self.assertFalse(self.calls(self.pub, 'editMessageMedia'))
                self.assertFalse(self.calls(self.pub, 'sendPhoto'))

    async def test_old_media_missing_style_defaults_to_poster_without_replay(self):
        await self.pub.check()
        self.ctx.storage.value['targets'][KEY]['media'].pop('style')
        self.pub = await self.publisher(self.ctx)
        self.assertTrue((await self.pub.check())['ok'])
        self.assertFalse(self.calls(self.pub, 'editMessageMedia'))
        self.assertFalse(self.calls(self.pub, 'sendPhoto'))
        self.ctx.config['message_style'] = 'receipt'
        self.assertTrue((await self.pub.check())['ok'])
        self.assertEqual(self.calls(self.pub, 'editMessageMedia')[0].args[2]['message_id'], 101)
        self.assertEqual(self.pub.state['targets'][KEY]['media']['style'], 'receipt')
        self.assertFalse(self.calls(self.pub, 'sendPhoto'))

    async def test_style_switch_does_not_migrate_historical_text(self):
        record = self.legacy()
        self.ctx.config['message_style'] = 'receipt'
        self.assertTrue((await self.pub.check())['ok'])
        self.assertNotIn('media', record)
        self.assertFalse(self.calls(self.pub, 'sendPhoto'))
        self.assertFalse(self.calls(self.pub, 'editMessageMedia'))
        self.assertFalse(self.calls(self.pub, 'editMessageText'))
        self.pub._photo_bytes.assert_not_awaited()

    async def test_style_edit_failure_keeps_previous_style_and_retries_same_id(self):
        await self.pub.check()
        self.ctx.config['message_style'] = 'receipt'
        original = self.pub._bot.side_effect

        async def failed(token, method, payload, **kwargs):
            if method == 'editMessageMedia':
                raise core.BotError('Unknown edit acceptance')
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = failed
        self.assertFalse((await self.pub.check())['ok'])
        self.assertEqual(self.ctx.storage.value['targets'][KEY]['media']['style'], 'poster')
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.check())['ok'])
        self.assertEqual(self.calls(restored, 'editMessageMedia')[0].args[2]['message_id'], 101)
        self.assertFalse(self.calls(restored, 'sendPhoto'))
        self.assertEqual(restored.state['targets'][KEY]['media']['style'], 'receipt')

    async def test_cancelled_style_edit_never_acknowledges_or_resends(self):
        await self.pub.check()
        self.ctx.config['message_style'] = 'receipt'
        original = self.pub._bot.side_effect

        async def cancelled(token, method, payload, **kwargs):
            if method == 'editMessageMedia':
                raise asyncio.CancelledError()
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = cancelled
        with self.assertRaises(asyncio.CancelledError):
            await self.pub.check()
        self.assertEqual(self.ctx.storage.value['targets'][KEY]['media']['style'], 'poster')
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.check())['ok'])
        self.assertEqual(self.calls(restored, 'editMessageMedia')[0].args[2]['message_id'], 101)
        self.assertFalse(self.calls(restored, 'sendPhoto'))

    async def test_uncertain_new_photo_stays_paused_after_style_switch(self):
        original = self.pub._bot.side_effect

        async def timeout(token, method, payload, **kwargs):
            if method == 'sendPhoto':
                raise core.BotError('Unknown upload acceptance', uncertain=True)
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = timeout
        self.assertFalse((await self.pub.check())['ok'])
        self.ctx.config['message_style'] = 'receipt'
        restored = await self.publisher(self.ctx)
        self.assertFalse((await restored.check())['ok'])
        self.assertEqual(restored.state['targets'][KEY]['inflight'], 0)
        self.assertFalse(self.calls(restored, 'sendPhoto'))
        self.assertFalse(self.calls(restored, 'editMessageMedia'))

    async def test_change_beyond_excerpt_edits_same_id_without_repin_or_new_send(self):
        self.release = release("开始 " + "A" * 2000 + " 尾部旧说明")
        await self.pub.check()
        first_caption = self.pub.state["targets"][KEY]["parts"][0]
        first_digest = self.pub.state["targets"][KEY]["media"]["digest"]
        self.release = release("开始 " + "A" * 2000 + " 尾部新说明")
        self.pub._bot.reset_mock()
        self.pub._photo_bytes.reset_mock()
        self.assertTrue((await self.pub.check())["ok"])
        record = self.pub.state["targets"][KEY]
        self.assertEqual(record["parts"][0], first_caption)
        self.assertNotEqual(record["media"]["digest"], first_digest)
        self.assertEqual(record["media"]["digest"], record["media"]["sent_digest"])
        edit = self.calls(self.pub, "editMessageMedia")[0]
        self.assertEqual(edit.args[2]["message_id"], 101)
        self.assertEqual(edit.args[2]["media"]["media"], "attach://photo")
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.assertFalse(self.calls(self.pub, "pinChatMessage"))

    async def test_pin_failure_only_retries_pin(self):
        original = self.pub._bot.side_effect

        async def fail_pin(token, method, payload, **kwargs):
            if method == "pinChatMessage":
                raise core.BotError("pin denied")
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = fail_pin
        self.assertFalse((await self.pub.check())["ok"])
        self.pub._bot.side_effect = original
        self.pub._bot.reset_mock()
        self.pub._photo_bytes.reset_mock()
        self.assertTrue((await self.pub.check())["ok"])
        self.assertEqual(len(self.calls(self.pub, "pinChatMessage")), 1)
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.pub._photo_bytes.assert_not_awaited()

    async def test_uncertain_send_remains_paused_after_reload(self):
        original = self.pub._bot.side_effect

        async def timeout(token, method, payload, **kwargs):
            if method == "sendPhoto":
                raise core.BotError("uncertain", uncertain=True)
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = timeout
        self.assertFalse((await self.pub.check())["ok"])
        self.assertEqual(self.ctx.storage.value["targets"][KEY]["inflight"], 0)
        restored = await self.publisher(self.ctx)
        self.assertFalse((await restored.check())["ok"])
        self.assertFalse(self.calls(restored, "sendPhoto"))
        self.assertFalse(self.calls(restored, "sendMessage"))
        restored._photo_bytes.assert_not_awaited()

    async def test_cancelled_upload_leaves_write_ahead_record(self):
        original = self.pub._bot.side_effect

        async def cancelled(token, method, payload, **kwargs):
            if method == "sendPhoto":
                raise asyncio.CancelledError()
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = cancelled
        with self.assertRaises(asyncio.CancelledError):
            await self.pub.check()
        self.assertEqual(self.ctx.storage.value["targets"][KEY]["inflight"], 0)
        restored = await self.publisher(self.ctx)
        self.assertFalse((await restored.check())["ok"])
        self.assertFalse(self.calls(restored, "sendPhoto"))

    async def test_explicit_rejection_clears_inflight_for_safe_later_retry(self):
        original = self.pub._bot.side_effect

        async def denied(token, method, payload, **kwargs):
            if method == "sendPhoto":
                raise core.BotError("denied", uncertain=False)
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = denied
        self.assertFalse((await self.pub.check())["ok"])
        self.assertIsNone(self.pub.state["targets"][KEY]["inflight"])
        self.assertEqual(len(self.calls(self.pub, "sendPhoto")), 1)

    async def test_missing_photo_receipt_stays_uncertain(self):
        original = self.pub._bot.side_effect

        async def no_id(token, method, payload, **kwargs):
            if method == "sendPhoto":
                return {"message_id": True}
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = no_id
        self.assertFalse((await self.pub.check())["ok"])
        self.assertEqual(self.pub.state["targets"][KEY]["inflight"], 0)
        self.assertFalse(self.calls(self.pub, "sendMessage"))

    async def test_local_render_failure_sends_nothing_and_keeps_retry_safe(self):
        self.pub._photo_bytes.side_effect = core.PublishError("local rendering failed")
        self.assertFalse((await self.pub.check())["ok"])
        self.assertIsNone(self.pub.state["targets"][KEY]["inflight"])
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.assertFalse(self.calls(self.pub, "sendMessage"))

    async def test_legacy_complete_record_is_not_converted_or_replayed(self):
        record = self.legacy()
        self.assertTrue((await self.pub.check())["ok"])
        self.assertNotIn("media", record)
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.assertFalse(self.calls(self.pub, "sendMessage"))
        self.pub._photo_bytes.assert_not_awaited()

    async def test_legacy_changed_text_edits_every_original_id_and_keeps_surplus(self):
        old = core.render_messages(release("原始正文\n" * 1000))
        record = self.legacy(parts=old)
        original_ids = list(record["message_ids"])
        self.release = release("正文已经缩短。")
        self.assertTrue((await self.pub.check())["ok"])
        self.assertEqual(record["message_ids"], original_ids)
        self.assertEqual(len(self.calls(self.pub, "editMessageText")), len(original_ids))
        self.assertIn("本续段已不再使用", record["parts"][-1])
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.assertFalse(self.calls(self.pub, "sendMessage"))
        self.assertFalse(self.calls(self.pub, "deleteMessage"))

    async def test_legacy_inflight_is_preserved_without_upload(self):
        record = self.legacy(inflight=0, ids=[])
        self.assertFalse((await self.pub.check())["ok"])
        self.assertEqual(record["inflight"], 0)
        self.assertNotIn("media", record)
        self.assertFalse(self.calls(self.pub, "sendPhoto"))
        self.assertFalse(self.calls(self.pub, "sendMessage"))

    async def test_failed_media_edit_retries_original_id_without_new_send(self):
        await self.pub.check()
        self.release = release("新的发布正文")
        original = self.pub._bot.side_effect

        async def timeout(token, method, payload, **kwargs):
            if method == "editMessageMedia":
                raise core.BotError("edit interrupted")
            return await original(token, method, payload, **kwargs)

        self.pub._bot.side_effect = timeout
        self.assertFalse((await self.pub.check())["ok"])
        self.pub._bot.side_effect = original
        self.pub._bot.reset_mock()
        self.assertTrue((await self.pub.check())["ok"])
        self.assertEqual(self.calls(self.pub, "editMessageMedia")[0].args[2]["message_id"], 101)
        self.assertFalse(self.calls(self.pub, "sendPhoto"))

    async def test_corrupt_media_record_fails_closed(self):
        await self.pub.check()
        self.ctx.storage.value["targets"][KEY]["media"]["sent_digest"] = "bad"
        publisher = core.ReleasePublisher(self.ctx)
        with self.assertRaisesRegex(core.PublishError, "海报发送记录异常"):
            await publisher.load()

    async def test_old_latest_is_still_blocked_before_any_bot_call(self):
        self.pub.state["latest"] = self.release
        self.pub._fetch_latest = core.ReleasePublisher._fetch_latest.__get__(self.pub)
        self.pub._github_page = AsyncMock(return_value=(200, {}, {
            "id": 9, "tag_name": "v2.0.8", "name": "Old", "body": "old",
            "published_at": "2026-12-05T01:00:00Z", "prerelease": False, "draft": False,
        }))
        self.assertFalse((await self.pub.check())["ok"])
        self.pub._bot.assert_not_awaited()

    def assert_balanced_markup(self, value):
        class BalanceReader(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.stack = []

            def handle_starttag(self, tag, attrs):
                self.stack.append(tag)

            def handle_endtag(self, tag):
                if not self.stack or self.stack.pop() != tag:
                    raise AssertionError("unbalanced HTML tag: " + tag)

        reader = BalanceReader()
        reader.feed(value)
        reader.close()
        self.assertEqual(reader.stack, [])

    def test_caption_keeps_intro_blank_lines_and_readable_list_items(self):
        data = release("改进 Telegram 插件命令调度与延迟排查。\n\n"
                       "- 新增可选事件优先级。\n"
                       "* 完善分发、授权和首次反馈的耗时统计。\n"
                       "+ 保留原有授权、资源治理和限流规则。")
        caption = core.render_photo_content(data)[0]
        self.assertIn("<b>更新内容</b>\n改进 Telegram 插件命令调度与延迟排查。\n\n", caption)
        self.assertIn("\n• 新增可选事件优先级。\n", caption)
        self.assertIn("\n• 完善分发、授权和首次反馈的耗时统计。\n", caption)
        self.assertIn("\n• 保留原有授权、资源治理和限流规则。", caption)
        self.assertIn('">查看 GitHub 发布详情</a>', caption)
        self.assertNotIn("更新摘录", caption)
        self.assertNotIn("（节选，完整内容见原文）", caption)
        self.assert_balanced_markup(caption)

    def test_caption_formats_headings_bold_code_and_safe_link_without_raw_html(self):
        data = release("### 安全更新\n"
                       "- 保留 **授权检查** 与 `command:ai`。\n"
                       "- 阅读[使用手册](https://www.awhub.cn/#/wiki/start)。\n"
                       "- 不执行 <script>alert(1)</script> & <b>源文本</b>。\n"
                       "- 拒绝[危险链接](javascript:alert)。")
        caption = core.render_photo_content(data)[0]
        self.assertIn("<b>安全更新</b>", caption)
        self.assertIn("• 保留 <b>授权检查</b> 与 <code>command:ai</code>。", caption)
        self.assertIn('<a href="https://www.awhub.cn/#/wiki/start">使用手册</a>', caption)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; &lt;b&gt;源文本&lt;/b&gt;", caption)
        self.assertNotIn('<a href="javascript:', caption)
        self.assertNotIn("<script>", caption)
        self.assertNotIn("<b>源文本</b>", caption)
        self.assert_balanced_markup(caption)

    def test_caption_deduplicates_initial_update_heading_only(self):
        for heading in ("# 更新内容", "## 更新内容", "更新内容：", "更新内容:", "更新内容"):
            with self.subTest(heading=heading):
                caption = core.render_photo_content(release("\n" + heading + "\n\n简介。\n\n- 修复一项。"))[0]
                self.assertEqual(caption.count("更新内容"), 1)
                self.assertIn("简介。\n\n• 修复一项。", caption)
                self.assert_balanced_markup(caption)

    def test_caption_visible_budget_handles_long_tag_emoji_and_balanced_truncation(self):
        tag = "🚀" * 100 + "版本" * 50
        data = release("简介包含表情 🎉。\n\n- **" + "改进🚀" * 2000 + "**\n"
                       "- 阅读[详情](https://www.awhub.cn/#/wiki/start)。", tag=tag)
        caption = core.render_photo_content(data)[0]
        self.assertLessEqual(core._visible_units(caption), 1024)
        self.assertIn(html.escape(tag), caption)
        self.assertIn(data["url"], caption)
        self.assertIn("<i>（节选，完整内容见原文）</i>", caption)
        self.assertIn('">查看 GitHub 发布详情</a>', caption)
        self.assertNotIn("\ufffd", caption)
        self.assert_balanced_markup(caption)

    def test_long_release_uses_explicit_excerpt_and_keeps_original_link(self):
        data = release(("这是完整说明。" * 100) + "\n" + "更多说明\n" * 1000)
        caption, content, details = core.render_photo_content(data)
        self.assertLessEqual(core._visible_units(caption), 1024)
        self.assertIn(data["url"], caption)
        self.assertIn("节选", caption)
        self.assertIn("仅展示部分原文", content)
        self.assertIn("原文", details[-1])

    async def test_actual_local_photo_prepare_never_connects(self):
        from PIL import Image
        data, caption = await core.ReleasePublisher._photo_bytes(self.pub, release("官方说明\n" * 30))
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(BytesIO(data)) as image:
            self.assertEqual(image.width, 1000)
            self.assertLessEqual(image.height, 900)
        self.assertIn("GitHub", caption)

    async def test_selected_style_is_forwarded_to_local_photo_preparation(self):
        from plugins_v2.platform_release import _poster
        for style in ('poster', 'receipt'):
            with self.subTest(style=style):
                self.ctx.config['message_style'] = style
                with patch.object(_poster, 'prepare_poster', AsyncMock(return_value=(BytesIO(b'local png'), 'caption'))) as prepare:
                    await core.ReleasePublisher._photo_bytes(self.pub, self.release)
                prepare.assert_awaited_once()
                self.assertEqual(prepare.await_args.kwargs['style'], style)

    async def test_extreme_valid_title_and_body_use_one_compact_photo_prepare(self):
        from PIL import Image
        from plugins_v2.platform_release import _poster
        body = "\n".join(["测" * 59] * 24 + ["测" * 30] * 56)
        data = release(body, tag="测" * 200, name="测" * 300)
        with patch.object(_poster, "prepare_poster", wraps=_poster.prepare_poster) as prepare:
            image, caption = await core.ReleasePublisher._photo_bytes(self.pub, data)
        self.assertTrue(image.startswith(b"\x89PNG"))
        prepare.assert_awaited_once()
        with Image.open(BytesIO(image)) as png:
            self.assertLessEqual(png.height, 900)
        self.assertIn(data["url"], prepare.await_args.args[0])
        self.assertNotIn('<a href=', prepare.await_args.args[0])
        self.assertIn(data["url"], caption)
        self.assertIn('<a href=', caption)
        self.assertLessEqual(core._visible_units(caption), 1024)


class BotTransportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.pub = core.ReleasePublisher(Context())

    async def test_multipart_photo_and_edit_use_existing_read_transport(self):
        self.pub._read = AsyncMock(return_value=(200, {}, b'{"ok":true,"result":{"message_id":101}}'))
        files = {"photo": ("poster.png", b"png", "image/png")}
        for method, payload in (
            ("sendPhoto", {"chat_id": CHAT, "caption": "发布", "parse_mode": "HTML"}),
            ("editMessageMedia", {"chat_id": CHAT, "message_id": 101,
                                  "media": {"type": "photo", "media": "attach://photo", "caption": "发布", "parse_mode": "HTML"}}),
        ):
            with self.subTest(method=method):
                await self.pub._bot(TOKEN, method, payload, files=files)
                options = self.pub._read.await_args.kwargs
                self.assertNotIn("json", options)
                self.assertEqual(options["files"], files)
                self.assertEqual(options["data"]["chat_id"], str(CHAT))
                if method == "editMessageMedia":
                    self.assertEqual(json.loads(options["data"]["media"]), payload["media"])

    async def test_actual_httpx_multipart_encoding_is_offline_and_attaches_photo(self):
        import httpx
        requests = []

        async def receive(request):
            requests.append((request, await request.aread()))
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 101}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(receive)) as http:
            self.pub.ctx.http = http
            await self.pub._bot(TOKEN, "sendPhoto", {
                "chat_id": CHAT, "caption": "官方发布", "parse_mode": "HTML",
            }, files={"photo": ("poster.png", b"offline png", "image/png")})
            await self.pub._bot(TOKEN, "editMessageMedia", {
                "chat_id": CHAT, "message_id": 101,
                "media": {"type": "photo", "media": "attach://photo", "caption": "官方发布", "parse_mode": "HTML"},
            }, files={"photo": ("poster.png", b"offline png", "image/png")})
        self.assertEqual(len(requests), 2)
        for request, body in requests:
            self.assertIn("multipart/form-data", request.headers["content-type"])
            self.assertIn(b'name="photo"; filename="poster.png"', body)
            self.assertIn(b"Content-Type: image/png", body)
            self.assertIn(b"offline png", body)
        self.assertIn(b'"media": "attach://photo"', requests[1][1])

    async def test_uncertain_classification_and_token_redaction_match_text_send(self):
        cases = [
            (TimeoutError("private endpoint"), True),
            ((200, {}, b"not json"), True),
            ((503, {}, b'{"ok":false,"description":"temporary"}'), True),
            ((400, {}, json.dumps({"ok": False, "description": TOKEN, "error_code": 400}).encode()), False),
            ((429, {}, b'{"ok":false,"description":"limited","error_code":429,"parameters":{"retry_after":6}}'), False),
        ]
        for response, uncertain in cases:
            with self.subTest(response=response):
                self.pub._read = AsyncMock(side_effect=response) if isinstance(response, Exception) else AsyncMock(return_value=response)
                with self.assertRaises(core.BotError) as caught:
                    await self.pub._bot(TOKEN, "sendPhoto", {"chat_id": CHAT}, files={"photo": ("x.png", b"x", "image/png")})
                self.assertEqual(caught.exception.uncertain, uncertain)
                self.assertNotIn(TOKEN, str(caught.exception))

    async def test_not_modified_media_edit_acknowledges_original_id(self):
        self.pub._read = AsyncMock(return_value=(400, {}, json.dumps({
            "ok": False, "error_code": 400,
            "description": "Bad Request: message is not modified: specified new message content and reply markup are exactly the same",
        }).encode()))
        result = await self.pub._bot(TOKEN, "editMessageMedia", {"message_id": 101}, files={"photo": ("x.png", b"x", "image/png")})
        self.assertEqual(result, {"message_id": 101})


if __name__ == "__main__":
    unittest.main()

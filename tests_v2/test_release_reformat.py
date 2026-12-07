"""Offline safety tests for restyling announcements at their original IDs."""
from __future__ import annotations

import asyncio
import copy
import json
import time
import unittest
from unittest.mock import AsyncMock, patch

from plugins_v2.platform_release import core
from tests_v2.test_poster_platform_release import BOT, CHAT, Context, KEY, TOKEN, release


class ExistingReleaseReformatTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        pause = patch.object(core.asyncio, "sleep", AsyncMock())
        pause.start()
        self.addCleanup(pause.stop)
        self.original = release("优化命令处理。\n\n- 保留授权校验\n- 优化首次响应", rid=10, tag="v2.0.8")
        self.latest = release("最新版本，不应替换已经发布的历史版本。", rid=11, tag="v2.0.9")
        self.ctx = Context()
        self.pub = await self.publisher(self.ctx)

    async def publisher(self, context):
        publisher = core.ReleasePublisher(context)
        await publisher.load()
        publisher._fetch_latest = AsyncMock(side_effect=AssertionError("must not fetch the latest release"))
        publisher._fetch_record_release = AsyncMock(return_value=copy.deepcopy(self.original))
        publisher._photo_bytes = AsyncMock(side_effect=AssertionError("must not redraw an existing poster"))

        async def bot(token, method, payload, **kwargs):
            self.assertEqual(token, TOKEN)
            if method == "getMe":
                return {"id": BOT, "is_bot": True}
            if method == "getChat":
                target = payload["chat_id"]
                chat_id = CHAT if str(target).startswith("@") else int(target)
                return {"id": chat_id, "type": "supergroup", "title": "Offline group"}
            if method == "getChatMember":
                return {"status": "administrator", "can_pin_messages": True}
            if method in {"editMessageCaption", "editMessageText"}:
                return {"message_id": payload["message_id"]}
            raise AssertionError("unexpected mutating Bot API: " + method)

        publisher._bot = AsyncMock(side_effect=bot)
        return publisher

    @staticmethod
    def calls(publisher, method):
        return [call for call in publisher._bot.await_args_list if call.args[1] == method]

    def assert_edit_only(self, publisher):
        for method in ("sendPhoto", "sendMessage", "pinChatMessage", "unpinChatMessage",
                       "deleteMessage", "editMessageMedia"):
            self.assertFalse(self.calls(publisher, method), method)
        publisher._photo_bytes.assert_not_awaited()
        publisher._fetch_latest.assert_not_awaited()

    async def record(self, *, photo=True, inflight=None, ids=None, parts=None, key=KEY):
        parts = ["旧格式，没有换行的更新内容。"] if parts is None else list(parts)
        ids = [101] if ids is None else list(ids)
        record = {
            "release_id": self.original["id"], "tag": self.original["tag"], "title": "Offline group",
            "parts": parts, "sent_parts": parts[:len(ids)], "message_ids": ids,
            "inflight": inflight, "pinned": True, "error": "",
        }
        if photo:
            record["media"] = {"type": "photo", "revision": 1, "digest": core._photo_digest(self.original),
                               "sent_digest": core._photo_digest(self.original), "style": "poster"}
        self.pub.state["latest"] = copy.deepcopy(self.latest)
        self.pub.state["targets"][key] = record
        self.pub.state["aliases"][key] = key
        await self.pub._save()
        return record

    async def test_photo_only_caption_at_original_id_and_preserves_image_and_pin(self):
        record = await self.record()
        media = copy.deepcopy(record["media"])
        result = await self.pub.reformat_existing()
        self.assertTrue(result["ok"], result)
        edits = self.calls(self.pub, "editMessageCaption")
        self.assertEqual(len(edits), 1)
        payload = edits[0].args[2]
        self.assertEqual(payload["chat_id"], CHAT)
        self.assertEqual(payload["message_id"], 101)
        self.assertEqual(payload["caption"], core.render_photo_content(self.original)[0])
        self.assertEqual(payload["parse_mode"], "HTML")
        saved = self.pub.state["targets"][KEY]
        self.assertEqual(saved["message_ids"], [101])
        self.assertEqual(saved["parts"], saved["sent_parts"])
        self.assertEqual(saved["media"], media)
        self.assertTrue(saved["pinned"])
        self.assert_edit_only(self.pub)

    async def test_historical_text_keeps_text_type_and_original_ids(self):
        await self.record(photo=False)
        result = await self.pub.reformat_existing()
        self.assertTrue(result["ok"], result)
        edits = self.calls(self.pub, "editMessageText")
        self.assertEqual(len(edits), 1)
        self.assertEqual(edits[0].args[2]["message_id"], 101)
        self.assertEqual(edits[0].args[2]["text"], core.render_messages(self.original)[0])
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assertNotIn("media", self.pub.state["targets"][KEY])
        self.assert_edit_only(self.pub)

    async def test_repeat_and_reload_are_idempotent(self):
        await self.record()
        self.assertTrue((await self.pub.reformat_existing())["ok"])
        self.pub._bot.reset_mock()
        self.assertTrue((await self.pub.reformat_existing())["ok"])
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.reformat_existing())["ok"])
        self.assertFalse(self.calls(restored, "editMessageCaption"))
        self.assert_edit_only(restored)

    async def test_reformat_does_not_upgrade_historical_release_to_latest(self):
        await self.record()
        latest_before = copy.deepcopy(self.pub.state["latest"])
        self.assertTrue((await self.pub.reformat_existing())["ok"])
        self.pub._fetch_record_release.assert_awaited_once()
        requested = self.pub._fetch_record_release.await_args.args[0]
        self.assertEqual(requested["release_id"], self.original["id"])
        record = self.pub.state["targets"][KEY]
        self.assertEqual(record["release_id"], self.original["id"])
        self.assertEqual(record["tag"], self.original["tag"])
        self.assertEqual(self.pub.state["latest"], latest_before)
        self.assertNotIn(self.latest["body"], self.calls(self.pub, "editMessageCaption")[0].args[2]["caption"])
        self.assert_edit_only(self.pub)

    async def test_uncertain_record_stays_paused_and_is_not_edited(self):
        await self.record(photo=False, inflight=0, ids=[])
        before = copy.deepcopy(self.pub.state["targets"][KEY])
        await self.pub.reformat_existing()
        self.assertEqual(self.pub.state["targets"][KEY], before)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageText"))
        self.assert_edit_only(self.pub)

    async def test_uncertain_record_with_existing_id_still_requires_manual_check(self):
        await self.record(inflight=0)
        before = copy.deepcopy(self.pub.state["targets"][KEY])
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertEqual(self.pub.state["targets"][KEY], before)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)

    async def test_no_persisted_record_does_not_create_or_fetch_release(self):
        await self.pub.reformat_existing()
        self.assertFalse(self.pub.state["targets"])
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "getChat"))
        self.assert_edit_only(self.pub)

    async def test_other_bot_record_is_not_touched(self):
        other_key = f"{BOT + 1}:{CHAT}"
        await self.record(key=other_key)
        before = copy.deepcopy(self.pub.state["targets"][other_key])
        await self.pub.reformat_existing()
        self.assertEqual(self.pub.state["targets"][other_key], before)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)

    async def test_removed_configuration_target_is_not_touched(self):
        await self.record()
        before = copy.deepcopy(self.pub.state["targets"][KEY])
        self.ctx.config["targets"] = str(CHAT - 1)
        await self.pub.reformat_existing()
        self.assertEqual(self.pub.state["targets"][KEY], before)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)

    async def test_duplicate_target_alias_edits_once(self):
        await self.record()
        self.ctx.config["targets"] = f"{CHAT}\n@offline_group"
        self.pub.state["aliases"][f"{BOT}:@offline_group"] = KEY
        self.assertTrue((await self.pub.reformat_existing())["ok"])
        self.assertEqual(len(self.calls(self.pub, "editMessageCaption")), 1)
        self.assert_edit_only(self.pub)

    async def test_reassigned_target_alias_cannot_edit_original_chat(self):
        await self.record()
        self.ctx.config["targets"] = "@offline_group"
        self.pub.state["aliases"][f"{BOT}:@offline_group"] = KEY
        self.pub._destination = AsyncMock(return_value=(f"{BOT}:{CHAT - 1}", CHAT - 1, "Other group"))
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)

    async def test_wrong_edit_ack_does_not_advance_original_caption(self):
        await self.record()
        before = list(self.pub.state["targets"][KEY]["sent_parts"])
        original_bot = self.pub._bot.side_effect

        async def wrong_ack(token, method, payload, **kwargs):
            if method == "editMessageCaption":
                return {"message_id": 999}
            return await original_bot(token, method, payload, **kwargs)

        self.pub._bot.side_effect = wrong_ack
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertEqual(self.pub.state["targets"][KEY]["sent_parts"], before)
        self.assertEqual(self.pub.state["targets"][KEY]["message_ids"], [101])
        self.assert_edit_only(self.pub)

    async def test_deleted_telegram_message_failure_never_sends_replacement(self):
        await self.record()
        before = list(self.pub.state["targets"][KEY]["sent_parts"])
        original_bot = self.pub._bot.side_effect

        async def missing_message(token, method, payload, **kwargs):
            if method == "editMessageCaption":
                raise core.BotError("Bad Request: message to edit not found", error_code=400, http_status=400)
            return await original_bot(token, method, payload, **kwargs)

        self.pub._bot.side_effect = missing_message
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertEqual(self.pub.state["targets"][KEY]["sent_parts"], before)
        self.assertEqual(self.pub.state["targets"][KEY]["message_ids"], [101])
        self.assert_edit_only(self.pub)

    async def test_shared_historical_release_is_fetched_once_for_multiple_targets(self):
        await self.record()
        other_chat = CHAT - 1
        await self.record(key=f"{BOT}:{other_chat}")
        self.ctx.config["targets"] = f"{CHAT}\n{other_chat}"
        self.assertTrue((await self.pub.reformat_existing())["ok"])
        self.pub._fetch_record_release.assert_awaited_once()
        edits = self.calls(self.pub, "editMessageCaption")
        self.assertEqual([call.args[2]["chat_id"] for call in edits], [CHAT, other_chat])
        self.assert_edit_only(self.pub)

    async def test_edit_budget_continues_remaining_targets_without_reediting_completed(self):
        chats = [CHAT - offset for offset in range(core.MESSAGE_BUDGET + 1)]
        for chat in chats:
            await self.record(key=f"{BOT}:{chat}")
        self.ctx.config["targets"] = "\n".join(map(str, chats))
        first = await self.pub.reformat_existing()
        self.assertFalse(first["ok"], first)
        edits = self.calls(self.pub, "editMessageCaption")
        self.assertEqual(len(edits), core.MESSAGE_BUDGET)
        self.assertEqual([call.args[2]["chat_id"] for call in edits], chats[:-1])
        self.assert_edit_only(self.pub)
        restored = await self.publisher(self.ctx)
        second = await restored.reformat_existing()
        self.assertTrue(second["ok"], second)
        edits = self.calls(restored, "editMessageCaption")
        self.assertEqual(len(edits), 1)
        self.assertEqual(edits[0].args[2]["chat_id"], chats[-1])
        self.assertEqual(edits[0].args[2]["message_id"], 101)
        self.assert_edit_only(restored)

    async def test_grown_text_does_not_send_continuation_or_partially_edit(self):
        await self.record(photo=False)
        long_release = release("详细内容\n" * 1500, rid=self.original["id"], tag=self.original["tag"])
        self.assertGreater(len(core.render_messages(long_release)), 1)
        self.pub._fetch_record_release.return_value = long_release
        before = copy.deepcopy(self.pub.state["targets"][KEY])
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertEqual(self.pub.state["targets"][KEY]["sent_parts"], before["sent_parts"])
        self.assertEqual(self.pub.state["targets"][KEY]["message_ids"], [101])
        self.assertFalse(self.calls(self.pub, "editMessageText"))
        self.assert_edit_only(self.pub)

    async def test_rate_limit_preserves_unacknowledged_caption_and_sets_cooldown(self):
        await self.record()
        before = list(self.pub.state["targets"][KEY]["sent_parts"])
        original_bot = self.pub._bot.side_effect

        async def limited(token, method, payload, **kwargs):
            if method == "editMessageCaption":
                raise core.BotError("offline rate limit", retry_after=60)
            return await original_bot(token, method, payload, **kwargs)

        self.pub._bot.side_effect = limited
        result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertEqual(self.pub.state["targets"][KEY]["sent_parts"], before)
        self.assertGreater(self.pub.state.get("telegram_retry_at", 0), time.time())
        self.pub._bot.reset_mock()
        await self.pub.reformat_existing()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)

    async def test_cancel_propagates_and_retries_only_same_message_id(self):
        await self.record()
        before = list(self.ctx.storage.value["targets"][KEY]["sent_parts"])
        original_bot = self.pub._bot.side_effect

        async def cancelled(token, method, payload, **kwargs):
            if method == "editMessageCaption":
                raise asyncio.CancelledError()
            return await original_bot(token, method, payload, **kwargs)

        self.pub._bot.side_effect = cancelled
        with self.assertRaises(asyncio.CancelledError):
            await self.pub.reformat_existing()
        self.assertEqual(self.ctx.storage.value["targets"][KEY]["sent_parts"], before)
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.reformat_existing())["ok"])
        self.assertEqual(self.calls(restored, "editMessageCaption")[0].args[2]["message_id"], 101)
        self.assert_edit_only(restored)

    async def test_storage_failure_before_edit_keeps_original_ack_and_sends_nothing(self):
        await self.record()
        before = copy.deepcopy(self.pub.state["targets"][KEY])
        with patch.object(self.ctx.storage, "set", AsyncMock(side_effect=RuntimeError("offline storage failed"))):
            result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assertEqual(self.pub.state["targets"][KEY], before)
        self.assertEqual(self.ctx.storage.value["targets"][KEY], before)
        self.assert_edit_only(self.pub)

    async def test_storage_failure_after_edit_reloads_as_idempotent_same_id_retry(self):
        await self.record()
        previous_ack = list(self.ctx.storage.value["targets"][KEY]["sent_parts"])
        original_set = self.ctx.storage.set
        failed = False

        async def fail_after_edit(key, value):
            nonlocal failed
            if self.calls(self.pub, "editMessageCaption") and not failed:
                failed = True
                raise RuntimeError("offline post-edit storage failure")
            return await original_set(key, value)

        with patch.object(self.ctx.storage, "set", side_effect=fail_after_edit):
            result = await self.pub.reformat_existing()
        self.assertFalse(result["ok"], result)
        self.assertTrue(failed)
        self.assertEqual(self.pub.state["targets"][KEY]["sent_parts"], previous_ack)
        self.assertEqual(self.ctx.storage.value["targets"][KEY]["sent_parts"], previous_ack)
        restored = await self.publisher(self.ctx)
        self.assertTrue((await restored.reformat_existing())["ok"])
        self.assertEqual(self.calls(restored, "editMessageCaption")[0].args[2]["message_id"], 101)
        self.assert_edit_only(self.pub)
        self.assert_edit_only(restored)

    async def test_busy_publisher_does_not_start_second_operation(self):
        await self.record()
        await self.pub.lock.acquire()
        try:
            result = await self.pub.reformat_existing()
        finally:
            self.pub.lock.release()
        self.assertFalse(result["ok"], result)
        self.pub._fetch_record_release.assert_not_awaited()
        self.assertFalse(self.calls(self.pub, "editMessageCaption"))
        self.assert_edit_only(self.pub)


class OriginalReleaseSourceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.pub = core.ReleasePublisher(Context())
        await self.pub.load()
        self.original = release("历史版本正文。", rid=10, tag="v2.0.8")
        self.record = {"release_id": 10, "tag": "v2.0.8"}
        self.pub._github_page = AsyncMock(side_effect=AssertionError("unexpected GitHub query"))

    @staticmethod
    def raw(item, **overrides):
        return {"id": item["id"], "tag_name": item["tag"], "name": item["name"], "body": item["body"],
                "published_at": item["published_at"], "prerelease": item["prerelease"], "draft": False,
                **overrides}

    async def test_matching_cached_release_is_copied_without_github_query(self):
        self.pub.state["latest"] = copy.deepcopy(self.original)
        result = await self.pub._fetch_record_release(self.record)
        self.assertEqual(result, self.original)
        result["body"] = "local change"
        self.assertEqual(self.pub.state["latest"]["body"], self.original["body"])
        self.pub._github_page.assert_not_awaited()

    async def test_historical_release_uses_exact_id_and_preserves_latest_cache(self):
        newer = release("更新版本正文。", rid=11, tag="v2.0.9")
        self.pub.state.update(latest=copy.deepcopy(newer), etag="keep-etag", etag_mode="stable")
        before = copy.deepcopy(self.pub.state)
        self.pub._github_page = AsyncMock(return_value=(200, {}, self.raw(self.original)))
        result = await self.pub._fetch_record_release(self.record)
        self.assertEqual(result, self.original)
        self.pub._github_page.assert_awaited_once_with(core.LIST_API + "/10")
        self.assertEqual(self.pub.state, before)

    async def test_historical_prerelease_is_restorable_when_current_policy_is_stable(self):
        self.pub.ctx.config["include_prereleases"] = False
        self.pub._github_page = AsyncMock(return_value=(200, {}, self.raw(self.original, prerelease=True)))
        result = await self.pub._fetch_record_release(self.record)
        self.assertTrue(result["prerelease"])
        self.assertEqual(result["id"], 10)

    async def test_api_id_tag_mismatch_and_draft_are_refused(self):
        for changes in ({"id": 11}, {"tag_name": "v2.0.9"}, {"draft": True}):
            with self.subTest(changes=changes):
                self.pub._github_page = AsyncMock(return_value=(200, {}, self.raw(self.original, **changes)))
                with self.assertRaises(core.PublishError):
                    await self.pub._fetch_record_release(self.record)
                self.assertIsNone(self.pub.state["latest"])

    async def test_unmapped_legacy_repository_source_is_refused_even_with_matching_cache(self):
        self.pub.state["latest"] = copy.deepcopy(self.original)
        for state in ("pending", "superseded"):
            with self.subTest(state=state):
                self.pub.state["repository_migration"] = {
                    "from": core.LEGACY_REPOSITORY, "to": core.REPOSITORY,
                    "state": state, "release_id": 10, "tag": "v2.0.8",
                }
                with self.assertRaises(core.PublishError):
                    await self.pub._fetch_record_release(self.record)
        self.pub._github_page.assert_not_awaited()

    async def test_invalid_release_identity_is_refused_before_network(self):
        for record in ({}, {"release_id": True, "tag": "v2.0.8"}, {"release_id": 0, "tag": "v2.0.8"},
                       {"release_id": "10", "tag": "v2.0.8"}, {"release_id": 10, "tag": ""}):
            with self.subTest(record=record):
                with self.assertRaises(core.PublishError):
                    await self.pub._fetch_record_release(record)
        self.pub._github_page.assert_not_awaited()

    async def test_not_modified_caption_edit_is_acknowledged_without_file_upload(self):
        self.pub._read = AsyncMock(return_value=(400, {}, json.dumps({
            "ok": False, "error_code": 400,
            "description": "Bad Request: message is not modified: specified new message content is the same",
        }).encode()))
        payload = {"chat_id": CHAT, "message_id": 101, "caption": "原内容", "parse_mode": "HTML"}
        result = await self.pub._bot(TOKEN, "editMessageCaption", payload)
        self.assertEqual(result, {"message_id": 101})
        args = self.pub._read.await_args
        self.assertEqual(args.args, ("POST", f"https://api.telegram.org/bot{TOKEN}/editMessageCaption"))
        self.assertEqual(args.kwargs["json"], payload)
        self.assertNotIn("files", args.kwargs)

    async def test_unrelated_bad_request_caption_error_is_not_acknowledged(self):
        self.pub._read = AsyncMock(return_value=(400, {}, json.dumps({
            "ok": False, "error_code": 400, "description": "Bad Request: message to edit not found",
        }).encode()))
        with self.assertRaises(core.BotError) as caught:
            await self.pub._bot(TOKEN, "editMessageCaption", {"chat_id": CHAT, "message_id": 101})
        self.assertFalse(caught.exception.uncertain)


if __name__ == "__main__":
    unittest.main()

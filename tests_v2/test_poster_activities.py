"""Offline poster activity regressions; never logs in, sends, or transfers."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.human_lottery import core as lottery
from plugins_v2.red_packet_send import _activity as red


CHAT = -1000000000987


class Pending:
    def __init__(self):
        self.cancelled = False

    def add_done_callback(self, callback):
        pass

    def done(self):
        return self.cancelled

    def cancel(self):
        self.cancelled = True


class Context:
    def __init__(self, **config):
        self.config = {
            "announce_delay_min": 0, "announce_delay_max": 0,
            "draw_delay_min": 0, "draw_delay_max": 0,
            "award_delay_min": 0, "award_delay_max": 0,
            "participation_reply": False, "notify_owner": False,
            "cleanup_delay": 0, **config,
        }
        self.log = Mock()
        self.storage = NS(set=AsyncMock())
        self.tasks = []

    def create_task(self, coroutine, *, name=None):
        task = Pending()
        self.tasks.append((name, coroutine, task))
        return task

    async def run(self, name):
        entry = next(row for row in self.tasks if row[0] == name)
        self.tasks.remove(entry)
        await entry[1]

    def close(self):
        for _, coroutine, task in self.tasks:
            task.cancel()
            coroutine.close()
        self.tasks.clear()


def delivery(*ids):
    return NS(id=ids[0] if ids else None, ids=list(ids), confirmed=bool(ids), delete=AsyncMock())


def poster_sender(*batches):
    sequence = iter(batches or [(101,)])

    async def send(*args, on_sent=None, **kwargs):
        result = delivery(*next(sequence))
        if on_sent is not None:
            on_sent(result)
        return result

    return AsyncMock(side_effect=send)


class OfflineCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch("socket.socket.connect", side_effect=AssertionError("network forbidden"))
        guard.start()
        self.addCleanup(guard.stop)
        self.contexts = []
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    async def asyncTearDown(self):
        red.cancel_all_tasks()
        for context in self.contexts:
            context.close()

    def context(self, **config):
        context = Context(**config)
        context.data_dir = self.temp.name
        self.contexts.append(context)
        return context

    @staticmethod
    def client():
        return NS(
            me=NS(id=123),
            send_message=AsyncMock(return_value=NS(id=601, delete=AsyncMock())),
            send_file=AsyncMock(return_value=NS(id=701, chat_id=CHAT, delete=AsyncMock())),
            delete_messages=AsyncMock(),
        )


class RedPosterTests(OfflineCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.ctx = self.context()
        self.manager = red.ActivityManager(self.ctx)
        self.client = self.client()
        self.key = self.manager._key(self.client, CHAT)
        self.activity = {
            "client": self.client, "chat_id": CHAT, "chat_title": "Offline group",
            "rp_id": 9, "creator_id": 123, "creator_name": "Owner",
            "total_amount": 300, "packet_count": 3,
            "remaining_count": 3, "remaining_amount": 300,
            "keyword": '<code>&"', "text_mode": True, "rotate_code": False,
            "used_codes": {'<code>&"'}, "prefix": "", "captcha_path": None,
            "captcha_msg_id": None, "custom": False, "participants": [],
            "distributed_amount": 0, "status": "进行中", "created_time": 1,
            "message_id": 10, "msg_ids": [], "code_msg_ids": [],
        }
        self.manager.active[self.key] = self.activity
        self.manager.locks[self.key] = asyncio.Lock()

    async def test_text_poster_retains_copyable_word_reply_and_cleanup_id(self):
        with patch.object(red, "send_poster", poster_sender((101,))) as send:
            await self.manager._publish_code(self.client, self.activity, reply_to=88)
        args, options = send.await_args
        self.assertEqual(options["reply_to"], 88)
        self.assertEqual(options["value"], 300)
        self.assertEqual(options["unit"], "魔力")
        self.assertEqual(options["style"], "poster")
        self.assertIsNone(options["image_path"])
        self.assertNotIn("<table", args[2])
        self.assertIn("<code>&lt;code&gt;&amp;&quot;</code>", args[2])
        self.assertEqual(self.activity["msg_ids"], [101])
        self.assertEqual(self.activity["code_msg_ids"], [101])
        self.assertEqual(self.activity["captcha_msg_id"], 101)
        self.client.send_message.assert_not_awaited()

    async def test_receipt_style_is_forwarded_for_announcement_rotation_status_and_result(self):
        self.ctx.config['message_style'] = 'receipt'
        with patch.object(red, 'send_poster', poster_sender((101,), (102,), (103,), (104,))) as send, \
                patch.object(self.manager, '_make_code', return_value='NEW-KEY'):
            await self.manager._publish_code(self.client, self.activity)
            await self.manager._rotate_captcha(self.client, CHAT, self.activity)
            await self.manager.get_activity_status(self.client, CHAT)
            await self.manager.end_activity(self.client, CHAT)
        self.assertEqual(send.await_count, 4)
        self.assertTrue(all(call.kwargs['style'] == 'receipt' for call in send.await_args_list))
        self.client.send_message.assert_not_awaited()

    async def test_captcha_is_image_only_including_safe_fallback_content(self):
        path = red.render_captcha("SECRET4", self.temp.name)
        self.assertTrue(path and os.path.isfile(path))
        self.activity.update(text_mode=False, keyword="SECRET4", captcha_path=path)
        with patch.object(red, "send_poster", poster_sender((101,))) as send:
            await self.manager._publish_code(self.client, self.activity, reply_to=88)
        args, options = send.await_args
        self.assertEqual(options["image_path"], path)
        self.assertNotIn("SECRET4", args[2])
        self.assertNotIn("SECRET4", repr(options))
        self.assertIn("验证码", args[2])
        send.assert_awaited_once()

    async def test_missing_captcha_rejects_before_any_announcement(self):
        self.activity.update(text_mode=False, keyword="SECRET4", captcha_path="missing.png")
        with patch.object(red, "send_poster", AsyncMock()) as send:
            with self.assertRaisesRegex(RuntimeError, "验证码图片不可用"):
                await self.manager._publish_code(self.client, self.activity)
        send.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_create_captcha_failure_releases_activity_timer_and_lock(self):
        self.manager.clear()
        with patch.object(red, "render_captcha", return_value=None), \
                patch.object(red, "send_poster", AsyncMock()) as send:
            with self.assertRaises(RuntimeError):
                await self.manager.create_redpacket(
                    self.client, NS(chat_id=CHAT, id=5), (30, 3, "前缀"),
                    sender=NS(id=123, username="owner", first_name="Owner"),
                )
        self.assertFalse(self.manager.active)
        self.assertFalse(self.manager.locks)
        self.assertFalse(self.manager.cleanup_tasks)
        timer = next(row[2] for row in self.ctx.tasks if row[0].startswith("red-packet-cleanup"))
        self.assertTrue(timer.cancelled)
        send.assert_not_awaited()

    async def test_rotate_deletes_old_poster_and_preserves_prefix_rules(self):
        self.activity.update(rotate_code=True, code_msg_ids=[90], msg_ids=[90])
        with patch.object(self.manager, "_make_code", return_value="NEW4"), \
                patch.object(red, "send_poster", poster_sender((101,))) as send:
            await self.manager._rotate_captcha(self.client, CHAT, self.activity)
        self.client.delete_messages.assert_awaited_once_with(CHAT, [90])
        self.assertEqual(self.activity["keyword"], "NEW4")
        self.assertEqual(self.activity["code_msg_ids"], [101])
        self.assertIn("上一个口令已失效", send.await_args.args[2])

    async def test_failed_captcha_rotation_does_not_keep_deleted_reply_target(self):
        self.activity.update(text_mode=False, rotate_code=True, captcha_msg_id=90,
                             code_msg_ids=[90], msg_ids=[90])
        with patch.object(self.manager, "_make_code", return_value="NEW4"), \
                patch.object(red, "render_captcha", return_value=None):
            with self.assertRaises(RuntimeError):
                await self.manager._rotate_captcha(self.client, CHAT, self.activity)
        self.client.delete_messages.assert_awaited_once_with(CHAT, [90])
        self.assertIsNone(self.activity["captcha_msg_id"])

    async def test_uncertain_and_cancelled_announcements_are_not_retried(self):
        for error in (TimeoutError("uncertain"), asyncio.CancelledError()):
            with self.subTest(error=type(error).__name__), \
                    patch.object(red, "send_poster", AsyncMock(side_effect=error)) as send:
                with self.assertRaises(type(error)):
                    await self.manager._publish_code(self.client, self.activity)
                send.assert_awaited_once()
        self.client.send_message.assert_not_awaited()
        self.client.send_file.assert_not_awaited()

    async def test_accepted_announcement_without_id_is_not_resent(self):
        with patch.object(red, "send_poster", poster_sender(())) as send:
            await self.manager._publish_code(self.client, self.activity)
        send.assert_awaited_once()
        self.assertEqual(self.activity["keyword"], '<code>&"')
        self.assertIsNone(self.activity["captcha_msg_id"])

    async def test_settlement_keeps_complete_long_list_and_cleans_one_poster(self):
        self.ctx.config["end_delete_delay"] = 1
        self.activity.update(captcha_msg_id=100, msg_ids=[100], distributed_amount=150,
                             participants=[{
                                 "user_id": i + 1, "username": f"User <{i}> & Friend",
                                 "public_username": "", "amount": 1,
                             } for i in range(150)])
        with patch.object(red, "send_poster", poster_sender((101,))) as send:
            await self.manager.end_activity(self.client, CHAT)
        content = send.await_args.args[2]
        self.assertIn("150. ", content)
        self.assertIn("User &lt;149&gt; &amp; Friend", content)
        self.assertNotIn("<table", content)
        self.assertEqual(send.await_args.kwargs["reply_to"], 100)
        with patch.object(red.asyncio, "sleep", AsyncMock()):
            await self.ctx.run("red-packet-batch-delete")
        self.client.delete_messages.assert_awaited_once_with(CHAT, [100, 101])
        self.assertEqual(self.manager.history()[0]["participants"], 150)
        self.assertFalse(self.manager.active)

    async def test_settlement_timeout_still_finishes_without_resend(self):
        with patch.object(red, "send_poster", AsyncMock(side_effect=TimeoutError())) as send:
            await self.manager.end_activity(self.client, CHAT)
        send.assert_awaited_once()
        self.assertFalse(self.manager.active)
        self.assertEqual(len(self.manager.history()), 1)
        self.client.send_message.assert_not_awaited()

    async def test_transfer_and_custom_congratulation_remain_plain(self):
        self.ctx.config["congrats_text"] = "{name} / {amount} / #{id}"
        self.client.send_message.side_effect = [NS(id=201), NS(id=202)]
        with patch.object(red, "send_poster", AsyncMock()) as send:
            await self.manager._send_redpacket(self.client, NS(chat_id=CHAT, id=55), "A <B>", 100)
        calls = self.client.send_message.await_args_list
        self.assertEqual(calls[0].args, (CHAT, "+100"))
        self.assertEqual(calls[0].kwargs, {"reply_to": 55})
        self.assertEqual(calls[1].args, (CHAT, "🧧 #9｜A <B> / 100 / #9"))
        self.assertEqual(calls[1].kwargs, {"reply_to": 55})
        self.assertEqual(self.activity["msg_ids"], [201, 202])
        send.assert_not_awaited()

    async def test_actual_poster_sends_once_and_uses_returned_id(self):
        await self.manager._publish_code(self.client, self.activity, reply_to=88)
        self.client.send_file.assert_awaited_once()
        options = self.client.send_file.await_args.kwargs
        self.assertEqual(options["reply_to"], 88)
        self.assertIn("<code>&lt;code&gt;&amp;\"</code>", options["caption"])
        self.assertEqual(self.activity["code_msg_ids"], [701])
        self.client.send_message.assert_not_awaited()

    async def test_actual_captcha_render_failure_preserves_challenge_only(self):
        from plugins_v2.red_packet_send import _poster
        path = red.render_captcha("SECRET4", self.temp.name)
        original = Path(path).read_bytes()
        self.activity.update(text_mode=False, keyword="SECRET4", captcha_path=path)
        with patch.object(_poster, "render_poster", side_effect=OSError("offline render unavailable")):
            await self.manager._publish_code(self.client, self.activity)
        self.client.send_file.assert_awaited_once()
        sent_image = self.client.send_file.await_args.args[1]
        self.assertEqual(sent_image.getvalue(), original)
        self.assertNotIn("SECRET4", self.client.send_file.await_args.kwargs["caption"])
        self.client.send_message.assert_not_awaited()

    async def test_actual_long_settlement_lists_people_in_one_image(self):
        self.activity.update(distributed_amount=30, participants=[{
            "user_id": i + 1, "username": f"Offline person {i}", "public_username": "", "amount": 1,
        } for i in range(30)])
        await self.manager.end_activity(self.client, CHAT)
        self.client.send_file.assert_awaited_once()
        self.client.send_message.assert_not_awaited()
        self.assertEqual(self.manager.history()[0]["participants"], 30)


class LotteryPosterTests(OfflineCase):
    def manager(self, **config):
        context = self.context(**config)
        client = self.client()
        return context, client, lottery.LotteryManager(context)

    async def create(self, manager, client, *, prize="100魔力", keyword="参加", mode="count"):
        params = {
            "prize": prize, "winners": 1, "duration": 10 if mode == "time" else 0,
            "draw_mode": mode, "participant_target": 10 if mode == "count" else 0,
            "keyword": keyword, "award_amount": "100",
        }
        await manager.create(client, NS(chat_id=CHAT),
                             NS(id=CHAT, title="Offline group", username="lottery_group"),
                             NS(id=123, first_name="Owner"), params)
        return manager.active[lottery._activity_key(client, CHAT)]

    async def participate(self, manager, client, *, reply_id=101, user_id=88):
        message = NS(id=501, chat_id=CHAT, raw_text="参加",
                     get_reply_message=AsyncMock(return_value=NS(id=reply_id)))
        return await manager.participate(client, message,
                                         NS(id=user_id, first_name="<Winner & Friend>", username="winner"))

    async def test_create_reply_participation_draw_cleanup_and_plain_award(self):
        ctx, client, manager = self.manager(require_reply=True)
        with patch.object(lottery, "send_poster", poster_sender((101,), (201,), (301,))) as send:
            activity = await self.create(manager, client)
            self.assertEqual(activity["announcement_ids"], {101})
            self.assertTrue(await self.participate(manager, client))
            self.assertFalse(await self.participate(manager, client))
            await manager.status(client, CHAT)
            self.assertTrue(await manager.draw(activity["key"]))
        self.assertEqual(send.await_count, 3)
        self.assertTrue(all(call.kwargs['style'] == 'poster' for call in send.await_args_list))
        self.assertEqual(send.await_args.kwargs["reply_to"], 101)
        self.assertIn('href="https://t.me/winner"', send.await_args.args[2])
        self.assertIn("&lt;Winner &amp; Friend&gt;", send.await_args.args[2])
        self.assertIn("https://t.me/lottery_group/101", send.await_args.args[2])
        client.send_message.assert_awaited_once_with(CHAT, "+100", reply_to=501)
        await ctx.run("human-lottery-cleanup")
        self.assertEqual(set(client.delete_messages.await_args.args[1]), {101, 201, 301, 501, 601})
        self.assertEqual(manager.history()[0]["award"]["success"], 1)
        self.assertFalse(manager.active)

    async def test_receipt_style_is_forwarded_for_create_status_result_and_cancel(self):
        _, client, manager = self.manager(message_style='receipt', auto_award=False)
        with patch.object(lottery, 'send_poster', poster_sender((101,), (102,), (103,), (104,), (105,))) as send:
            activity = await self.create(manager, client)
            await manager.status(client, CHAT)
            await self.participate(manager, client)
            await manager.draw(activity['key'])
            another = await self.create(manager, client)
            await manager.cancel(another['key'])
        self.assertEqual(send.await_count, 5)
        self.assertTrue(all(call.kwargs['style'] == 'receipt' for call in send.await_args_list))
        client.send_message.assert_not_awaited()

    async def test_custom_templates_keep_format_links_and_unknown_placeholders(self):
        _, client, manager = self.manager(
            auto_award=False,
            announce_template='<blockquote>{prize} <code>{keyword}</code> {kept}</blockquote>',
            result_template='<b>{prize}</b> {winner_list} <a href="{announcement_link}">原公告</a>',
        )
        with patch.object(lottery, "send_poster", poster_sender((101,), (301,))) as send:
            activity = await self.create(manager, client, prize="<100 & 魔力>")
            self.assertEqual(send.await_args.args[2],
                             '<blockquote>&lt;100 &amp; 魔力&gt; <code>参加</code> {kept}</blockquote>')
            await self.participate(manager, client)
            await manager.draw(activity["key"])
        content = send.await_args.args[2]
        self.assertIn('<b>&lt;100 &amp; 魔力&gt;</b>', content)
        self.assertIn('<a href="https://t.me/lottery_group/101">原公告</a>', content)
        client.send_message.assert_not_awaited()

    async def test_long_winner_list_remains_complete_input_to_single_poster(self):
        _, client, manager = self.manager(auto_award=False)
        with patch.object(lottery, "send_poster", poster_sender((101,), (301,))) as send:
            activity = await self.create(manager, client)
            activity["winner_count"] = 120
            activity["participants"] = {
                i: {"id": i, "name": f"Long participant {i}", "username": "", "message_id": 500 + i}
                for i in range(1, 121)
            }
            await manager.draw(activity["key"])
        content = send.await_args.args[2]
        self.assertIn("120. ", content)
        for i in range(1, 121):
            self.assertIn(f"user_id={i}\"", content)
        self.assertEqual(send.await_count, 2)
        self.assertEqual(send.await_args.kwargs["details"], ("120 人参与 · 120 人中奖",))

    async def test_not_enough_keeps_custom_template_and_cleanup_id(self):
        _, client, manager = self.manager(message_style='receipt', empty_template="<blockquote>{prize}: {participants}/{minimum}</blockquote>")
        with patch.object(lottery, "send_poster", poster_sender((101,), (301,))) as send:
            activity = await self.create(manager, client, prize="<100 & 魔力>")
            await manager.draw(activity["key"])
        self.assertEqual(send.await_args.args[2], "<blockquote>&lt;100 &amp; 魔力&gt;: 0/1</blockquote>")
        self.assertEqual(send.await_args.kwargs['style'], 'receipt')
        self.assertEqual(activity["message_ids"], {101, 301})
        self.assertEqual(manager.history()[0]["status"], "人数不足")
        client.send_message.assert_not_awaited()

    async def test_missing_id_does_not_duplicate_or_create_broken_link(self):
        ctx, client, manager = self.manager(require_reply=True)
        with patch.object(lottery, "send_poster", poster_sender(())) as send:
            activity = await self.create(manager, client)
        self.assertIsNone(activity["announcement_id"])
        self.assertEqual(activity["announcement_link"], "")
        self.assertFalse(await self.participate(manager, client, reply_id=None))
        send.assert_awaited_once()
        client.send_message.assert_not_awaited()
        ctx.log.warning.assert_called_once()

    async def test_announcement_timeout_releases_reservation_without_retry(self):
        _, client, manager = self.manager()
        with patch.object(lottery, "send_poster", AsyncMock(side_effect=TimeoutError())) as send:
            with self.assertRaises(TimeoutError):
                await self.create(manager, client)
        self.assertFalse(manager.active)
        self.assertFalse(manager._creating)
        send.assert_awaited_once()
        client.send_message.assert_not_awaited()

    async def test_result_timeout_never_awards_retries_or_draws_twice(self):
        _, client, manager = self.manager()
        with patch.object(lottery, "send_poster", poster_sender((101,))):
            activity = await self.create(manager, client)
        await self.participate(manager, client)
        with patch.object(lottery, "send_poster", AsyncMock(side_effect=TimeoutError())) as send:
            with self.assertRaises(TimeoutError):
                await manager.draw(activity["key"])
            self.assertFalse(await manager.draw(activity["key"]))
        send.assert_awaited_once()
        client.send_message.assert_not_awaited()

    async def test_cancel_cleans_poster_and_cancels_timer(self):
        ctx, client, manager = self.manager()
        with patch.object(lottery, "send_poster", poster_sender((101,), (301,))) as send:
            activity = await self.create(manager, client, mode="time")
            timer = manager.tasks[activity["key"]]
            self.assertTrue(await manager.cancel(activity["key"]))
        self.assertTrue(timer.cancelled)
        self.assertEqual(send.await_args.kwargs["reply_to"], 101)
        self.assertEqual(activity["message_ids"], {101, 301})
        await ctx.run("human-lottery-cancel-cleanup")
        self.assertEqual(set(client.delete_messages.await_args.args[1]), {101, 301})
        self.assertEqual(manager.history()[0]["status"], "已取消")

    async def test_cancelled_send_restores_activity_and_does_not_resend(self):
        _, client, manager = self.manager()
        with patch.object(lottery, "send_poster", poster_sender((101,))):
            activity = await self.create(manager, client)
        with patch.object(lottery, "send_poster", AsyncMock(side_effect=asyncio.CancelledError())) as send:
            with self.assertRaises(asyncio.CancelledError):
                await manager.cancel(activity["key"])
        self.assertEqual(activity["status"], "进行中")
        send.assert_awaited_once()
        client.send_message.assert_not_awaited()

    async def test_status_uses_safe_caption_and_keeps_keyword_copyable(self):
        _, client, manager = self.manager()
        with patch.object(lottery, "send_poster", poster_sender((101,), (201,))) as send:
            await self.create(manager, client, prize="<100 & 魔力>", keyword="<参与&>")
            await manager.status(client, CHAT)
        content = send.await_args.args[2]
        self.assertNotIn("<table", content)
        self.assertIn("&lt;100 &amp; 魔力&gt;", content)
        self.assertIn("<code>&lt;参与&amp;&gt;</code>", content)

    async def test_close_cancels_timer_and_clears_activity(self):
        _, client, manager = self.manager()
        with patch.object(lottery, "send_poster", poster_sender((101,))):
            activity = await self.create(manager, client, mode="time")
        timer = manager.tasks[activity["key"]]
        manager.close()
        self.assertTrue(timer.cancelled)
        self.assertFalse(manager.active)
        self.assertFalse(manager.locks)
        self.assertFalse(manager.tasks)

    async def test_actual_long_result_stays_one_image_and_keeps_original_link(self):
        _, client, manager = self.manager(auto_award=False)
        activity = await self.create(manager, client)
        activity["winner_count"] = 30
        activity["participants"] = {
            i: {"id": i, "name": f"Offline participant {i}", "username": "", "message_id": 500 + i}
            for i in range(1, 31)
        }
        await manager.draw(activity["key"])
        self.assertEqual(client.send_file.await_count, 2)
        self.assertIn("https://t.me/lottery_group/701", client.send_file.await_args.kwargs["caption"])
        client.send_message.assert_not_awaited()

    async def test_actual_thousand_winner_draw_keeps_compact_caption_and_all_awards(self):
        from PIL import Image
        ctx, client, manager = self.manager(max_winners=1000, auto_award=True, message_style='receipt')
        client.send_file.side_effect = [
            NS(id=701, chat_id=CHAT, delete=AsyncMock()),
            NS(id=702, chat_id=CHAT, delete=AsyncMock()),
        ]
        award_ids = iter(range(10001, 11001))

        async def award(*args, **kwargs):
            return NS(id=next(award_ids), chat_id=CHAT, delete=AsyncMock())

        client.send_message.side_effect = award
        params = lottery._parse_create("创建抽奖 100魔力 1000 10分钟 参加", ctx.config)
        self.assertEqual(params["winners"], 1000)
        await manager.create(
            client, NS(chat_id=CHAT), NS(id=CHAT, title="Offline group", username="lottery_group"),
            NS(id=123, first_name="Owner"), params,
        )
        activity = manager.active[lottery._activity_key(client, CHAT)]
        timer = manager.tasks[activity["key"]]
        for i in range(1, 1001):
            prefix = f'Winner {i} '
            name = prefix + ('&<>"' * 32)[:128 - len(prefix)]
            activity["participants"][i] = {"id": i, "name": name, "username": "", "message_id": 5000 + i}
            activity["message_ids"].add(5000 + i)
        with patch.object(lottery.random, 'SystemRandom', return_value=NS(sample=lambda items, count: items[:count])):
            self.assertTrue(await manager.draw(activity["key"]))
        self.assertFalse(await manager.draw(activity["key"]))
        self.assertTrue(timer.cancelled)
        self.assertFalse(manager.active)
        self.assertEqual(client.send_file.await_count, 2)
        result = client.send_file.await_args.args[1]
        self.assertTrue(result.getvalue().startswith(b'\x89PNG\r\n\x1a\n'))
        with Image.open(result) as image:
            self.assertLessEqual(image.height, 900)
        caption = client.send_file.await_args.kwargs['caption']
        self.assertIn('1000', caption)
        self.assertIn('Winner 1', caption)
        self.assertNotIn('Winner 1000', caption)
        self.assertIn('https://t.me/lottery_group/701', caption)
        self.assertLessEqual(len(caption.encode('utf-8')), 1024)
        self.assertLessEqual(len(caption.encode('utf-16-le')) // 2, 1024)
        for participant in activity['participants'].values():
            self.assertEqual(len(participant['name']), 128)
        self.assertEqual(client.send_message.await_count, 1000)
        self.assertEqual({call.kwargs['reply_to'] for call in client.send_message.await_args_list}, set(range(5001, 6001)))
        for call in client.send_message.await_args_list:
            self.assertEqual(call.args, (CHAT, '+100'))
            self.assertEqual(set(call.kwargs), {'reply_to'})
        history = manager.history()[0]
        self.assertEqual(history['status'], '已开奖')
        self.assertEqual(history['participants'], 1000)
        self.assertEqual(len(history['winners']), 1000)
        self.assertEqual({row['id'] for row in history['winners']}, set(range(1, 1001)))
        self.assertEqual(history['winners'][-1]['name'], activity['participants'][1000]['name'])
        self.assertEqual(history['award']['success'], 1000)
        self.assertEqual(history['award']['total'], 1000)
        self.assertEqual(history['award']['failed'], [])
        await ctx.run('human-lottery-history')
        ctx.storage.set.assert_awaited_once()
        await ctx.run('human-lottery-cleanup')
        client.delete_messages.assert_awaited_once()
        expected = {701, 702} | set(range(5001, 6001)) | set(range(10001, 11001))
        self.assertEqual(set(client.delete_messages.await_args.args[1]), expected)


if __name__ == "__main__":
    unittest.main()

"""幸运抽奖：用户账号在群里发起、收集参与者并随机开奖。"""

from __future__ import annotations

import asyncio
import copy
from datetime import datetime
import html
import random
import re
import time
from ._command_runtime import CommandTasks
from ._poster import send_poster



__plugin__ = {
    "name": "幸运抽奖",
    "id": "human_lottery",
    "version": '2.1.0',
    "requirements": ["Pillow>=10.0"],
    "author": "AWdress",
    "scope": "user",
    "default_enabled": False,
    "render_mode": "vue",
    "description": "用用户账号在群里像真人一样发起抽奖：群友发送关键词参与，到时随机开奖，支持状态、提前开奖、取消和历史记录。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/lucky_lottery.svg",
    "changelog": "v2.0.6 抽奖命令本地快速筛选\n- 无关命令不再查询群组与发送者，只有有效创建活动才加载所需身份\n- 状态、开奖、取消和参数提示去除无用实体查询，保留原权限与业务间隔\n\n"
                 "v1.1.1 简化创建格式\n- 删除重复的“每人奖励”参数，奖品即为每位中奖者获得的奖励\n- 自动发奖金额统一从奖品名称中提取\n\nv1.1.0 优化抽奖交互与清理\n- 支持按时间或人数开奖、参与提示、昵称链接、原消息链接和结束清理\n\nv1.0.2 更名并启用原创 Logo\n- 插件名称调整为「幸运抽奖」并使用原创 Logo\n\nv1.0.1 新增自动发奖\n- 开奖后回复中奖者参与消息发送奖励命令\n\nv1.0.0 初始版本\n- 支持用户账号发起、参与、开奖、取消和历史记录",
}

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.7 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")
__plugin__["changelog"] = "v2.0.8 抽奖富文本展示\n- 公告、开奖结果与状态支持原生富文本，保留自定义模板与链接地址\n- 分段公告支持回复参与并统一清理；发奖指令保持纯文本，超时不自动重发\n\n" + __plugin__.get("changelog", "")


DEFAULTS = {
    "message_style": "poster",
    "enabled": True,
    "create_word": "创建抽奖",
    "status_word": "抽奖状态",
    "draw_word": "立即开奖",
    "cancel_word": "取消抽奖",
    "default_keyword": "参与抽奖",
    "default_duration": 10,
    "default_winners": 1,
    "min_participants": 1,
    "max_duration": 1440,
    "max_winners": 100,
    "allow_creator": False,
    "require_reply": False,
    "delete_commands": True,
    "announce_delay_min": 1,
    "announce_delay_max": 3,
    "draw_delay_min": 2,
    "draw_delay_max": 8,
    "progress_every": 0,
    "participation_reply": True,
    "participation_reply_delete": 5,
    "cleanup_delay": 30,
    "blacklist_ids": "",
    "notify_owner": True,
    "auto_award": True,
    "award_command": "+{amount}",
    "award_delay_min": 1,
    "award_delay_max": 3,
    "announce_template": "🎁 <b>幸运抽奖 #{lottery_id}</b>\n\n✨ 奖品：<b>{prize}</b>\n🏆 中奖名额：{winners} 人\n{draw_rule}\n\n发送关键词参与：\n<code>{keyword}</code>\n\n每人限参与一次，祝你好运 🍀",
    "result_template": "🎊 <b>幸运开奖 #{lottery_id}</b>\n\n🎁 奖品：<b>{prize}</b>\n👥 参与人数：{participants} 人\n🏆 中奖名单：\n{winner_list}\n\n🔗 <a href=\"{announcement_link}\">查看本次抽奖</a>\n\n恭喜中奖，感谢大家参与 ✨",
    "empty_template": "这次抽奖参与人数不足（{participants}/{minimum}），先取消啦，下次再来～",
}


_manager = None


def _to_int(value, default: int, low: int = 0, high: int = 10**9) -> int:
    try:
        return max(low, min(high, int(float(value))))
    except (TypeError, ValueError):
        return default


def _parse_ids(raw) -> set[int]:
    result = set()
    for part in re.split(r"[\s,，]+", str(raw or "")):
        try:
            result.add(int(part))
        except (TypeError, ValueError):
            pass
    return result


def _display_name(user) -> str:
    if not user:
        return "未知用户"
    return str(
        getattr(user, "first_name", None)
        or getattr(user, "username", None)
        or getattr(user, "id", "未知用户")
    )


def _winner_label(item: dict) -> str:
    name = html.escape(str(item.get("name") or "用户"))
    username = str(item.get("username") or "").strip().lstrip("@")
    if username:
        return f'<a href="https://t.me/{html.escape(username, quote=True)}">{name}</a>'
    try:
        user_id = int(item.get("id") or 0)
    except (TypeError, ValueError):
        user_id = 0
    return f'<a href="tg://openmessage?user_id={user_id}">{name}</a>' if user_id > 0 else name


def _message_link(chat, message_id: int) -> str:
    username = str(getattr(chat, "username", None) or "").strip().lstrip("@")
    if username:
        return f"https://t.me/{username}/{message_id}"
    chat_id = str(getattr(chat, "id", ""))
    internal = chat_id[4:] if chat_id.startswith("-100") else chat_id.lstrip("-")
    return f"https://t.me/c/{internal}/{message_id}"


class _SafeValues(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _format_template(template: str, **values) -> str:
    """未知占位符原样保留，避免用户自定义文案中的花括号导致活动失败。"""
    return str(template or "").format_map(_SafeValues(values))


def _activity_key(client, chat_id: int) -> str:
    me = getattr(client, "me", None)
    account_id = getattr(me, "id", None) or id(client)
    return f"{account_id}:{chat_id}"


def _parse_create(text: str, cfg: dict):
    """格式：创建抽奖 奖品 中奖人数 10分钟|20人 参与词。"""
    word = str(cfg.get("create_word") or "创建抽奖").strip()
    raw = str(text or "").strip()
    if raw != word and not raw.startswith(word + " "):
        return None
    body = raw[len(word):].strip()
    if not body:
        return {"error": "格式：创建抽奖 奖品 中奖人数 10分钟/20人 参与关键词"}
    parts = body.split()
    if len(parts) < 4:
        return {"error": "参数不足，例如：创建抽奖 1000魔力 3 10分钟 冲鸭"}
    if len(parts) > 4:
        return {"error": "参数过多；奖品即为每位中奖者的奖励，例如：创建抽奖 1000魔力 3 10分钟 冲鸭"}
    prize = parts[0]
    if not prize:
        return {"error": "奖品不能为空"}
    winners = _to_int(
        parts[1] if len(parts) > 1 and parts[1] else cfg.get("default_winners"),
        1, 1, _to_int(cfg.get("max_winners"), 100, 1, 1000),
    )
    condition = parts[2]
    match = re.fullmatch(r"(\d+)\s*(分钟|分|人)", condition)
    if not match:
        return {"error": "开奖条件请写成 10分钟（定时）或 20人（满员）"}
    condition_value = int(match.group(1))
    draw_mode = "count" if match.group(2) == "人" else "time"
    if draw_mode == "time":
        duration = _to_int(condition_value, 10, 1, _to_int(cfg.get("max_duration"), 1440, 1, 10080))
        participant_target = 0
    else:
        duration = 0
        participant_target = _to_int(condition_value, 1, 1, 100000)
    keyword = parts[3]
    if not keyword:
        return {"error": "参与关键词不能为空"}
    if len(prize) > 200 or len(keyword) > 50:
        return {"error": "奖品最多 200 字，参与关键词最多 50 字"}
    award_amount = ""
    if cfg.get("auto_award", True):
        amount_match = re.search(r"\d+(?:\.\d+)?", prize.replace(",", ""))
        award_amount = amount_match.group(0) if amount_match else ""
    return {
        "prize": prize, "winners": winners, "duration": duration,
        "draw_mode": draw_mode, "participant_target": participant_target,
        "keyword": keyword, "award_amount": award_amount,
    }


async def _safe_delete(message):
    try:
        await message.delete()
    except Exception:  # noqa: BLE001 - 无删除权限时不影响主流程
        pass


class LotteryManager:
    HISTORY_KEY = "lottery_history"
    HISTORY_MAX = 200

    def __init__(self, ctx):
        self.ctx = ctx
        self.active: dict[str, dict] = {}
        self.tasks: dict[str, asyncio.Task] = {}
        self.locks: dict[str, asyncio.Lock] = {}
        self._creating: set[str] = set()
        self._history: list = []

    def _cfg(self, key, default=None):
        return self.ctx.config.get(key, DEFAULTS.get(key, default))

    @staticmethod
    async def _human_delay(low, high):
        low, high = max(0, float(low)), max(0, float(high))
        if low > high:
            low, high = high, low
        if high:
            await asyncio.sleep(random.uniform(low, high))

    def _next_id(self) -> int:
        seq = _to_int(getattr(self, "_seq", 0), 0) + 1
        self._seq = seq
        self.ctx.create_task(self.ctx.storage.set("lottery_seq", seq), name="human-lottery-sequence")
        return seq

    async def create(self, client, message, chat, creator, params: dict) -> bool:
        key = _activity_key(client, message.chat_id)
        if key in self.active or key in self._creating:
            await client.send_message(message.chat_id, "这个群已经有一场抽奖在进行了，先开奖或取消再创建吧～")
            return False
        # Reserve in memory before the first await, without holding a lock over
        # human delay or Telegram. Different chats remain independent.
        self._creating.add(key)
        try:
            return await self._create_activity(client, message, chat, creator, params, key)
        finally:
            self._creating.discard(key)

    async def _create_activity(self, client, message, chat, creator, params, key):
        await self._human_delay(
            self._cfg("announce_delay_min", 1),
            self._cfg("announce_delay_max", 3),
        )
        now = time.time()
        draw_at = now + params["duration"] * 60 if params["draw_mode"] == "time" else 0
        lottery_id = self._next_id()
        draw_time = datetime.fromtimestamp(draw_at).strftime("%m-%d %H:%M") if draw_at else "满员立即开奖"
        draw_rule = (
            f"⏰ 开奖时间：{draw_time}"
            if params["draw_mode"] == "time"
            else f"👥 开奖条件：满 {params['participant_target']} 人"
        )
        template = str(self._cfg("announce_template", DEFAULTS["announce_template"]))
        text = _format_template(
            template,
            prize=html.escape(params["prize"]), winners=params["winners"],
            keyword=html.escape(params["keyword"]), duration=params["duration"],
            draw_time=draw_time, draw_rule=draw_rule, lottery_id=lottery_id,
        )
        announcement_ids = set()
        try:
            announcement = await send_poster(
                client, message.chat_id, text,
                on_sent=lambda delivery: announcement_ids.update(delivery.ids),
                title=f"幸运抽奖 #{lottery_id}", value=params["prize"],
                details=(f"{params['winners']} 个中奖名额", draw_rule), theme="gold",
                style=self.ctx.config.get("message_style", "poster"),
            )
        except (Exception, asyncio.CancelledError):
            if announcement_ids:
                cleanup = self._delete_later(
                    client, message.chat_id, announcement_ids,
                    self._cfg("cleanup_delay", 30),
                )
                try:
                    self.ctx.create_task(cleanup, name="human-lottery-announcement-cleanup")
                except Exception:
                    cleanup.close()
                    self.ctx.log.warning("抽奖 #%s 部分公告清理未能安排", lottery_id)
            raise
        announcement_id = announcement.id
        announcement_ids.update(announcement.ids)
        if not announcement_id:
            # Delivery can be accepted without a usable message ID. Do not
            # repeat the announcement (or turn a successful send into failure).
            self.ctx.log.warning("抽奖 #%s 公告已提交，但未返回可用消息 ID；无法引用或清理该公告", lottery_id)

        activity = {
            "key": key,
            "lottery_id": lottery_id,
            "client": client,
            "chat_id": message.chat_id,
            "chat_title": getattr(chat, "title", "") or str(message.chat_id),
            "creator_id": getattr(creator, "id", 0),
            "creator_name": _display_name(creator),
            "announcement_id": announcement_id,
            "announcement_ids": announcement_ids,
            "announcement_link": _message_link(chat, announcement_id) if announcement_id else "",
            "prize": params["prize"],
            "winner_count": params["winners"],
            "keyword": params["keyword"],
            "award_amount": params.get("award_amount", ""),
            "duration": params["duration"],
            "draw_mode": params["draw_mode"],
            "participant_target": params["participant_target"],
            "created_at": now,
            "draw_at": draw_at,
            "participants": {},
            "message_ids": set(announcement_ids),
            "status": "进行中",
        }
        self.active[key] = activity
        self.locks[key] = asyncio.Lock()
        if params["draw_mode"] == "time":
            self.tasks[key] = self.ctx.create_task(self._wait_and_draw(key), name="human-lottery-draw-timer")
            self.tasks[key].add_done_callback(lambda _task, k=key: self.tasks.pop(k, None))
        self.ctx.log.info(
            "群 %s (%s) 创建抽奖 #%s：%s，%s 人，模式=%s，关键词=%s",
            activity["chat_title"], message.chat_id,
            lottery_id, params["prize"], params["winners"],
            params["draw_mode"], params["keyword"],
        )
        return True

    async def _wait_and_draw(self, key: str):
        try:
            activity = self.active.get(key)
            if not activity:
                return
            await asyncio.sleep(max(0, activity["draw_at"] - time.time()))
            await self.draw(key, reason="到时开奖")
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            self.ctx.log.error("自动开奖失败：%r", exc)

    async def participate(self, client, message, user) -> bool:
        key = _activity_key(client, message.chat_id)
        activity = self.active.get(key)
        if not activity or activity["status"] != "进行中":
            return False
        if str(message.raw_text or "").strip() != activity["keyword"]:
            return False
        user_id = getattr(user, "id", 0)
        if not user_id or user_id in _parse_ids(self._cfg("blacklist_ids", "")):
            return False
        if not self._cfg("allow_creator", False) and user_id == activity["creator_id"]:
            return False
        if self._cfg("require_reply", False):
            replied = await message.get_reply_message()
            announcement_ids = activity.get("announcement_ids") or {activity["announcement_id"]}
            if not any(announcement_ids) or not replied or getattr(replied, "id", None) not in announcement_ids:
                return False

        async with self.locks[key]:
            activity = self.active.get(key)
            if not activity or user_id in activity["participants"]:
                return False
            activity["participants"][user_id] = {
                "id": user_id,
                "name": _display_name(user),
                "username": getattr(user, "username", None) or "",
                "message_id": getattr(message, "id", None),
                "joined_at": time.time(),
            }
            if getattr(message, "id", None):
                activity["message_ids"].add(message.id)
            count = len(activity["participants"])

        if self._cfg("participation_reply", True):
            reply = await client.send_message(
                activity["chat_id"],
                f"✅ {_winner_label(activity['participants'][user_id])} 已成功参与 · 当前 {count} 人",
                reply_to=getattr(message, "id", None),
                parse_mode="html",
            )
            if reply:
                activity["message_ids"].add(reply.id)
                self.ctx.create_task(self._delete_later(
                    client, activity["chat_id"], [reply.id],
                    self._cfg("participation_reply_delete", 5),
                ), name="human-lottery-reply-delete")

        every = _to_int(self._cfg("progress_every", 0), 0, 0, 1000)
        if every and count % every == 0:
            await self._human_delay(0.5, 2.0)
            progress = await client.send_message(
                activity["chat_id"],
                f"抽奖 #{activity['lottery_id']} 已有 {count} 人参加啦，继续等有缘人～",
            )
            if progress:
                activity["message_ids"].add(progress.id)
        if (
            activity["draw_mode"] == "count"
            and count >= activity["participant_target"]
            and activity["status"] == "进行中"
        ):
            self.ctx.create_task(self.draw(key, reason="人数已满开奖"), name="human-lottery-draw")
        return True

    @staticmethod
    async def _delete_later(client, chat_id: int, message_ids, delay):
        await asyncio.sleep(max(0, float(delay or 0)))
        ids = [int(mid) for mid in set(message_ids or []) if mid]
        if not ids:
            return
        try:
            await client.delete_messages(chat_id, ids)
        except Exception:  # noqa: BLE001 - 单条回退，尽量清理完整
            for message_id in ids:
                try:
                    await client.delete_messages(chat_id, message_id)
                except Exception:
                    pass

    async def draw(self, key: str, reason: str = "手动开奖") -> bool:
        activity = self.active.get(key)
        if not activity:
            return False
        async with self.locks.setdefault(key, asyncio.Lock()):
            activity = self.active.get(key)
            if not activity or activity["status"] != "进行中":
                return False
            activity["status"] = "开奖中"

        task = self.tasks.get(key)
        current = asyncio.current_task()
        if task and task is not current and not task.done():
            task.cancel()

        await self._human_delay(
            self._cfg("draw_delay_min", 2),
            self._cfg("draw_delay_max", 8),
        )
        participants = list(activity["participants"].values())
        minimum = _to_int(self._cfg("min_participants", 1), 1, 1, 100000)
        winners = []
        if len(participants) >= minimum:
            count = min(activity["winner_count"], len(participants))
            winners = random.SystemRandom().sample(participants, count)
            winner_list = "\n".join(
                f"{index}. {_winner_label(item)}"
                for index, item in enumerate(winners, 1)
            )
            text = _format_template(
                self._cfg("result_template", DEFAULTS["result_template"]),
                prize=html.escape(activity["prize"]), participants=len(participants),
                winners=len(winners), winner_list=winner_list,
                lottery_id=activity["lottery_id"], keyword=html.escape(activity["keyword"]),
                announcement_link=activity["announcement_link"],
            )
            result_message = await send_poster(
                activity["client"], activity["chat_id"], text,
                reply_to=activity["announcement_id"],
                on_sent=lambda delivery: activity["message_ids"].update(delivery.ids),
                title=f"幸运开奖 #{activity['lottery_id']}", value=activity["prize"],
                details=(f"{len(participants)} 人参与 · {len(winners)} 人中奖",), theme="gold",
                style=self.ctx.config.get("message_style", "poster"),
            )
            activity["message_ids"].update(result_message.ids)
            award_result = await self._send_awards(activity, winners)
            status = "已开奖"
        else:
            award_result = {"enabled": False, "success": 0, "total": 0, "failed": []}
            text = _format_template(
                self._cfg("empty_template", DEFAULTS["empty_template"]),
                prize=html.escape(activity["prize"]), participants=len(participants),
                minimum=minimum, lottery_id=activity["lottery_id"],
            )
            result_message = await send_poster(
                activity["client"], activity["chat_id"], text,
                reply_to=activity["announcement_id"],
                on_sent=lambda delivery: activity["message_ids"].update(delivery.ids),
                title=f"幸运抽奖 #{activity['lottery_id']} · 人数不足", value=activity["prize"],
                details=(f"{len(participants)} 人参与 · 至少需要 {minimum} 人",), theme="gold",
                style=self.ctx.config.get("message_style", "poster"),
            )
            activity["message_ids"].update(result_message.ids)
            status = "人数不足"

        self._finish(activity, status, winners, reason, award_result)
        self.ctx.create_task(self._delete_later(
            activity["client"], activity["chat_id"], activity["message_ids"],
            self._cfg("cleanup_delay", 30),
        ), name="human-lottery-cleanup")
        if self._cfg("notify_owner", True):
            try:
                await self.ctx.notify(
                    {
                        "抽奖编号": activity["lottery_id"], "状态": status,
                        "奖品": activity["prize"], "参与人数": len(participants),
                        "中奖人数": len(winners),
                    },
                    level="success" if winners else "warning",
                    category="幸运抽奖",
                    account=activity["client"],
                )
            except Exception as exc:  # noqa: BLE001
                self.ctx.log.warning("开奖通知失败：%r", exc)
        return True

    async def _send_awards(self, activity: dict, winners: list[dict]) -> dict:
        amount = str(activity.get("award_amount") or "").strip()
        if not self._cfg("auto_award", True) or not amount:
            if self._cfg("auto_award", True) and not amount:
                self.ctx.log.warning(
                    "抽奖 #%s 未提取到奖励金额，已跳过自动发奖",
                    activity["lottery_id"],
                )
            return {"enabled": False, "success": 0, "total": len(winners), "failed": []}

        command = _format_template(
            str(self._cfg("award_command", "+{amount}") or "+{amount}"),
            amount=amount,
            prize=activity["prize"],
            lottery_id=activity["lottery_id"],
        ).strip()
        success, failed = 0, []
        for winner in winners:
            message_id = winner.get("message_id")
            try:
                if not message_id:
                    raise RuntimeError("缺少参与消息 ID")
                await self._human_delay(
                    self._cfg("award_delay_min", 1),
                    self._cfg("award_delay_max", 3),
                )
                sent = await activity["client"].send_message(
                    activity["chat_id"],
                    command,
                    reply_to=message_id,
                )
                if not sent:
                    raise RuntimeError("Telegram 未返回发奖消息")
                activity["message_ids"].add(sent.id)
                success += 1
                self.ctx.log.info(
                    "抽奖 #%s 已给 %s (%s) 发奖：%s",
                    activity["lottery_id"], winner["name"], winner["id"], command,
                )
            except Exception as exc:  # noqa: BLE001
                failed.append({"id": winner["id"], "name": winner["name"], "error": str(exc)})
                self.ctx.log.error(
                    "抽奖 #%s 给 %s (%s) 发奖失败：%r",
                    activity["lottery_id"], winner["name"], winner["id"], exc,
                )
        return {
            "enabled": True, "amount": amount, "command": command,
            "success": success, "total": len(winners), "failed": failed,
        }

    async def cancel(self, key: str, reason: str = "手动取消") -> bool:
        activity = self.active.get(key)
        if not activity or activity["status"] != "进行中":
            return False
        # Draw and cancel may now arrive through separate owned tasks. Claim
        # cancellation atomically before Telegram so they cannot both finish.
        activity["status"] = "取消中"
        task = self.tasks.get(key)
        if task and task is not asyncio.current_task() and not task.done():
            task.cancel()
        try:
            cancel_message = await send_poster(
                activity["client"], activity["chat_id"],
                f"<b>抽奖 #{activity['lottery_id']} 已取消</b>\n大家不用再发参与关键词啦～",
                reply_to=activity["announcement_id"],
                on_sent=lambda delivery: activity["message_ids"].update(delivery.ids),
                title=f"幸运抽奖 #{activity['lottery_id']} · 已取消", value=activity["prize"],
                details=(f"{len(activity['participants'])} 人参与",), theme="gold",
                style=self.ctx.config.get("message_style", "poster"),
            )
        except (Exception, asyncio.CancelledError):
            if self.active.get(key) is activity and activity["status"] == "取消中":
                activity["status"] = "进行中"
            raise
        activity["message_ids"].update(cancel_message.ids)
        self._finish(
            activity, "已取消", [], reason,
            {"enabled": False, "success": 0, "total": 0, "failed": []},
        )
        self.ctx.create_task(self._delete_later(
            activity["client"], activity["chat_id"], activity["message_ids"],
            self._cfg("cleanup_delay", 30),
        ), name="human-lottery-cancel-cleanup")
        return True

    def _finish(
        self, activity: dict, status: str, winners: list, reason: str,
        award_result: dict,
    ):
        history = list(self._history)
        if not isinstance(history, list):
            history = []
        history.append({
            "lottery_id": activity["lottery_id"],
            "chat_id": activity["chat_id"],
            "chat_title": activity["chat_title"],
            "prize": activity["prize"],
            "keyword": activity["keyword"],
            "winner_count": activity["winner_count"],
            "participants": len(activity["participants"]),
            "winners": [{"id": w["id"], "name": w["name"]} for w in winners],
            "award": award_result,
            "status": status,
            "reason": reason,
            "created_at": activity["created_at"],
            "finished_at": time.time(),
        })
        self._history = history[-self.HISTORY_MAX:]
        self.ctx.create_task(self.ctx.storage.set(self.HISTORY_KEY, self._history), name="human-lottery-history")
        key = activity["key"]
        self.active.pop(key, None)
        self.locks.pop(key, None)
        self.ctx.log.info(
            "抽奖 #%s %s：参与 %s，中奖 %s",
            activity["lottery_id"], status, len(activity["participants"]), len(winners),
        )

    async def status(self, client, chat_id: int):
        activity = self.active.get(_activity_key(client, chat_id))
        if not activity:
            await client.send_message(chat_id, "这个群现在没有进行中的抽奖～")
            return
        remain = max(0, int(activity["draw_at"] - time.time())) if activity["draw_at"] else 0
        rule = (
            f"距离开奖：约 {remain // 60} 分 {remain % 60} 秒"
            if activity["draw_mode"] == "time"
            else f"开奖条件：满 {activity['participant_target']} 人（还差 {max(0, activity['participant_target'] - len(activity['participants']))} 人）"
        )
        status_message = await send_poster(
            client, chat_id,
            f"<b>🎟 抽奖 #{activity['lottery_id']} 状态</b>\n\n"
            f"奖品：{html.escape(activity['prize'])}\n"
            f"参与人数：{len(activity['participants'])} 人\n"
            f"中奖名额：{activity['winner_count']} 人\n"
            f"{html.escape(rule)}\n\n"
            f"参与关键词：<code>{html.escape(activity['keyword'])}</code>",
            reply_to=activity["announcement_id"],
            on_sent=lambda delivery: activity["message_ids"].update(delivery.ids),
            title=f"幸运抽奖 #{activity['lottery_id']} · 进行中", value=activity["prize"],
            details=(f"{len(activity['participants'])} 人参与 · {activity['winner_count']} 个中奖名额", rule),
            style=self.ctx.config.get("message_style", "poster"),
            theme="gold",
        )
        activity["message_ids"].update(status_message.ids)

    def snapshot(self):
        now = time.time()
        return [{
            "key": key,
            "lottery_id": a["lottery_id"],
            "chat_id": a["chat_id"],
            "chat_title": a["chat_title"],
            "prize": a["prize"],
            "keyword": a["keyword"],
            "winner_count": a["winner_count"],
            "participants": len(a["participants"]),
            "draw_time": (
                datetime.fromtimestamp(a["draw_at"]).strftime("%m-%d %H:%M")
                if a["draw_at"] else f"满 {a['participant_target']} 人"
            ),
            "remaining_seconds": max(0, int(a["draw_at"] - now)) if a["draw_at"] else 0,
            "status": a["status"],
        } for key, a in self.active.items()]

    def history(self):
        raw = self._history
        if not isinstance(raw, list):
            return []
        result = []
        for item in reversed(raw):
            row = dict(item)
            row["winner_names"] = "、".join(w.get("name", "") for w in row.get("winners", []))
            row["time"] = datetime.fromtimestamp(
                row.get("finished_at", 0)
            ).strftime("%Y-%m-%d %H:%M")
            result.append(row)
        return result

    def close(self):
        for task in list(self.tasks.values()):
            if not task.done():
                task.cancel()
        self.tasks.clear()
        self.active.clear()
        self.locks.clear()


async def setup(ctx):
    global _manager
    commands = CommandTasks(ctx)
    _manager = LotteryManager(ctx)
    saved = await ctx.storage.get(_manager.HISTORY_KEY, [])
    _manager._history = saved if isinstance(saved, list) else []
    _manager._seq = await ctx.storage.get("lottery_seq", 0)
    manager = _manager

    if hasattr(ctx, "dashboard"):
        @ctx.dashboard.register("overview", title="幸运抽奖活动", refresh_interval=60)
        async def dashboard_overview():
            history = [row for row in _manager._history if isinstance(row, dict)]
            return {
                "metrics": [
                    {"label": "进行中", "value": len(_manager.active), "unit": "场"},
                    {"label": "最近已开奖", "value": sum(row.get("status") == "已开奖" for row in history), "unit": "场"},
                    {"label": "最近已取消", "value": sum(row.get("status") == "已取消" for row in history), "unit": "场"},
                ],
                "message": f"历史统计仅覆盖保留的最近 {len(history)} 场；不展示参与者、口令或中奖名单。",
            }

    def owner_pattern(text):
        if not ctx.config.get("enabled", DEFAULTS["enabled"]):
            return False
        cfg = {**DEFAULTS, **dict(ctx.config or {})}
        raw = str(text or "").strip()
        return _parse_create(raw, cfg) is not None or raw in (
            str(cfg["status_word"]).strip(), str(cfg["draw_word"]).strip(),
            str(cfg["cancel_word"]).strip(),
        )

    @ctx.on_message(pattern=owner_pattern,incoming=False,outgoing=True,interactive=True,priority=100)
    async def on_owner_command(event):
        if not event.is_group:
            return
        client, message = event.client, event.message
        if not ctx.config.get("enabled", DEFAULTS["enabled"]):
            return
        text = str(message.raw_text or "").strip()
        cfg = {**DEFAULTS, **dict(ctx.config or {})}
        create = _parse_create(text, cfg)
        if create is None and text not in (
            str(cfg["status_word"]).strip(),
            str(cfg["draw_word"]).strip(),
            str(cfg["cancel_word"]).strip(),
        ):
            return
        if not commands.claim(event,"command:lottery"):return
        original=copy.copy(message)
        has_media=bool(getattr(message,"media",None))
        if create is not None and create.get("error"):
            reply=await client.send_message(event.chat_id,create["error"])
            if reply and cfg.get("delete_commands",True):
                delay=_to_int(cfg.get("participation_reply_delete",5),5,0,86400)
                try:ctx.create_task(manager._delete_later(client,event.chat_id,[reply.id],delay),name="human-lottery-error-delete")
                except Exception as error:ctx.log.debug("抽奖提示清理未安排：%s",type(error).__name__)
            if cfg.get("delete_commands",True) and not has_media:await _safe_delete(message)
            return
        status=await message.reply("处理中…") if has_media else message
        if not has_media:await status.edit("处理中…")
        async def fail(text):
            if commands.active:await status.edit(text)
        async def work():
            if create is not None:
                chat=await event.get_chat()
                creator=await event.get_sender()
                await manager.create(client,original,chat,creator,create)
            elif text == str(cfg["status_word"]).strip():
                await manager.status(client,event.chat_id)
            elif text == str(cfg["draw_word"]).strip():
                key = _activity_key(client, event.chat_id)
                if not await manager.draw(key, reason="命令提前开奖"):
                    await client.send_message(event.chat_id, "这个群没有可以开奖的活动～")
            elif text == str(cfg["cancel_word"]).strip():
                key = _activity_key(client, event.chat_id)
                if not await manager.cancel(key):
                    await client.send_message(event.chat_id, "这个群没有可以取消的抽奖～")
            if commands.active:
                if cfg.get("delete_commands",True):await _safe_delete(status)
                else:await status.edit("抽奖操作已完成")
        await commands.submit("command:lottery",work,name="human-lottery-command",on_failure=fail)

    @ctx.on_message(incoming=True)
    async def on_participation(event):
        if not event.is_group:
            return
        if not ctx.config.get("enabled", DEFAULTS["enabled"]):
            return
        client, message = event.client, event.message
        user = await event.get_sender()
        try:
            await _manager.participate(client, message, user)
        except Exception as exc:  # noqa: BLE001
            ctx.log.error("记录抽奖参与者失败：%r", exc)

    @ctx.on_api("/activities", methods=["GET"])
    async def api_activities(req):
        return {"items": _manager.snapshot()}

    @ctx.on_api("/history", methods=["GET"])
    async def api_history(req):
        return {"items": _manager.history()}

    @ctx.on_api("/draw", methods=["POST"])
    async def api_draw(req):
        key = str((req.json or {}).get("key") or "")
        ok = bool(key) and await _manager.draw(key, reason="管理面板提前开奖")
        return {"ok": ok, "message": "已开奖" if ok else "活动不存在或已结束"}

    @ctx.on_api("/cancel", methods=["POST"])
    async def api_cancel(req):
        key = str((req.json or {}).get("key") or "")
        ok = bool(key) and await _manager.cancel(key, reason="管理面板取消")
        return {"ok": ok, "message": "已取消" if ok else "活动不存在或已结束"}

    ctx.log.info("幸运抽奖插件已启用")


async def teardown(ctx):
    global _manager
    if _manager:
        _manager.close()
    _manager = None
    ctx.log.info("幸运抽奖插件已停用")

__plugin__["changelog"] = "v2.0.9 单条海报图文\n- 公告、状态、开奖结果和取消通知统一海报；保留模板、引用参与与中奖名单。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.1.0 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

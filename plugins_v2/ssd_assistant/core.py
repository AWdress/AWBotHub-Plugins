"""SpringSunDay 官方活动参与与本人转账确认，不发起转账、不记账。"""
from __future__ import annotations

import asyncio
import copy
import math
import random
import time

from ._parsers import (
    BOT_ID, GROUPS, parse_lottery, parse_redpack, transfer_request, confirmation_pending,
    confirmation_amount, confirmation_button, raw_text,
    keyboard, callback_data, button_url, slash_prefixed, is_command_message,
    _safe_code,
)
from ._choice import ChoiceError, resolve_choice
from ._state import ActionJournal
from ._activity_stats import attempted as _activity_attempted, tracked as _tracked
from ._ssd_rich import RichButton, content


DEFAULTS = {
    "lottery_enabled": False,
    "redpack_enabled": False,
    "notify_enabled": True,
    "lottery_delay_min_seconds": 2,
    "lottery_delay_max_seconds": 5,
    "ssd_click_mode": "off",
    "confirm_delay_seconds": 0.5,
}


def _enabled(value):
    return (value is True or type(value) is int and value == 1
            or isinstance(value, str) and value.lower().strip() == "true")


def _delay(value, default, maximum):
    try:
        result = float(value)
        return min(maximum, max(0, result)) if math.isfinite(result) else default
    except (ValueError, TypeError, OverflowError):
        return default


def _id(value):
    return value if type(value) is int and value > 0 else None


def _partial(message):
    return bool(getattr(getattr(message, "rich_message", None), "part", False))


def _local_reply(message, chat_id):
    peer = getattr(getattr(message, "reply_to", None), "reply_to_peer_id", None)
    if peer is None:
        return True
    from telethon import utils
    from telethon.tl.types import PeerChannel
    return isinstance(peer, PeerChannel) and utils.get_peer_id(peer) == chat_id


def lottery_delay(config):
    if ("lottery_delay_min_seconds" not in config and "lottery_delay_max_seconds" not in config
            and "lottery_delay_seconds" in config):
        # 保留早期已保存的固定等待；新配置统一使用随机范围。
        return _delay(config["lottery_delay_seconds"], 2, 60)
    lower = _delay(config.get("lottery_delay_min_seconds", 2), 2, 60)
    upper = _delay(config.get("lottery_delay_max_seconds", 5), 5, 60)
    if lower > upper:
        raise ValueError("抽奖最短等待不能大于最长等待")
    return random.uniform(lower, upper)


def _fresh(message, maximum_age):
    date = getattr(message, "date", None)
    if date is None:
        return True
    try:
        age = time.time() - date.timestamp()
        return math.isfinite(age) and -60 <= age <= maximum_age
    except (AttributeError, TypeError, ValueError, OverflowError, OSError):
        return False


def _confirmation_revision(message):
    """Stable content, entities, reply and callback snapshot, never object identity."""
    if message is None:
        return None
    entities = []
    body = content(message)
    for entity in body.entities:
        user = getattr(entity, "user_id", None)
        if user is not None and type(user) is not int:
            user = (type(user).__name__, getattr(user, "user_id", None))
        entities.append((type(entity).__name__, getattr(entity, "offset", None),
                         getattr(entity, "length", None), getattr(entity, "url", None), user))
    return (
        getattr(message, "chat_id", None), getattr(message, "id", None),
        getattr(message, "sender_id", None), getattr(message, "reply_to_msg_id", None),
        getattr(getattr(message, "reply_to", None), "reply_to_peer_id", None) is not None,
        body.text, tuple(entities),
        tuple(tuple((type(button).__name__, type(getattr(button, "type", None)).__name__,
                     getattr(button, "text", None), callback_data(button), button_url(button))
                    for button in row) for row in keyboard(message)),
    )


class SSDAssistant:
    def __init__(self, ctx):
        self.ctx = ctx
        self.journal = ActionJournal(ctx.storage)
        self.closed = False
        self.accounts = {}
        self.current = {}  # 编辑到达后替换快照；延迟结束时不使用过期口令/按钮。
        self.received = {group: {"count": 0, "last_at": None} for group in GROUPS}
        self.last_check = {}
        self.check_lock = asyncio.Lock()
        self.check_cache = None

    def checked(self, message, kind, detail):
        self.last_check[kind] = {"message_id": message.id, "chat_id": getattr(message, "chat_id", None),
                                 "detail": detail, "at": time.time()}

    def show_action(self, key):
        row = self.journal.items.get(key)
        if row is None:
            return
        check = self.last_check.get(row["kind"])
        if (check and check["message_id"] == row["message_id"]
                and check["chat_id"] == row["chat_id"]):
            check.update(detail=row.get("detail") or "已登记，详见执行记录",
                         at=row.get("updated_at", row["created_at"]))

    async def _complete_rich(self, client, message, group):
        """普通 get_messages 仍可能只返回 part，保留原消息的客户端和回复关系。"""
        from telethon.tl.functions.messages import GetRichMessageRequest

        if self.closed or not self.trusted(message, group) or not _id(message.id):
            return None
        peer = getattr(message, "input_chat", None) or group
        result = await asyncio.wait_for(client(GetRichMessageRequest(peer=peer, id=message.id)), timeout=5)
        matches = [m for m in result.messages if getattr(m, "id", None) == message.id
                   and getattr(m, "chat_id", None) == group and self.trusted(m, group)]
        if self.closed or len(matches) != 1:
            return None
        full = matches[0]
        if (_partial(full) or not getattr(getattr(full, "rich_message", None), "blocks", None)
                or getattr(full, "reply_to_msg_id", None) != getattr(message, "reply_to_msg_id", None)
                or not _local_reply(full, group) or not _local_reply(message, group)
                or getattr(full, "edit_date", None) != getattr(message, "edit_date", None)
                or getattr(full, "reply_markup", None) != getattr(message, "reply_markup", None)):
            return None
        complete = copy.copy(message)
        complete.rich_message = full.rich_message
        return complete

    async def inspect_recent(self):
        """只读检查当前实例的两个官方群，不参与活动、转账或写操作记录。"""
        async with self.check_lock:
            client = self.ctx.user
            if self.closed or client is None:
                return {"results": ["当前实例没有已连接的 Telegram 用户账号"]}
            if self.check_cache and time.monotonic() - self.check_cache[0] < 60:
                return self.check_cache[1]

            async def inspect_group(group):
                try:
                    messages = await asyncio.wait_for(
                        client.get_messages(group, limit=30, from_user=BOT_ID), timeout=12)
                    official = [m for m in messages if self.trusted(m, group)]
                    draws = matched = packs = matched_packs = prompts = buttons = empty = rich = 0
                    fragments = restored = media_only = 0
                    fetch_error = None
                    # 历史检查限制额外请求量，遇到网络错误或限流就停止补读。
                    budget = 3
                    for msg in official:
                        rich += int(bool(getattr(msg, "rich_message", None)))
                        if _partial(msg):
                            fragments += 1
                            if not budget or self.closed:
                                continue
                            budget -= 1
                            try:
                                msg = await self._complete_rich(client, msg, group)
                            except Exception as exc:
                                fetch_error = type(exc).__name__
                                budget = 0
                                continue
                            if msg is None:
                                continue
                            restored += 1
                        text = raw_text(msg).strip()
                        if not text:
                            media = getattr(msg, "media", None)
                            if (media and type(media).__name__ not in ("MessageMediaEmpty", "MessageMediaUnsupported")
                                    and not getattr(msg, "rich_message", None)):
                                media_only += 1
                            else:
                                empty += 1
                        elif "的抽奖" in text:
                            draw = parse_lottery(msg)
                            if draw is not None or "进行中" in text:
                                draws += 1
                                matched += int(draw is not None)
                        elif "红包" in text:
                            pack = parse_redpack(msg)
                            if pack is not None or "进行中" in text:
                                packs += 1
                                matched_packs += int(pack is not None)
                        elif "请确认转账" in text or "转出金额" in text:
                            prompts += 1
                            buttons += int(confirmation_pending(msg) and confirmation_amount(msg) is not None)
                    parts = [f"官方消息 {len(official)} 条", f"原生富文本 {rich} 条"]
                    if fragments:
                        parts.append(f"富文本片段 {fragments} 条，补全 {restored} 条")
                    if fetch_error:
                        parts.append(f"补读中止（{fetch_error}）")
                    if media_only:
                        parts.append(f"无文字媒体 {media_only} 条")
                    if empty:
                        parts.append(f"无可读正文 {empty} 条")
                    parts.append(f"进行中抽奖识别 {matched}/{draws}" if draws else "未见进行中抽奖")
                    parts.append(f"进行中红包识别 {matched_packs}/{packs}" if packs else "未见进行中红包")
                    parts.append(f"确认卡识别 {buttons}/{prompts}" if prompts else "未见确认卡")
                    return f"群 {group} · " + " · ".join(parts)
                except Exception as exc:
                    return f"群 {group} · 无法检查（{type(exc).__name__}）"

            results = await asyncio.gather(*(inspect_group(group) for group in GROUPS))
            from telethon.tl import types
            if not getattr(types, "RichMessage", None):
                results.insert(0, "当前平台的 Telethon 不支持原生富文本，请升级平台后重试")
            self.check_cache = (time.monotonic(), {"results": results})
            return self.check_cache[1]

    def stop(self):
        self.closed = True
        self.current.clear()

    def mode(self):
        value = self.ctx.config.get("ssd_click_mode", "off")
        return value if value in ("off", "once", "5min") else "off"

    async def own_id(self, client):
        key = id(client)
        if key not in self.accounts or self.accounts[key][0] is not client:
            uid = _id(getattr(client, "_self_id", None)) or _id(getattr(getattr(client, "me", None), "id", None))
            if not uid:
                user = await asyncio.wait_for(client.get_me(), timeout=10)
                uid = _id(getattr(user, "id", None))
            if not uid:
                raise ValueError("无法核实当前 Telegram 账号")
            self.accounts[key] = (client, uid)
        return self.accounts[key][1]

    @staticmethod
    def trusted(message, chat_id):
        message_chat = getattr(message, "chat_id", chat_id)
        return (chat_id in GROUPS and message_chat == chat_id
                and getattr(message, "sender_id", None) == BOT_ID
                and not getattr(message, "out", False)
                and not getattr(message, "fwd_from", None))

    async def handle(self, event):
        if self.closed:
            return
        message, client, chat_id = event.message, event.client, event.chat_id
        if not self.trusted(message, chat_id) or not _id(getattr(message, "id", None)):
            return
        stats = self.received[chat_id]
        stats["count"] += 1
        stats["last_at"] = time.time()
        try:
            # 先更新已在等待的消息，即使编辑后已开奖或已取消也要阻止旧操作。
            cached = self.accounts.get(id(client))
            if cached and cached[0] is client:
                key = (cached[1], chat_id, message.id)
                if key in self.current:
                    self.current[key] = message
            text = raw_text(message).strip()
            media = getattr(message, "media", None)
            missing = not text and (media is None or type(media).__name__ in ("MessageMediaEmpty", "MessageMediaUnsupported"))
            if ((_partial(message) or missing)
                    and (self.mode() != "off" or _enabled(self.ctx.config.get("lottery_enabled", False))
                         or _enabled(self.ctx.config.get("redpack_enabled", False)))):
                latest = await self._latest(client, message, chat_id)
                if self.closed or latest is None:
                    self.checked(message, "empty", "未能取回完整的官方消息")
                    return
                message = latest
                text = raw_text(message).strip()
            if not text:
                self.checked(message, "empty", "官方消息没有可读取的正文")
                return
            if is_command_message(message):
                return
            lottery = parse_lottery(message)
            redpack = parse_redpack(message) if lottery is None else None
            if lottery is not None:
                if not _enabled(self.ctx.config.get("lottery_enabled", False)):
                    self.checked(message, "lottery", "抽奖开关已关闭")
                    return
            elif redpack is not None:
                if not _enabled(self.ctx.config.get("redpack_enabled", False)):
                    self.checked(message, "redpack", "红包开关已关闭")
                    return
            elif "的抽奖" in text and "进行中" in text:
                self.checked(message, "lottery", "未能核实活动编号、参与人数或唯一参与方式")
                return
            elif "红包" in text and "进行中" in text:
                self.checked(message, "redpack", "未能核实红包编号、剩余额度或唯一领取方式")
                return
            elif self.mode() == "off":
                if "请确认转账" in text:
                    self.checked(message, "transfer", "自动确认已关闭")
                return
            elif not confirmation_pending(message):
                if "请确认转账" in text and not text.startswith("🎁"):
                    await self._missing_button(message, await self.own_id(client))
                return
            account_id = await self.own_id(client)
            if self.closed:
                return
            self.current[(account_id, chat_id, message.id)] = message
            while len(self.current) > 256:
                self.current.pop(next(iter(self.current)))
            if lottery is not None:
                self.checked(message, "lottery", "已识别，参与情况见执行记录")
                await self.join(client, message, chat_id, account_id, lottery)
            elif redpack is not None:
                self.checked(message, "redpack", "已识别，领取情况见执行记录")
                await self.claim(client, message, chat_id, account_id, redpack)
            else:
                await self.confirm(client, message, chat_id, account_id)
        except asyncio.CancelledError:
            raise
        except Exception:
            self.checked(message, "error", "处理异常，请查看插件日志")
            self.ctx.log.exception("SpringSunDay 助手处理失败（群 %s，消息 %s），未自动补发或重试", chat_id, message.id)

    async def _finish(self, key, status, detail, **values):
        try:
            await self.journal.finish(key, status, detail, **values)
            self.show_action(key)
        except Exception:
            self.ctx.log.exception("SpringSunDay 助手保存操作结果失败，保留防重占位，请核对群内结果")

    async def _latest(self, client, message, chat_id):
        """排队中的编辑回调可能尚未运行，操作前从 Telegram 重读当前消息。"""
        try:
            peer = getattr(message, "input_chat", None) or chat_id
            latest = await asyncio.wait_for(client.get_messages(peer, ids=message.id), timeout=10)
            if (latest is not None and getattr(latest, "id", None) == message.id
                    and self.trusted(latest, chat_id)):
                if _partial(latest):
                    return await self._complete_rich(client, latest, chat_id)
                return latest
        except Exception as exc:
            self.ctx.log.warning("SSD 操作前无法复核最新消息（%s），本次跳过", type(exc).__name__)
        return None

    async def join(self, client, message, chat_id, account_id, lottery):
        await self._participate(client, message, chat_id, account_id, lottery, "lottery")

    async def claim(self, client, message, chat_id, account_id, redpack):
        await self._participate(client, message, chat_id, account_id, redpack, "redpack")

    async def _notify_activity(self, key):
        if self.closed or not _enabled(self.ctx.config.get("notify_enabled", True)):
            return
        row = self.journal.items.get(key)
        if (not row or row.get("status") not in ("sent", "clicked", "uncertain", "skipped")
                or row.get("status") == "skipped" and not row.get("choice_skipped")):
            return
        label = "抽奖" if row["kind"] == "lottery" else "红包"
        identifier = row.get("lottery_id") or row.get("redpack_id")
        link = f"https://t.me/c/{str(row['chat_id'])[4:]}/{row['message_id']}"
        status = {"sent": "口令已发送", "clicked": "参与按钮已点击" if row["kind"] == "lottery"
                  else "领取按钮已点击", "uncertain": "结果待核对", "skipped": "未参与"}[row["status"]]
        rows = [["状态", status], ["活动编号", str(identifier)],
                ["账号", str(row.get("account_id") or "当前账号")],
                ["详情", str(row["detail"])], ["群消息", link]]
        options = {"level": "warning" if row["status"] in ("uncertain", "skipped") else "info",
                   "category": "SpringSunDay助手", "count_activity": False}
        try:
            notify_table = getattr(self.ctx, "notify_table", None)
            if callable(notify_table):
                notice = notify_table(
                    ["项目", "内容"], rows, caption=f"SpringSunDay助手 · {label}",
                    bordered=True, striped=True, align=["left", "left"], **options)
            else:
                # 兼容仅有 notify 的宿主，交由平台转换和降级；只选择一次投递方式。
                notice = self.ctx.notify(
                    [{"项目": name, "内容": value} for name, value in rows], **options)
            await asyncio.wait_for(notice, timeout=20)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.ctx.log.warning("SpringSunDay %s %s 通知未送达（%s），参与操作不会重试",
                                 label, identifier, type(exc).__name__)

    @_tracked(success=lambda result: result is not None)
    async def _click_activity(self, message, data):
        _activity_attempted()
        return await asyncio.wait_for(message.click(data=data), timeout=10)

    async def _participate(self, client, message, chat_id, account_id, activity, kind):
        if activity.callback is None and slash_prefixed(activity.code):
            self.checked(message, kind, "参与口令以斜杠开头，已跳过")
            return
        label = "抽奖" if kind == "lottery" else "红包"
        enabled_key = "lottery_enabled" if kind == "lottery" else "redpack_enabled"
        parser = parse_lottery if kind == "lottery" else parse_redpack
        identifier_key = "lottery_id" if kind == "lottery" else "redpack_id"
        identifier = getattr(activity, identifier_key)
        delay = lottery_delay(self.ctx.config)
        key = f"{kind}:{account_id}:{chat_id}:{identifier}"
        if not await self.journal.reserve(
            key, unique_message=True, kind=kind, chat_id=chat_id, message_id=message.id, account_id=account_id,
            **{identifier_key: identifier}, detail=f"已登记，等待{label}参与",
        ):
            self.show_action(key)
            if key not in self.journal.items:
                for recorded_key, row in self.journal.items.items():
                    if (row.get("kind"), row.get("account_id"), row.get("chat_id"), row.get("message_id")) == (
                        kind, account_id, chat_id, message.id,
                    ):
                        self.show_action(recorded_key)
                        break
            return
        try:
            await asyncio.sleep(delay)
            snapshot = self.current.get((account_id, chat_id, message.id))
            if self.closed or snapshot is None:
                await self._finish(key, "skipped", "插件已停用或消息快照失效，本次未操作")
                return
            latest = await self._latest(client, message, chat_id)
            current = parser(latest)
            if (self.closed or not _enabled(self.ctx.config.get(enabled_key, False))
                    or not self.trusted(latest, chat_id) or current != activity):
                await self._finish(key, "skipped", f"{label}状态或参与方式已变化，或功能已关闭，本次未操作")
                return
            if not _fresh(latest, 72 * 3600):
                await self._finish(key, "skipped", f"{label}消息发布超过 72 小时，本次未操作")
                return
            observed = self.current.get((account_id, chat_id, message.id))
            if (self.closed or not _enabled(self.ctx.config.get(enabled_key, False))
                    or not self.trusted(observed, chat_id) or _partial(observed) or parser(observed) != activity):
                await self._finish(key, "skipped", f"复核期间{label}状态或设置已变化，本次未操作")
                return
            selected = activity
            if activity.challenge is not None:
                try:
                    selected = await resolve_choice(self.ctx, client, latest, activity.challenge)
                    if (selected not in activity.challenge.options
                            or selected.callback is None and not _safe_code(selected.code)):
                        raise ChoiceError("选项结果无法安全核实，本次未参与")
                except ChoiceError as exc:
                    await self._finish(key, "skipped", str(exc), choice_skipped=True)
                    self.ctx.log.warning("SpringSunDay %s %s：%s", label, identifier, str(exc))
                    await self._notify_activity(key)
                    return
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    await self._finish(key, "skipped", "题目识别异常，本次未参与", choice_skipped=True)
                    self.ctx.log.warning("SpringSunDay %s %s 识别异常（%s），未操作或重试",
                                         label, identifier, type(exc).__name__)
                    await self._notify_activity(key)
                    return
                if self.closed or not _enabled(self.ctx.config.get(enabled_key, False)):
                    await self._finish(key, "skipped", f"识别期间{label}功能已关闭，本次未操作",
                                       choice_skipped=True)
                    await self._notify_activity(key)
                    return
                # 识别期间图文和选项可能更新；再次核对原挑战，不把模型输出当成新卡片。
                latest = await self._latest(client, message, chat_id)
                observed = self.current.get((account_id, chat_id, message.id))
                if (self.closed or not _enabled(self.ctx.config.get(enabled_key, False))
                        or not self.trusted(latest, chat_id) or parser(latest) != activity
                        or not _fresh(latest, 72 * 3600)
                        or not self.trusted(observed, chat_id) or _partial(observed)
                        or parser(observed) != activity):
                    await self._finish(key, "skipped", f"识别期间{label}题目、选项或设置已变化，本次未操作",
                                       choice_skipped=True)
                    await self._notify_activity(key)
                    return
            if selected.callback is not None:
                result = await self._click_activity(latest, selected.callback)
                if result is None:
                    await self._finish(key, "uncertain", f"{label}按钮未返回结果；请核对官方回执，不自动重试")
                else:
                    action_label = "参与" if kind == "lottery" else "领取"
                    await self._finish(key, "clicked", f"{label}{action_label}按钮已点击；不代表中奖或到账，以官方回执为准")
            else:
                # 发送原始口令；不加零宽字符、不附格式，不执行引用中的 /red 或 +转账命令。
                sent = await asyncio.wait_for(client.send_message(chat_id, selected.code, parse_mode=None), timeout=20)
                if not _id(getattr(sent, "id", None)):
                    await self._finish(key, "uncertain", f"{label}口令发送回执不明确；请到群内核对，不自动补发")
                else:
                    await self._finish(key, "sent", f"{label}参与口令已发送；是否参与或领取成功以官方回执为准",
                                       sent_message_id=sent.id)
            self.ctx.log.info("SpringSunDay %s %s：%s（群 %s）", label, identifier,
                              self.journal.items[key]["detail"], chat_id)
        except asyncio.CancelledError:
            # 发送可能已经到达 Telegram，持久占位保持不重试。
            raise
        except Exception as exc:
            await self._finish(key, "uncertain", f"{label}参与异常，结果未确认；请到群内核对，不自动补发或点击")
            self.ctx.log.warning("SpringSunDay %s %s 参与异常（%s），未重试", label, identifier, type(exc).__name__)
        await self._notify_activity(key)

    async def _request(self, client, message, chat_id, account_id):
        if not _local_reply(message, chat_id):
            return None
        reply_id = _id(getattr(message, "reply_to_msg_id", None))
        if reply_id is None:
            return None
        command = await asyncio.wait_for(message.get_reply_message(), timeout=10)
        if command is None or getattr(command, "id", None) != reply_id:
            self.checked(message, "transfer", "无法读取原转账请求")
            return None
        if getattr(command, "sender_id", None) != account_id:
            return None
        if (getattr(command, "chat_id", None) != chat_id
                or getattr(command, "fwd_from", None)
                or not _fresh(command, 30 * 60) or not _fresh(message, 30 * 60)):
            self.checked(message, "transfer", "请求已过期、来自转发或群号不符")
            return None
        bounds = transfer_request(command)
        if bounds is None:
            self.checked(message, "transfer", "原消息不是有效的转账指令")
            return None
        if not _local_reply(command, chat_id):
            self.checked(message, "transfer", "转账请求引用了其他会话")
            return None
        target_id = _id(getattr(command, "reply_to_msg_id", None))
        if target_id is None or target_id >= command.id or command.id >= message.id:
            self.checked(message, "transfer", "原请求没有明确回复收款人")
            return None
        target = await asyncio.wait_for(command.get_reply_message(), timeout=10)
        recipient = _id(getattr(target, "sender_id", None))
        if (target is None or getattr(target, "id", None) != target_id
                or getattr(target, "chat_id", None) != chat_id
                or recipient is None or recipient == account_id):
            self.checked(message, "transfer", "无法核实原请求的收款人")
            return None
        amount = confirmation_amount(message)
        if amount is None and (getattr(message, "rich_message", None) is not None
                               or any(label in raw_text(message) for label in ("转出金额", "预计税费", "预计到账"))):
            self.checked(message, "transfer", "未识别到唯一的转出金额")
            return None
        # 随机金额必须有官方实际额；固定金额兼容旧版只展示确认按钮的提示。
        if amount is None and bounds[0] != bounds[1]:
            self.checked(message, "transfer", "随机转账缺少实际金额")
            return None
        if amount is not None and not bounds[0] <= amount <= bounds[1]:
            self.checked(message, "transfer", "金额与原转账请求不符")
            return None
        return command.id, str(amount if amount is not None else bounds[0]), recipient

    async def _missing_button(self, message, account_id):
        if not getattr(message, "reply_to_msg_id", None):
            return
        command = await asyncio.wait_for(message.get_reply_message(), timeout=10)
        if (getattr(command, "sender_id", None) == account_id
                and getattr(command, "chat_id", None) == message.chat_id and transfer_request(command)):
            self.checked(message, "transfer", "未找到当前模式对应的唯一确认按钮")
            self.ctx.log.warning("SSD 本人转账未找到可用确认按钮（消息 %s，模式=%s，富文本=%s，按钮行数=%s）",
                                 message.id, self.mode(), bool(getattr(message, "rich_message", None)),
                                 len(keyboard(message)))

    @_tracked(success=lambda result: result is not None)
    async def _click_confirmation(self, message, **kwargs):
        _activity_attempted()
        return await asyncio.wait_for(message.click(**kwargs), timeout=10)

    async def confirm(self, client, message, chat_id, account_id):
        mode = self.mode()
        revision = _confirmation_revision(message)
        position = confirmation_button(message, mode)
        if position is None:
            await self._missing_button(message, account_id)
            return
        request = await self._request(client, message, chat_id, account_id)
        if request is None:
            check = self.last_check.get("transfer")
            if check and check["message_id"] == message.id:
                self.ctx.log.warning("SSD 未点击确认（消息 %s），%s", message.id, check["detail"])
            return
        command_id, amount, recipient = request
        self.checked(message, "transfer", "已核实本人请求，确认情况见执行记录")
        key = f"transfer:{account_id}:{chat_id}:{command_id}"
        if not await self.journal.reserve(
            key, kind="transfer", chat_id=chat_id, message_id=message.id,
            command_id=command_id, recipient_id=recipient, amount=amount,
            detail="已核实本人转账请求，等待点击确认",
        ):
            self.show_action(key)
            return
        try:
            await asyncio.sleep(_delay(self.ctx.config.get("confirm_delay_seconds", 0.5), 0.5, 10))
            snapshot = self.current.get((account_id, chat_id, message.id))
            if self.closed or snapshot is None:
                await self._finish(key, "skipped", "插件已停用或消息快照失效，本次未点击")
                return
            latest = await self._latest(client, message, chat_id)
            if (self.closed or latest is None or self.mode() != mode or not self.trusted(latest, chat_id)
                    or not confirmation_pending(latest)
                    or confirmation_button(latest, mode) != position
                    or _confirmation_revision(latest) != revision
                    or await self._request(client, latest, chat_id, account_id) != request):
                await self._finish(key, "skipped", "确认状态、金额或设置已变化，本次未点击")
                return
            observed = self.current.get((account_id, chat_id, message.id))
            if (self.closed or self.mode() != mode or not self.trusted(observed, chat_id)
                    or _partial(observed) or _confirmation_revision(observed) != revision
                    or _confirmation_revision(latest) != revision):
                await self._finish(key, "skipped", "确认核对期间状态或设置已变化，本次未点击")
                return
            row, col = position
            button = keyboard(latest)[row][col]
            if isinstance(button, RichButton):
                data = callback_data(button)
                if data is None:
                    await self._finish(key, "skipped", "富文本确认按钮失效，本次未点击")
                    return
                result = await self._click_confirmation(latest, data=data)
            else:
                result = await self._click_confirmation(latest, i=row, j=col)
            if result is None:
                await self._finish(key, "uncertain", "确认按钮未返回结果，请核对官方回执，不自动重试")
                self.ctx.log.warning("SSD 确认按钮未返回结果（原请求 %s），未重复点击", command_id)
                return
            await self._finish(key, "clicked", "已点击官方确认按钮；是否转账成功以机器人最终回执为准")
            self.ctx.log.info("SSD 已点击转账确认（原请求 %s，金额 %s 茉莉），等待官方回执", command_id, amount)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            await self._finish(key, "uncertain", "转账确认异常，结果未确认；请核对官方回执，不自动重复点击")
            self.ctx.log.warning("SSD 转账确认异常（%s），原请求 %s 未重复点击", type(exc).__name__, command_id)


async def setup(ctx):
    assistant = SSDAssistant(ctx)
    await assistant.journal.initialize()
    ctx.add_cleanup(assistant.stop)

    from ._surfaces import register
    async def dashboard_overview():
        rows = [row for row in assistant.journal.items.values() if isinstance(row, dict)]
        return {"metrics": [{"label": "已提交抽奖参与", "value": sum(row.get("kind") == "lottery" and row.get("status") in ("sent", "clicked") for row in rows), "unit": "次"},
                            {"label": "已提交红包领取", "value": sum(row.get("kind") == "redpack" and row.get("status") in ("sent", "clicked") for row in rows), "unit": "次"},
                            {"label": "已点击转账确认", "value": sum(row.get("kind") == "transfer" and row.get("status") == "clicked" for row in rows), "unit": "次"},
                            {"label": "待核对或失败", "value": sum(row.get("status") in ("prepared", "uncertain", "failed") for row in rows), "unit": "条"}],
                "message": "仅当前主上下文可见的操作记录，不跨账号汇总；无记录时不代表其他账号没有执行。点击确认不等同于到账。"}
    register(ctx, dashboard_overview, title="SpringSunDay助手状态")

    @ctx.on_edited_message(chats=list(GROUPS))
    @ctx.on_message(incoming=True, chats=list(GROUPS))
    async def on_ssd_message(event):
        await assistant.handle(event)

    @ctx.on_api("/history", methods=["GET"])
    async def history(_request):
        return {"items": assistant.journal.history()}

    @ctx.on_api("/inspect", methods=["POST"])
    async def inspect_recent(_request):
        return await assistant.inspect_recent()

    @ctx.on_api("/status", methods=["GET"])
    async def status(_request):
        return {"lottery_enabled": _enabled(ctx.config.get("lottery_enabled", False)),
                "redpack_enabled": _enabled(ctx.config.get("redpack_enabled", False)),
                "notify_enabled": _enabled(ctx.config.get("notify_enabled", True)),
                "ssd_click_mode": assistant.mode(), "bot_id": BOT_ID, "groups": list(GROUPS),
                "history_count": len(assistant.journal.items),
                "received": assistant.received, "last_check": assistant.last_check}

    ctx.log.info("SpringSunDay 助手已加载，抽奖=%s，红包=%s，转账确认=%s，通知=%s",
                 _enabled(ctx.config.get("lottery_enabled", False)),
                 _enabled(ctx.config.get("redpack_enabled", False)), assistant.mode(),
                 _enabled(ctx.config.get("notify_enabled", True)))


async def teardown(ctx):
    ctx.log.info("SpringSunDay 助手已停用")

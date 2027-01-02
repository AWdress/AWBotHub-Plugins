"""Private-user-only Telegram calls made by the guard."""
import time
from datetime import datetime, timezone

from telethon import functions, types
from ..._activity_stats import operation
from .rules import flagged, history, official
from .state import display, trim

ACTIONS = {"record": "仅记录", "read": "已读", "mute": "静音", "archive": "静音归档",
           "delete": "删除消息", "clear": "删除会话", "block": "拉黑", "block_clear": "拉黑并删除会话"}


def account_id(client):
    return getattr(client, "_self_id", None) or getattr(getattr(client, "me", None), "id", None)


def find_client(ctx, uid):
    return next((c for c in ctx.users if account_id(c) == uid), None)


async def identity(client, pid, sender=None):
    if not isinstance(sender, types.User) or sender.min:
        sender = await client.get_entity(int(pid))
    if (not isinstance(sender, types.User) or str(sender.id) != pid
            or sender.min or sender.deleted):
        raise ValueError("无法确认用户身份")
    return sender


async def exempt(account, client, user, current, command):
    """返回放行原因和是否首次来信。截断的历史不能证明对方是陌生人。"""
    pid = str(user.id)
    trust = account.cfg["trust"]
    if official(user) or account.allowed(pid):
        return "官方账号或放行名单", False
    if "contacts" in trust and (user.contact or user.mutual_contact):
        return "联系人", False
    if not flagged(user):
        for key, matches, reason in (("bots", user.bot, "机器人"), ("verified", user.verified, "认证账号"),
                                     ("premium", user.premium, "Premium 会员")):
            if key in trust and matches:
                return reason, False
    if account.trusted.get(pid, 0) > time.monotonic():
        return "已有信任记录", False
    first = False
    if {"mutual", "initiated"} & trust or "media" in account.cfg["rules"]:
        messages = await client.get_messages(user, limit=101)
        mutual, initiated, truncated = history(messages, current, account.data["auto"], command)
        if (("mutual" in trust and mutual) or ("initiated" in trust and initiated)
                or (truncated and {"mutual", "initiated"} & trust)):
            account.trusted[pid] = time.monotonic() + 3600
            trim(account.trusted, 2048)
            return "历史往来或历史不完整", False
        first = not any(m.id < current and not getattr(m, "action", None) for m in messages)
    if "common" in trust:
        common = await client(functions.messages.GetCommonChatsRequest(user, max_id=0, limit=1))
        if common.chats:
            return "共同群组", False
    return "", first


async def block(account, client, user, enable):
    request = functions.contacts.BlockRequest if enable else functions.contacts.UnblockRequest
    peer = await client.get_input_entity(user)
    if not await operation(account.ctx, lambda: client(request(peer))):
        raise RuntimeError("拉黑状态未确认")
    pid = str(user.id)
    if enable:
        account.data["blocked"][pid] = dict(name=display(user), kind="已拉黑")
        account.data["allow"].pop(pid, None)
        account.trusted.pop(pid, None)
    else:
        account.data["blocked"].pop(pid, None)


async def apply_action(account, client, user, mid, action):
    if official(user) or user.id == account.uid or mid <= 0:
        raise ValueError("受保护会话")
    if action not in ACTIONS or action == "record":
        return
    peer = await client.get_input_entity(user)
    ctx = account.ctx
    if action in {"block", "block_clear"}:
        await block(account, client, user, True)
    if action in {"mute", "archive"}:
        settings = types.InputPeerNotifySettings(mute_until=datetime.fromtimestamp(2147483647, timezone.utc))
        request = functions.account.UpdateNotifySettingsRequest(types.InputNotifyPeer(peer), settings)
        if not await operation(ctx, lambda: client(request)):
            raise RuntimeError("静音未确认")
        if action == "archive":
            if not await operation(ctx, lambda: client.edit_folder(peer, 1), success=bool):
                raise RuntimeError("归档未确认")
    if action == "read":
        if not await operation(ctx, lambda: client.send_read_acknowledge(peer, max_id=mid), success=bool):
            raise RuntimeError("已读未确认")
    if action == "delete":
        if not await client.delete_messages(peer, [mid], revoke=False):
            raise RuntimeError("消息删除未确认")
    if action in {"clear", "block_clear"}:
        # 仅删除本账号侧、截至触发消息的历史，不影响并发新消息或对方历史。
        request = functions.messages.DeleteHistoryRequest(peer, max_id=mid, revoke=False)
        for _ in range(20):
            result = await operation(ctx, lambda: client(request), success=bool)
            if not result.offset:
                return
        raise RuntimeError("会话清理未完成")

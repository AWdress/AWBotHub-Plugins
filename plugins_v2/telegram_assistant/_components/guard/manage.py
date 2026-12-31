import re
import time

from telethon import types

from ..._activity_stats import operation
from ..._command_runtime import CommandTasks
from .engine import pause
from .rules import SERVICE_IDS, official
from .state import day, display
from .telegram import account_id, block, find_client, identity

VERBS = {"放行": "allow", "取消放行": "remove", "拉黑": "block", "解黑": "unblock"}
DONE = {"allow": "已放行", "remove": "已移出白名单", "block": "已拉黑",
        "unblock": "已解除拉黑", "restore": "已移出归档", "forget": "已删除记录"}


def report(account, date):
    s = account.stats(date)
    return (f"私聊防护 · {date} · {account.uid}\n"
            f"陌生人 {s['visitors']} 人 · 正常放行 {s['normal']} 人\n"
            f"拦截 {s['intercept']} 人 · 拉黑 {s['block']} 人 · 归档 {s['archive']} 人\n"
            f"验证通过 {s['passed']} 人 · 失败或超时 {s['failed']} 人\n"
            f"当前待验证 {s['pending']} 人 · 累计拦截 {s['total']} 次")


async def change(guard, account, action, pid, user=None):
    if action not in DONE or not re.fullmatch(r"[1-9]\d{0,17}", pid):
        raise ValueError("参数错误")
    if int(pid) in SERVICE_IDS or int(pid) == account.uid:
        raise ValueError("系统会话")
    key = (account.uid, pid)
    if key in guard.busy:
        raise RuntimeError("正在处理此会话")
    guard.busy.add(key)
    try:
        client = find_client(guard.ctx, account.uid)
        if not client:
            raise ValueError("账号不在线")
        if action == "remove":
            account.data["allow"].pop(pid, None)
            account.trusted.pop(pid, None)
        elif action == "allow":
            if pid in account.data["blocked"]:
                raise ValueError("请先解除拉黑")
            account.allow(pid, display(user) if user else pid)
        else:
            if account.pause_until > time.time():
                raise RuntimeError("限频中")
            user = await identity(client, pid, user)
            if official(user):
                raise ValueError("官方账号")
            if action in {"block", "unblock"}:
                await block(account, client, user, action == "block")
            elif action == "restore":
                if not await operation(guard.ctx, lambda: client.edit_folder(user, 0), success=bool):
                    raise RuntimeError("移出归档未确认")
            else:
                raise ValueError("无效操作")
        if action in {"allow", "block"} and pid in account.data["pending"]:
            await guard.finish_prompt(account, client, pid)
        else:
            await account.save()
        return DONE[action]
    finally:
        guard.busy.discard(key)


async def batch_allow(guard, account, body):
    entries = list(dict.fromkeys(filter(None, re.split(r"[\s,，;；]+", str(body)[:2001]))))
    if not entries or len(entries) > 50 or len(str(body)) > 2000:
        return {"ok": False, "message": "每批请输入 1 至 50 个用户"}
    client = find_client(guard.ctx, account.uid)
    if not client:
        return {"ok": False, "message": "账号暂不可用"}
    success = 0
    for entry in entries:
        user = None
        try:
            if re.fullmatch(r"@[a-zA-Z0-9_]{3,32}", entry):
                if account.pause_until > time.time():
                    break
                user = await client.get_entity(entry)
                if not isinstance(user, types.User) or user.deleted:
                    continue
                entry = str(user.id)
            await change(guard, account, "allow", entry, user)
            success += 1
        except (ValueError, RuntimeError):
            continue
        except Exception as exc:
            pause(account, exc)
            break
    return {"ok": success == len(entries), "message": f"已放行 {success}/{len(entries)}，仅支持用户 ID 和 @用户名"}


def register_admin(guard):
    ctx = guard.ctx

    @ctx.on_api("/guard", methods=["GET"])
    async def view(req):
        query = req.query or {}
        accounts = {str(uid): a for uid, a in guard.accounts.items() if find_client(ctx, uid) is not None}
        uid = str(query.get("account") or next(iter(accounts), ""))
        if uid not in accounts:
            return {"ok": False, "message": "所选账号不在线", "accounts": list(accounts)}
        return dict(accounts=list(accounts), account=uid, **accounts[uid].view(query))

    @ctx.on_api("/guard", methods=["POST"])
    async def manage(req):
        body = req.json if isinstance(req.json, dict) else {}
        uid = str(body.get("account", ""))
        account = guard.accounts.get(int(uid)) if re.fullmatch(r"[1-9]\d{0,17}", uid) else None
        if not account or not find_client(ctx, account.uid):
            return {"ok": False, "message": "账号不在当前范围"}
        action = str(body.get("action", ""))
        pid = str(body.get("peer", ""))
        try:
            if action == "batch":
                return await batch_allow(guard, account, body.get("users", ""))
            if action == "forget":
                entry = next((r for r in account.data["records"]
                              if r["id"] == body.get("id") and r["peer"] == pid), None)
                if entry:
                    account.data["records"].remove(entry)
                    await account.save()
                return {"ok": True, "message": DONE[action]}
            name = next((r["name"] for r in reversed(account.data["records"]) if r["peer"] == pid), pid)
            if action == "allow" and pid in account.data["blocked"]:
                return {"ok": False, "message": "请先解除拉黑"}
            result = await change(guard, account, action, pid)
            if action == "allow" and name != pid:
                account.data["allow"][pid]["name"] = name
                await account.save()
            return {"ok": True, "message": result}
        except Exception as exc:
            pause(account, exc)
            return {"ok": False, "message": "操作未完成，请核对账号、对象或稍后再试"}

    async def dashboard():
        stats = [a.stats() for uid, a in guard.accounts.items() if find_client(ctx, uid)]
        return {"metrics": [{"label": label, "value": sum(s[key] for s in stats), "unit": unit}
                            for key, label, unit in (("actions", "今日拦截", "次"), ("passed", "验证通过", "人"),
                                                     ("pending", "待验证", "人"), ("total", "累计拦截", "次"))]}

    if callable(getattr(getattr(ctx, "dashboard", None), "register", None)):
        ctx.dashboard.register("private_guard", dashboard, title="私聊防护", refresh_interval=120,
                               default_size={"w": 4, "h": 6}, min_size={"w": 3, "h": 5})
    if callable(getattr(getattr(ctx, "pages", None), "register", None)):
        ctx.pages.register("private_guard", title="私聊防护", component="./Overview", icon="shield",
                           description="查看拦截记录，管理账号白名单和黑名单")
    if guard.cfg["daily"]:
        async def daily():
            date = day(-1)
            for account in guard.accounts.values():
                if not find_client(ctx, account.uid) or account.data.get("reported") == date:
                    continue
                await ctx.notify(report(account, date), category="私聊防护", count_activity=False)
                account.data["reported"] = date
                await account.save()
        ctx.schedule_cron("私聊防护日报", daily, hour=0, minute=5)


def register_commands(guard):
    ctx = guard.ctx
    commands = CommandTasks(ctx)

    @ctx.on_message(pattern=guard.command, incoming=False, outgoing=True, interactive=True, priority=100)
    async def guard_command(event):
        match = guard.command.fullmatch(event.raw_text or "")
        uid = account_id(event.client)
        account = guard.accounts.get(uid)
        if (not account or not match or not event.out or event.sender_id != uid
                or getattr(event.message, "fwd_from", None) or getattr(event.message, "via_bot_id", None)
                or getattr(event.message, "via_business_bot_id", None)):
            return
        if event.is_private and str(event.id) in account.data["auto"]:
            return
        if not commands.claim(event, "command:private-guard"):
            return
        verb = match[1]
        client = event.client

        async def feedback(text):
            if guard.active and find_client(ctx, uid) is client:
                await client.send_message("me", text, parse_mode=None, link_preview=False)

        async def work():
            if not guard.active or find_client(ctx, uid) is not client:
                return
            if verb == "防护":
                return await feedback(report(account, day()))
            if verb == "白名单":
                rows = [f"{r['name']} · {pid}" for pid, r in list(account.data["allow"].items())[::-1]
                        if account.allowed(pid)]
                return await feedback(f"私聊防护 · 白名单 {len(rows)} 人\n" + "\n".join(rows[:20]))
            if verb == "拦截记录":
                rows = account.view({"kind": "records", "category": "intercept"})["rows"]
                return await feedback("私聊防护 · 最近拦截\n" + ("\n".join(
                    f"{r['name']} · {r['peer']} · {r['result']}" for r in rows) or "暂无记录"))
            if event.is_private:
                peer = event.chat_id
            elif event.is_group and event.is_reply:
                source = await event.get_reply_message()
                peer = getattr(source, "sender_id", None)
            else:
                peer = None
            if not peer or peer <= 0 or peer == uid or peer in SERVICE_IDS:
                return await feedback("请在对方私聊或回复群内用户的消息时使用")
            try:
                result = await change(guard, account, VERBS[verb], str(peer))
            except Exception as exc:
                pause(account, exc)
                return await feedback("私聊防护操作未完成，请检查对象及名单状态")
            await feedback(f"私聊防护 · {result} · {peer}")

        await commands.submit("command:private-guard", work, name="guard-command", on_failure=feedback)

"""Private message protection for the active Telegram user accounts."""
import re

from .engine import Guard
from .manage import register_admin, register_commands
from .state import Account
from .telegram import account_id


def settings(config, schema):
    cfg = {}
    for key, spec in schema.items():
        if not key.startswith("guard_"):
            continue
        value = config.get(key, spec["default"])
        if type(value) is not type(spec["default"]) or ("enum" in spec and value not in spec["enum"]):
            raise ValueError(f"请检查私聊防护配置：{spec['label']}")
        if "min" in spec and not spec["min"] <= value <= spec["max"]:
            raise ValueError(f"请检查私聊防护范围：{spec['label']}")
        cfg[key[6:]] = value
    for key in ("trust", "rules"):
        choices = {option["value"] for option in schema["guard_" + key]["options"]}
        if any(not isinstance(x, str) or x not in choices for x in cfg[key]):
            raise ValueError("未知的私聊防护选项")
        cfg[key] = set(cfg[key])
    if not 0 < cfg["suspect"] < cfg["ad"] < cfg["risk"]:
        raise ValueError("私聊防护分数须按可疑、广告、高风险依次递增")
    if not re.fullmatch(r"[^\w\s]{1,3}", cfg["prefix"]):
        raise ValueError("私聊防护命令前缀应为 1 至 3 个符号")
    if "{question}" not in cfg["template"] or len(cfg["template"]) > 512 or len(cfg["words"]) > 4000:
        raise ValueError("请检查私聊验证文案、题目占位符和关键词长度")
    return cfg


async def setup(ctx, schema):
    if getattr(getattr(ctx, "_private_guard", None), "active", False):
        return
    cfg = settings(ctx.config, schema)
    pattern = re.compile(r"^" + re.escape(cfg["prefix"]) + r"(放行|取消放行|拉黑|解黑|防护|白名单|拦截记录)\s*\Z")
    guard = Guard(ctx, cfg, pattern)
    verify = cfg["mode"] == "verify" or (cfg["mode"] == "smart" and cfg["verify"])
    for client in ctx.users:
        uid = account_id(client)
        if not uid:
            raise RuntimeError("无法确认当前 Telegram 账号，请连接后重载私聊防护")
        account = Account(ctx, uid, cfg)
        await account.load()
        if not verify and account.data["pending"]:
            account.data["pending"].clear()
            await account.save()
        guard.accounts[uid] = account
    ctx._private_guard = guard
    ctx.add_cleanup(guard.close)
    register_admin(guard)
    register_commands(guard)

    @ctx.on_message(incoming=True, outgoing=False)
    async def guard_incoming(event):
        guard.receive(event)

    @ctx.on_edited_message()
    async def guard_edited(event):
        guard.receive(event, edited=True)

    if verify:
        guard.timer = ctx.create_task(guard.deadlines(), name="private-guard-deadlines")


async def teardown(ctx):
    guard = getattr(ctx, "_private_guard", None)
    if guard:
        guard.close()

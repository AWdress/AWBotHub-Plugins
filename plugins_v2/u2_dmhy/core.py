# =============================================================================
# AWBotHub 插件：U2 送糖（u2_dmhy）
#
# 用 /u2 或 /u2s 命令，带你的 u2.dmhy.org cookie，给指定用户赠送 UCoin。
#   /u2 用户ID 数量 附言            —— 单人赠送
#   /u2s 用户1 用户2 ... 数量 附言  —— 批量赠送（每个间隔约 5 分钟，u2 站限频）
#
# 这是「主动送礼」命令（HTTP 调 u2 站），不是转账监听。cookie 在配置里填。
# =============================================================================

import asyncio
import html
import re
import time
from urllib.parse import urljoin, urlparse

import httpx

from ._poster import send_poster

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "name": "U2送糖",
    "id": "u2_dmhy",
    "version": '2.0.7',
    "requirements": ["httpx>=0.27", "beautifulsoup4>=4.12", "Pillow>=10.0"],
    "author": "AWdress",
    "description": "用 /u2 或 /u2s 带 cookie 给 u2.dmhy.org 用户赠送 UCoin。单人/批量，自带站点限频冷却。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/u2_dmhy.png",
    "changelog": (
        'v2.0.7 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.6 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.5 单条海报图文\n'
        '- 单人和批量送糖的最终结果使用靛蓝海报，保留逐人赠送结果。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.0.4 送糖富文本结果\n'
        '- 单人及批量送糖结果使用原生富文本表格，普通账号自动降级\n'
        '- 保留执行提示、站点限频与冷却；展示异常仅更新原提示，不重复赠送\n'
        '\n'
        'v2.0.3 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.0.2 新增只读仪表盘卡片\n'
        '- 新增只读赠送尝试和冷却卡片，明确尝试时间不等于站点确认成功\n'
        '\n'
        'v2.0.1 修复赠送回执的解析器依赖\n'
        '- HTML 回执改用 Python 内置解析器，无需安装 lxml\n'
        '- 保留赠送、跳转检查和冷却逻辑，不自动重发赠送请求\n'
        '\n'
        'v1.0.7 修复 U2 站内跳转\n'
        '- 正确处理赠送后的 HTTP 302 站内跳转，不再直接判定失败\n'
        '- 识别 Cookie 失效登录页、Cloudflare 验证和异常跨站跳转\n'
        '- 记录跳转目标日志，便于区分正常提交与登录失效\n'
        '\n'
        'v1.0.6 优化配置界面布局\n'
        '- 开关字段统一置顶，采用推荐的栅格布局\n'
        '- 参数字段添加 order 排序，提升扫描性\n'
        '- 符合 AWBotHub 插件开发规范\n'
        '\n'
        'v1.0.5 更新插件 Logo\n'
        '- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示'
    ),
    "scope": "user",
    "default_enabled": False,
    "config_schema": {
        "message_style": {
            "type": "select", "default": "poster", "label": "消息样式",
            "enum": ["poster", "receipt"],
            "options": [{"value": "poster", "label": "典藏海报"}, {"value": "receipt", "label": "简洁票据"}],
            "section": "限频与清理", "order": 29,
            "help": "长名单仅显示前几名和总数。",
        },
        "cookie": {
            "type": "password", "default": "", "label": "u2 Cookie",
            "section": "凭据", "order": 10,
            "help": "浏览器 F12 复制 u2.dmhy.org 的整条 Cookie 头。",
        },
        "u2_command": {
            "type": "string", "default": ".u2", "label": "单人命令", "section": "命令",
            "order": 20,
            "help": "/u2 与 .u2 等价。",
        },
        "u2s_command": {
            "type": "string", "default": ".u2s", "label": "批量命令", "section": "命令",
            "order": 21,
        },
        "cooldown_seconds": {
            "type": "slider", "default": 300, "label": "赠送冷却(秒)",
            "min": 0, "max": 1200, "step": 10, "section": "限频与清理",
            "order": 30,
            "help": "含批量赠送；建议至少 300 秒，减少站点限流。",
        },
        "result_delete": {
            "type": "slider", "default": 90, "label": "结果自动删除(秒)",
            "min": 0, "max": 300, "step": 10, "section": "限频与清理",
            "order": 31,
        },
    },
}

_URL = "https://u2.dmhy.org/mpshop.php"
_KV_LAST = "last_pay_ts"
_REDIRECT_CODES = {301, 302, 303, 307, 308}


def _looks_like_login_page(resp: httpx.Response) -> bool:
    """识别 U2 登录页，避免把跳转后的 200 登录页误报成赠送成功。"""
    path = urlparse(str(resp.url)).path.lower()
    if path.endswith(("/login.php", "/takelogin.php")):
        return True
    text = (resp.text or "").lower()
    return (
        "takelogin.php" in text
        or ('name="username"' in text and 'name="password"' in text)
        or ("name='username'" in text and "name='password'" in text)
    )


async def _follow_u2_redirects(client, resp, headers, log):
    """只跟随 u2.dmhy.org 站内跳转，返回（最终响应, 是否发生跳转, 错误）。"""
    redirected = False
    get_headers = dict(headers)
    get_headers.pop("X-Requested-With", None)
    for _ in range(5):
        if resp.status_code not in _REDIRECT_CODES:
            return resp, redirected, ""
        location = str(resp.headers.get("location", "") or "").strip()
        if not location:
            return resp, redirected, f"HTTP {resp.status_code}（缺少 Location）"
        target = urljoin(str(resp.url), location)
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "u2.dmhy.org":
            return resp, redirected, f"站点返回了不安全的跳转：{target}"
        path = parsed.path.lower()
        log.info("[U2送糖] 跟随站内跳转：HTTP %s -> %s", resp.status_code, target)
        if path.endswith(("/login.php", "/takelogin.php")):
            return resp, True, "Cookie 已失效，站点要求重新登录"
        if path.startswith("/cdn-cgi/"):
            return resp, True, "站点触发了 Cloudflare 安全验证，请更新 Cookie 后重试"
        redirected = True
        resp = await client.get(target, headers=get_headers, follow_redirects=False)
    return resp, redirected, "站点跳转次数过多"


def _bare(cmd: str, default: str) -> str:
    return (cmd or "").lstrip("/.").strip().lower() or default


def _head(text: str) -> str:
    return text.split(maxsplit=1)[0].lstrip("/.").lower() if text else ""


async def _gift(cookie: str, recv_id: str, amount: str, note: str, log, *, activity=None):
    """调 u2 mpshop 送 UCoin（出站自动走平台代理）。返回 (成功, 详情)。"""
    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh",
        "Cookie": cookie,
        "Origin": "https://u2.dmhy.org",
        "Referer": _URL,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
    }
    data = {"event": "1003", "recv": str(recv_id), "amount": str(amount), "message": str(note)}
    attempted, succeeded = False, False
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=20.0)) as client:
            attempted = True
            resp = await client.post(_URL, headers=headers, data=data, follow_redirects=False)
            resp, redirected, redirect_error = await _follow_u2_redirects(
                client, resp, headers, log
            )
        if redirect_error:
            return False, redirect_error
        if resp.status_code != 200:
            return False, f"HTTP {resp.status_code}"
        if _looks_like_login_page(resp):
            return False, "Cookie 已失效，最终响应为登录页"
        succeeded = True
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            h2 = soup.select_one("h2")
            if h2:
                tables = soup.select("table")
                if tables:
                    detail = tables[-1].get_text(strip=True).split("。")[0]
                    return True, f"{h2.get_text(strip=True)} ：\n    {detail}"
                return True, "无提示信息（无表格）"
            if redirected:
                return True, "赠送请求已提交，站点已跳转确认"
            return True, "无提示信息（无 h2）"
        except Exception:  # noqa: BLE001 - 解析失败也算请求成功
            return True, "已提交（响应解析略过）"
    except asyncio.CancelledError:
        attempted = False
        raise
    except Exception as e:  # noqa: BLE001
        log.error("[U2送糖] 请求失败: %r", e)
        return False, f"请求失败：{e}"
    finally:
        if attempted and callable(activity):
            activity(success=succeeded)


def _rich_result(users, amount, note, rows):
    """Escape site/user data for the single poster and its result caption."""
    esc = lambda value: html.escape(str(value), quote=True)
    if len(users) == 1:
        user, ok, detail = rows[0]
        values = [("状态", "已完成" if ok else "未完成"), ("接收用户", user)]
        if ok:
            values.extend([("赠送数量", f"{amount} UCoin"), ("附言", note)])
        else:
            values.append(("失败原因", detail or "未知错误"))
        body = "".join(
            f'<tr><th align="left">{esc(label)}</th><td align="left">{esc(value)}</td></tr>'
            for label, value in values
        )
        return f'<h2>U2 送糖 · {"成功" if ok else "失败"}</h2><table bordered striped>{body}</table>'
    body = ['<tr><th align="left">用户</th><th align="center">状态</th><th align="left">结果</th></tr>']
    for user, ok, detail in rows:
        body.append(
            f'<tr><td align="left">{esc(user)}</td><td align="center">{"已完成" if ok else "未完成"}</td>'
            f'<td align="left">{esc(f"{amount} UCoin" if ok else (detail or "未知错误"))}</td></tr>'
        )
    summary = f"成功 {sum(bool(ok) for _, ok, _ in rows)}/{len(rows)} · 每份 {amount} UCoin"
    return (f'<h2>U2 批量送糖</h2><blockquote>{esc(summary)}</blockquote>'
            f'<table bordered striped>{"".join(body)}</table><blockquote>附言：{esc(note)}</blockquote>')


def _plain_result(users, amount, note, rows):
    line = "─" * 16
    if len(users) == 1:
        user, ok, detail = rows[0]
        if ok:
            return f"U2 送糖 · 成功\n{line}\n用户   {user}\n糖量   {amount} UCoin\n附言   {note}"
        return f"U2 送糖 · 失败\n{line}\n用户   {user}\n原因   {detail or '未知错误'}"
    details = [f"✓ {user}" if ok else f"✗ {user}  {detail or '未知'}" for user, ok, detail in rows]
    success = sum(bool(ok) for _, ok, _ in rows)
    return (f"U2 批量送糖   每份 {amount} UCoin\n附言 {note}\n{line}\n"
            + "\n".join(details) + f"\n{line}\n成功 {success}/{len(rows)}")


def _poster_result(users, amount, note, rows):
    """Describe the recorded response without claiming a verified balance."""
    if len(users) == 1:
        user, ok, detail = rows[0]
        details = [("接收用户", user)]
        details.append(("附言", note) if ok else ("失败原因", detail or "未知错误"))
        return {
            "title": "U2 送糖完成" if ok else "U2 送糖失败",
            "value": str(amount) if ok else "未完成",
            "unit": "UCoin" if ok else "",
            "details": details,
            "theme": "indigo",
        }
    success_count = sum(bool(ok) for _, ok, _ in rows)
    return {
        "title": "U2 批量送糖",
        "value": f"{success_count}/{len(rows)}",
        "unit": "份完成",
        "details": [("每份赠送", f"{amount} UCoin"),
                    ("未完成", f"{len(rows) - success_count} 份"), ("附言", note)],
        "theme": "indigo",
    }


async def _show_result(client, chat_id, status, rich, plain, *, cleanup, delay, log, poster=None, style="poster"):
    """A failed result display must never repeat a completed gift request."""
    def remember(delivery):
        if delivery.id is not None:
            cleanup(delivery, delay)

    try:
        delivered = await send_poster(
            client, chat_id, rich, reply_to=status.id, on_sent=remember, style=style, **(poster or {})
        )
        if not delivered.confirmed:
            raise RuntimeError("Result delivery was not confirmed")
    except asyncio.CancelledError:
        raise
    except Exception as error:  # noqa: BLE001
        log.warning("[U2送糖] 赠送已处理，海报结果未确认（%s）；仅更新原提示，不重发赠送", type(error).__name__)
        try:
            await status.edit(plain, parse_mode=None)
        except asyncio.CancelledError:
            raise
        except Exception as edit_error:  # noqa: BLE001
            log.warning("[U2送糖] 最终结果提示未确认（%s），请到站点核对，勿重复赠送", type(edit_error).__name__)
        else:
            cleanup(status, delay)
        return

    try:
        await status.delete()
    except asyncio.CancelledError:
        raise
    except Exception as error:  # noqa: BLE001
        log.warning("[U2送糖] 结果已发送，执行提示清理失败（%s）", type(error).__name__)
        cleanup(status, delay)



__plugin__["min_platform_version"] = '2.0.5.3'

async def setup(ctx):
    from ._command_runtime import CommandTasks, MemoryBusy, command_pattern
    commands = CommandTasks(ctx)
    gift_busy = MemoryBusy()
    if hasattr(ctx, "dashboard"):
        async def dashboard_results():
            last = await ctx.storage.get(_KV_LAST, 0)
            last = last if type(last) in (int, float) and 0 < last <= time.time() + 86400 else 0
            try:
                cooldown = max(0, min(1200, float(ctx.config.get("cooldown_seconds", 300))))
            except (TypeError, ValueError, OverflowError):
                cooldown = 300
            remaining = max(0, int(cooldown - (time.time() - last))) if last else 0
            return {"metrics": [{"label": "冷却剩余", "value": remaining, "unit": "秒"}], "rows": [{"label": "最近尝试", "value": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(last)) if last else "尚无记录"}], "message": "这里只记录赠送尝试时间，不代表站点已确认成功；查看卡片不会赠送。"}
        ctx.dashboard.register("gift-status", dashboard_results, title="U2 送糖", refresh_interval=60)
    async def _wait_cooldown():
        """按冷却间隔等待到可赠送。"""
        try:
            cd = float(ctx.config.get("cooldown_seconds", 300) or 0)
        except (ValueError, TypeError):
            cd = 300
        if cd <= 0:
            return
        last = float(await ctx.storage.get(_KV_LAST, 0) or 0)
        remaining = cd - (time.time() - last)
        if remaining > 0:
            await asyncio.sleep(remaining)

    async def _mark_pay():
        await ctx.storage.set(_KV_LAST, time.time())

    @ctx.on_message(
        pattern=lambda text: re.match(command_pattern([
            _bare(ctx.config.get("u2_command", ".u2"), "u2"),
            _bare(ctx.config.get("u2s_command", ".u2s"), "u2s"),
        ], bare=True), text or ""),
        outgoing=True, incoming=False, interactive=True, priority=100,
    )
    async def u2_gift(message):
        cfg = dict(ctx.config)
        text = (message.text or "").strip()
        head = _head(text)
        u2 = _bare(cfg.get("u2_command", ".u2"), "u2")
        u2s = _bare(cfg.get("u2s_command", ".u2s"), "u2s")
        is_batch = head == u2s
        if (head not in (u2, u2s) or not getattr(message, "out", True)
                or not commands.claim(message, "command:gift")):
            return

        if not cfg.get("cookie"):
            return await commands.feedback(message, "未配置 u2 Cookie")

        parts = text.split()
        try:
            delete_after = int(cfg.get("result_delete", 90) or 0)
        except (TypeError, ValueError):
            delete_after = 90
        if is_batch:
            # /u2s 用户1 用户2 ... 数量 附言
            if len(parts) <= 3:
                r = await commands.feedback(message, "```\n格式：/u2s user1 user2 ... 数量 附言```")
                return commands.cleanup_later(r, 20)
            users, bonus, note = parts[1:-2], parts[-2], parts[-1]
        else:
            # /u2 用户 数量 附言
            if len(parts) != 4:
                r = await commands.feedback(message, "```\n格式：/u2 用户ID 数量 附言```")
                return commands.cleanup_later(r, 20)
            user, bonus, note = parts[1], parts[2], parts[3]
            users = [user]
        if gift_busy.locked():
            return await commands.feedback(message, "已有 U2 送糖任务正在执行，请稍后重试")
        status = await commands.feedback(message, "```\nU2 糖发射中···```" if is_batch else "```\n幼儿糖发射中···```")
        if status is None:
            return

        async def give():
            if not gift_busy.claim():
                await status.edit("已有 U2 送糖任务正在执行，请稍后重试")
                return
            try:
                rows = []
                for user in users:
                    await _wait_cooldown()
                    ok, detail = await _gift(cfg["cookie"], user, bonus, note, ctx.log,
                                             activity=getattr(ctx, "record_activity", None))
                    await _mark_pay()
                    rows.append((user, ok, detail))
                await _show_result(
                    message.client, message.chat_id, status,
                    _rich_result(users, bonus, note, rows),
                    _plain_result(users, bonus, note, rows),
                    cleanup=commands.cleanup_later, delay=delete_after, log=ctx.log,
                    poster=_poster_result(users, bonus, note, rows),
                    style=ctx.config.get("message_style", "poster"),
                )
            finally:
                gift_busy.release()

        await commands.submit("command:gift", give, name="u2-gift-command", on_failure=status.edit)


async def teardown(ctx):
    commands = getattr(ctx, "_plugin_command_tasks", None)
    if commands is not None:
        commands.close()

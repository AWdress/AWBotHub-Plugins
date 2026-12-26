"""猫站赠粮：使用平台同步 Cookie 向 pterclub.net 用户赠送猫粮。"""

from __future__ import annotations

import asyncio
import html
import re
import time
from decimal import Decimal
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from ._poster import send_poster


__plugin__ = {
    "name": "猫站赠粮",
    "id": "pterclub_bonus",
    "version": '2.0.9',
    "author": "AWdress",
    "description": "使用平台同步的 PTerClub Cookie，通过用户账号命令单人或批量赠送猫粮。",
    "icon": "https://pterclub.net/favicon.ico",
    "changelog": (
        'v2.0.9 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.8 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.7 单条海报图文\n'
        '- 单人和批量赠粮的最终结果使用琥珀海报，保留预计到账和逐人结果。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.0.6 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.0.4 修复缺少 lxml 导致赠粮结果解析失败\n'
        '- 登录检查和赠粮回执改用 Python 内置 HTML 解析器，不再需要 lxml 原生依赖\n'
        '- 保留现有命令、赠送数量、冷却和结果处理，不自动重发赠粮请求\n'
        '\n'
        'v1.0.0 初始版本\n'
        '- 支持 .pm 单人赠粮与 .pms 批量赠粮\n'
        '- Cookie 统一从平台 Cookie 同步读取，不在插件配置中保存\n'
        '- 按猫站规则校验每份 25–50,000 猫粮并显示 10% 税后到账\n'
        '- 支持登录检查、持久化冷却、安全站内跳转和赠送结果解析'
    ),
    "scope": "user",
    "min_platform_version": '2.0.5.3',
    "plugin_api_version": 1,
    "cookie_domains": ["pterclub.net", "*.pterclub.net"],
    "default_enabled": False,
    "resources": {
        "timeout_seconds": 1800,
        "max_concurrency": 2,
        "max_background_tasks": 16,
        "failure_threshold": 5,
        "recovery_seconds": 60,
    },
    "requirements": ["httpx>=0.27", "beautifulsoup4>=4.12", "Pillow>=10.0"],
    "config_schema": {
        "message_style": {
            "type": "select", "default": "poster", "label": "消息样式",
            "enum": ["poster", "receipt"],
            "options": [{"value": "poster", "label": "典藏海报"}, {"value": "receipt", "label": "简洁票据"}],
            "section": "限频与清理", "order": 19,
            "help": "长名单仅显示前几名和总数。",
        },
        "enabled": {
            "type": "boolean", "default": True, "label": "启用赠粮命令",
            "section": "功能开关", "cols": 6, "order": 1,
        },
        "notify_cookie_error": {
            "type": "boolean", "default": True, "label": "Cookie 异常时通知",
            "section": "功能开关", "cols": 6, "order": 2,
        },
        "single_command": {
            "type": "string", "default": ".pm", "label": "单人赠粮命令",
            "help": "格式：.pm 用户名 数量 留言（留言可包含空格）。",
            "section": "命令", "cols": 6, "order": 10,
        },
        "batch_command": {
            "type": "string", "default": ".pms", "label": "批量赠粮命令",
            "help": "格式：.pms 用户1 用户2 ... 数量 留言；批量留言请不要包含空格。",
            "section": "命令", "cols": 6, "order": 11,
        },
        "cooldown_seconds": {
            "type": "slider", "default": 10, "label": "赠送冷却（秒）",
            "min": 0, "max": 600, "step": 5,
            "help": "批量赠送也按此间隔执行。",
            "section": "限频与清理", "cols": 6, "order": 20,
        },
        "result_delete": {
            "type": "slider", "default": 90, "label": "结果自动删除（秒）",
            "min": 10, "max": 600, "step": 10,
            "section": "限频与清理", "cols": 6, "order": 21,
        },
        "test_cookie": {
            "type": "action", "label": "检查平台 Cookie", "action": "test_cookie",
            "section": "检查", "cols": 6, "order": 30,
        },
        "command_help": {
            "type": "info", "default": (
                "单人：.pm 用户名 1000 留言内容\n"
                "批量：.pms 用户1 用户2 1000 留言\n"
                "每份最低 25、最高 50,000；接收者到账 90%。"
            ),
            "label": "命令说明", "section": "检查", "cols": 12, "order": 31,
        },
    },
}



_PAGE_URL = "https://pterclub.net/mybonus.php"
_POST_URL = "https://pterclub.net/mybonus.php?action=exchange"
_DOMAIN = "pterclub.net"
_KV_LAST = "last_gift_ts"
_REDIRECT_CODES = {301, 302, 303, 307, 308}
_gift_lock: asyncio.Lock | None = None


def _bare(value: str, default: str) -> str:
    return (value or "").lstrip("/.").strip().lower() or default


def _head(text: str) -> str:
    return text.split(maxsplit=1)[0].lstrip("/.").lower() if text else ""


def _headers(cookie: str) -> dict[str, str]:
    return {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Content-Type": "application/x-www-form-urlencoded",
        "Cookie": cookie,
        "Origin": "https://pterclub.net",
        "Referer": _PAGE_URL,
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        ),
    }
async def _cookie_header(ctx, *, request_sync: bool = True) -> tuple[str, str]:
    cookies = getattr(ctx, "cookies", None)
    if cookies is None or not callable(getattr(cookies, "header", None)):
        if request_sync:
            try:
                if callable(getattr(cookies, "request_sync", None)):
                    await cookies.request_sync(_DOMAIN)
            except Exception:
                pass
        return "", "平台 Cookie 同步未启用或尚无可用数据"
    try:
        try:
            cookie = await cookies.header(_DOMAIN, path="/mybonus.php")
        except TypeError:
            cookie = await cookies.header(_DOMAIN)
    except Exception as exc:  # noqa: BLE001
        return "", f"读取平台 Cookie 失败：{exc}"
    if cookie:
        return cookie, ""
    if request_sync:
        try:
            await cookies.request_sync(_DOMAIN)
        except Exception:
            pass
    return "", "未找到 pterclub.net Cookie，请登录网站后重新同步"


def _looks_like_login(resp: httpx.Response) -> bool:
    path = urlparse(str(resp.url)).path.lower()
    text = (resp.text or "").lower()
    return path.endswith(("/login.php", "/takelogin.php")) or (
        "takelogin.php" in text
        or ('name="username"' in text and 'name="password"' in text)
        or ("name='username'" in text and "name='password'" in text)
    )


async def _follow_redirects(client, resp, headers, log):
    redirected = False
    get_headers = dict(headers)
    get_headers.pop("Origin", None)
    get_headers.pop("Content-Type", None)
    for _ in range(5):
        if resp.status_code not in _REDIRECT_CODES:
            return resp, redirected, ""
        location = str(resp.headers.get("location", "") or "").strip()
        if not location:
            return resp, redirected, f"HTTP {resp.status_code}（缺少 Location）"
        target = urljoin(str(resp.url), location)
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != _DOMAIN:
            return resp, redirected, f"站点返回了不安全的跳转：{target}"
        path = parsed.path.lower()
        log.info("[猫站赠粮] 跟随站内跳转：HTTP %s -> %s", resp.status_code, target)
        if path.endswith(("/login.php", "/takelogin.php")):
            return resp, True, "Cookie 已失效，站点要求重新登录"
        if path.startswith("/cdn-cgi/"):
            return resp, True, "站点触发了 Cloudflare 安全验证，请重新同步 Cookie"
        redirected = True
        resp = await client.get(target, headers=get_headers, follow_redirects=False)
    return resp, redirected, "站点跳转次数过多"


def _feedback(resp: httpx.Response, *, redirected: bool) -> tuple[bool, str]:
    if resp.status_code != 200:
        return False, f"HTTP {resp.status_code}"
    if _looks_like_login(resp):
        return False, "Cookie 已失效，最终响应为登录页"
    page_lower = (resp.text or "").lower()
    if any(marker in page_lower for marker in (
        "cf-chl-", "challenge-platform", "cloudflare ray id", "checking your browser"
    )):
        return False, "站点触发了 Cloudflare 安全验证，请重新同步 Cookie"

    soup = BeautifulSoup(resp.text or "", "html.parser")
    tips = soup.select_one(".tips")
    detail = " ".join(tips.get_text(" ", strip=True).split()) if tips else ""
    error_markers = (
        "错误", "對不起", "对不起", "不存在", "不足", "失败", "失敗",
        "不能", "至少", "至多", "最多", "不允许", "不允許",
    )
    success_markers = ("成功", "赠送完成", "贈送完成", "已经赠送", "已經贈送")
    if detail and any(marker in detail for marker in error_markers):
        detail = re.sub(r"\s*点击回到.*$", "", detail).strip()
        return False, detail or "站点拒绝了赠送请求"
    if detail and any(marker in detail for marker in success_markers):
        return True, detail
    if "错误" in (resp.text or "") or "錯誤" in (resp.text or ""):
        return False, detail or "站点返回错误，请登录网页核对"
    if redirected:
        return True, detail or "赠送请求已提交，站点已跳转确认"
    # 猫站现有自定义赠粮脚本也以响应中不含“错误”作为成功依据。
    return True, detail or "赠粮完成"


async def _check_login(ctx) -> tuple[bool, str]:
    cookie, error = await _cookie_header(ctx)
    if error:
        return False, error
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=15.0)) as client:
            resp = await client.get(_PAGE_URL, headers=_headers(cookie), follow_redirects=False)
            resp, _, redirect_error = await _follow_redirects(client, resp, _headers(cookie), ctx.log)
        if redirect_error:
            return False, redirect_error
        if resp.status_code != 200:
            return False, f"网站返回 HTTP {resp.status_code}"
        if _looks_like_login(resp):
            return False, "Cookie 已失效，网站返回登录页"
        soup = BeautifulSoup(resp.text or "", "html.parser")
        option = soup.find("input", attrs={"name": "option", "value": "13"})
        gift = soup.find(attrs={"name": "bonusgift"})
        username = soup.find(attrs={"name": "username"})
        if not ((option or gift) and username):
            return False, "登录成功，但未找到赠猫粮表单，网站页面可能已更新"
        title = soup.title.get_text(" ", strip=True) if soup.title else "PTerClub"
        return True, f"Cookie 有效，已识别赠猫粮页面：{title}"
    except Exception as exc:  # noqa: BLE001
        return False, f"访问猫站失败：{exc}"


async def _gift(ctx, username: str, amount: int, note: str) -> tuple[bool, str]:
    cookie, error = await _cookie_header(ctx)
    if error:
        return False, error
    data = {
        "option": "13",
        "username": username,
        "bonusgift": str(amount),
        "message": note,
        "submit": "赠送",
    }
    attempted, succeeded = False, False
    try:
        headers = _headers(cookie)
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=20.0)) as client:
            attempted = True
            resp = await client.post(
                _POST_URL, headers=headers, data=data, follow_redirects=False
            )
            resp, redirected, redirect_error = await _follow_redirects(
                client, resp, headers, ctx.log
            )
        if redirect_error:
            return False, redirect_error
        outcome = _feedback(resp, redirected=redirected)
        succeeded = outcome[0]
        return outcome
    except asyncio.CancelledError:
        attempted = False
        raise
    except Exception as exc:  # noqa: BLE001
        ctx.log.error("[猫站赠粮] 请求失败：%r", exc)
        return False, f"请求失败：{exc}"
    finally:
        if attempted and callable(getattr(ctx, "record_activity", None)):
            ctx.record_activity(success=succeeded)


def _amount(value: str) -> int | None:
    try:
        amount = int(value)
    except (TypeError, ValueError):
        return None
    return amount if 25 <= amount <= 50_000 else None


def _estimated_received(amount: int) -> Decimal:
    return Decimal(amount) * Decimal("0.9")


def _rich_result(users: list[str], amount: int, note: str,
                 rows: list[tuple[str, bool, str]]) -> str:
    esc = lambda value: html.escape(str(value), quote=True)
    if len(users) == 1:
        username, ok, detail = rows[0]
        values = [("状态", "✅ 已完成" if ok else "❌ 未送达"), ("接收用户", username)]
        if ok:
            values.extend([
                ("赠送数量", f"{amount:,} 猫粮"),
                ("预计到账", f"{_estimated_received(amount):,} 猫粮"),
                ("留言", note),
            ])
        else:
            values.append(("失败原因", detail or "未知错误"))
        table_rows = "".join(
            f'<tr><th align="left">{esc(label)}</th><td align="left">{esc(value)}</td></tr>'
            for label, value in values
        )
        title = "🐱 猫站赠粮完成" if ok else "⚠️ 猫站赠粮失败"
        return f"<h2>{title}</h2><table bordered striped>{table_rows}</table>"

    success_count = sum(1 for _, ok, _ in rows if ok)
    table_rows = [
        '<tr><th align="center">状态</th><th align="left">用户</th>'
        '<th align="right">赠送</th><th align="left">结果</th></tr>'
    ]
    for username, ok, detail in rows:
        result = f"预计到账 {_estimated_received(amount):,}" if ok else (detail or "未知错误")
        table_rows.append(
            f'<tr><td align="center">{"✅" if ok else "❌"}</td>'
            f'<td align="left">{esc(username)}</td><td align="right">{amount:,}</td>'
            f'<td align="left">{esc(result)}</td></tr>'
        )
    return (
        f"<h2>🐱 猫站批量赠粮</h2>"
        f"<blockquote>成功 {success_count}/{len(rows)} · 每份 {amount:,} 猫粮</blockquote>"
        f'<table bordered striped>{"".join(table_rows)}</table><blockquote>💬 {esc(note)}</blockquote>'
    )


def _plain_result(users: list[str], amount: int, note: str,
                  rows: list[tuple[str, bool, str]]) -> str:
    if len(users) == 1:
        username, ok, detail = rows[0]
        if ok:
            return (
                "🐱 猫站赠粮完成\n\n"
                f"👤 接收用户：{username}\n🎁 赠送数量：{amount:,} 猫粮\n"
                f"💰 预计到账：{_estimated_received(amount):,} 猫粮\n💬 留言：{note}"
            )
        return f"⚠️ 猫站赠粮失败\n\n👤 接收用户：{username}\n❌ 原因：{detail or '未知错误'}"
    success_count = sum(1 for _, ok, _ in rows if ok)
    details = [
        f"{'✅' if ok else '❌'} {username}  "
        f"{'预计到账 ' + format(_estimated_received(amount), ',') if ok else (detail or '未知错误')}"
        for username, ok, detail in rows
    ]
    return (
        f"🐱 猫站批量赠粮\n成功 {success_count}/{len(rows)} · 每份 {amount:,} 猫粮\n"
        f"💬 {note}\n\n" + "\n".join(details)
    )


def _poster_result(users: list[str], amount: int, note: str,
                   rows: list[tuple[str, bool, str]]) -> dict:
    """Keep tax estimates separate from the recorded gift outcome."""
    if len(users) == 1:
        username, ok, detail = rows[0]
        details = [("接收用户", username)]
        if ok:
            details.extend([("预计到账", f"{_estimated_received(amount):,} 猫粮"), ("留言", note)])
        else:
            details.append(("失败原因", detail or "未知错误"))
        return {
            "title": "猫站赠粮完成" if ok else "猫站赠粮失败",
            "value": f"{amount:,}" if ok else "未完成",
            "unit": "猫粮" if ok else "",
            "details": details,
            "theme": "amber",
        }
    success_count = sum(bool(ok) for _, ok, _ in rows)
    return {
        "title": "猫站批量赠粮",
        "value": f"{success_count}/{len(rows)}",
        "unit": "份完成",
        "details": [
            ("每份赠送", f"{amount:,} 猫粮"),
            ("每份预计到账", f"{_estimated_received(amount):,} 猫粮"),
            ("未完成", f"{len(rows) - success_count} 份"),
            ("留言", note),
        ],
        "theme": "amber",
    }


async def _show_result(client, chat_id, status, rich, plain, *, cleanup, delay, log, poster=None, style="poster"):
    """Report completed gifts once; unknown delivery must never trigger a gift retry."""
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
    except Exception as error:  # noqa: BLE001 - gift requests are already completed
        log.warning("[猫站赠粮] 赠送已处理，海报结果未确认（%s）；仅更新原提示，不重发赠送", type(error).__name__)
        try:
            await status.edit(plain, parse_mode=None)
        except asyncio.CancelledError:
            raise
        except Exception as edit_error:  # noqa: BLE001
            log.warning("[猫站赠粮] 最终结果提示未确认（%s），请到站点核对，勿重复赠送", type(edit_error).__name__)
        else:
            cleanup(status, delay)
        return

    try:
        await status.delete()
    except asyncio.CancelledError:
        raise
    except Exception as error:  # noqa: BLE001 - result was already delivered
        log.warning("[猫站赠粮] 结果已发送，执行提示清理失败（%s）", type(error).__name__)
        cleanup(status, delay)


async def setup(ctx):
    global _gift_lock
    from ._command_runtime import CommandTasks, MemoryBusy, command_pattern
    commands = CommandTasks(ctx)
    _gift_lock = gift_busy = MemoryBusy()

    if hasattr(ctx, "dashboard"):
        @ctx.dashboard.register("overview", title="猫站赠粮结果", refresh_interval=120)
        async def dashboard_overview():
            raw = await ctx.storage.get("dashboard_summary", {})
            data = raw if isinstance(raw, dict) else {}
            def count(key):
                value = data.get(key, 0)
                return min(2**53 - 1, max(0, value)) if type(value) is int else 0
            return {
                "metrics": [
                    {"label": "本批成功", "value": count("success"), "unit": "人", "tone": "success"},
                    {"label": "本批失败", "value": count("failed"), "unit": "人", "tone": "warning"},
                ],
                "rows": [{"label": "任务状态", "value": "正在赠粮" if _gift_lock.locked() else "空闲"}],
                "message": "仅显示最近一批完成结果；尚无统计时请先按原方式赠粮。不会检查 Cookie 或发起赠送。",
            }

    async def _wait_cooldown():
        try:
            seconds = max(0.0, float(ctx.config.get("cooldown_seconds", 10) or 0))
        except (TypeError, ValueError):
            seconds = 10
        last = float(await ctx.storage.get(_KV_LAST, 0) or 0)
        remaining = seconds - (time.time() - last)
        if remaining > 0:
            await asyncio.sleep(remaining)

    def _schedule_delete(message, delay: int):
        commands.cleanup_later(message, delay)

    async def _cookie_error_notify(detail: str):
        if ctx.config.get("notify_cookie_error", True) and "Cookie" in detail:
            try:
                await ctx.notify({"Cookie 状态": detail}, level="warning", category="猫站赠粮", count_activity=False)
            except Exception as exc:  # noqa: BLE001
                ctx.log.warning("[猫站赠粮] Cookie 异常通知失败：%r", exc)

    @ctx.action("test_cookie")
    async def test_cookie():
        ok, message = await _check_login(ctx)
        return {"ok": ok, "message": message}

    @ctx.on_message(
        pattern=lambda text: re.match(command_pattern([
            _bare(ctx.config.get("single_command", ".pm"), "pm"),
            _bare(ctx.config.get("batch_command", ".pms"), "pms"),
        ], bare=True), text or ""),
        outgoing=True, incoming=False, interactive=True, priority=100,
    )
    async def gift_command(event):
        client, message = event.client, event.message
        cfg = dict(ctx.config)
        if not cfg.get("enabled", True) or not getattr(event, "out", True):
            return
        text = (message.text or "").strip()
        head = _head(text)
        single = _bare(cfg.get("single_command", ".pm"), "pm")
        batch = _bare(cfg.get("batch_command", ".pms"), "pms")
        if head not in {single, batch} or not commands.claim(event, "command:gift"):
            return

        delete_after = max(10, _safe_int(cfg.get("result_delete"), 90))
        if head == single:
            parts = text.split(maxsplit=3)
            if len(parts) < 4 or _amount(parts[2]) is None:
                edited = await commands.feedback(event,
                    "⚠️ 格式不正确\n\n用法：.pm 用户名 数量 留言\n"
                    "数量需为 25–50,000，例如：.pm Alice 1000 感谢分享"
                )
                _schedule_delete(edited, 20)
                return
            users, amount, note = [parts[1]], _amount(parts[2]) or 0, parts[3].strip()
        else:
            parts = text.split()
            if len(parts) < 4 or _amount(parts[-2]) is None:
                edited = await commands.feedback(event,
                    "⚠️ 格式不正确\n\n用法：.pms 用户1 用户2 ... 数量 留言\n"
                    "数量需为 25–50,000，例如：.pms Alice Bob 1000 感谢"
                )
                _schedule_delete(edited, 20)
                return
            users, amount, note = parts[1:-2], _amount(parts[-2]) or 0, parts[-1]

        if len(users) > 50:
            edited = await commands.feedback(event, "⚠️ 单次批量最多赠送 50 位用户，请拆分后重试。")
            _schedule_delete(edited, 20)
            return
        if not users or not note:
            edited = await commands.feedback(event, "⚠️ 用户名、赠送数量和留言均不能为空。")
            _schedule_delete(edited, 20)
            return
        if gift_busy.locked():
            edited = await commands.feedback(event, "⏳ 已有猫站赠粮任务正在执行，请稍后再试。")
            _schedule_delete(edited, 20)
            return

        status = await commands.feedback(event, "🐱 猫粮正在打包发送，请稍候…")
        if status is None:
            return

        async def give():
            if not gift_busy.claim():
                await status.edit("⏳ 已有猫站赠粮任务正在执行，请稍后再试。")
                _schedule_delete(status, 20)
                return
            try:
                rows: list[tuple[str, bool, str]] = []
                for username in users:
                    await _wait_cooldown()
                    ok, detail = await _gift(ctx, username, amount, note)
                    await ctx.storage.set(_KV_LAST, time.time())
                    ctx.log.info("[猫站赠粮] user=%s amount=%s ok=%s detail=%s", username, amount, ok, detail)
                    rows.append((username, ok, detail))
                    if not ok:
                        await _cookie_error_notify(detail)

                try:
                    await ctx.storage.set("dashboard_summary", {
                        "success": sum(ok for _, ok, _ in rows),
                        "failed": sum(not ok for _, ok, _ in rows),
                    })
                except Exception:
                    ctx.log.warning("[猫站赠粮] 仪表盘结果保存失败，请以本次赠粮回执为准")
                await _show_result(
                    client, event.chat_id, status,
                    _rich_result(users, amount, note, rows),
                    _plain_result(users, amount, note, rows),
                    cleanup=_schedule_delete, delay=delete_after, log=ctx.log,
                    poster=_poster_result(users, amount, note, rows),
                    style=ctx.config.get("message_style", "poster"),
                )
            finally:
                gift_busy.release()

        await commands.submit("command:gift", give, name="pter-gift-command", on_failure=status.edit)


def _safe_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


async def teardown(ctx):
    commands = getattr(ctx, "_plugin_command_tasks", None)
    if commands is not None:
        commands.close()


async def self_check(ctx):
    cookie, error = await _cookie_header(ctx, request_sync=False)
    return {
        "id": "cookie_sync",
        "name": "平台 Cookie 同步",
        "ok": bool(cookie),
        "detail": "已读取 pterclub.net Cookie" if cookie else error,
    }

"""B 站每日综合签到：AWBotHub 原生实现。"""
from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime
from typing import Any, Dict, List

import requests


__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "name": "B站每日综合签到",
    "id": "bilibili_signin",
    "version": '0.1.8',
    "author": "AWdress",
    "description": "使用 B 站 Cookie 完成分享、观看心跳、直播、漫画等每日签到，逐项显示结果和失败原因并推送账号状态。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/bilibili_signin/logo.png",
    "changelog": (
        (
        'v0.1.8 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v0.1.7 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v0.1.6 自动使用同账号的同步登录信息\n'
        '- 每轮优先读取平台已同步的同账号 Cookie，不再一直使用旧手填凭据\n'
        '- 按 DedeUserID 匹配并校验官网实际登录账号，不串号、不混用新旧认证字段\n'
        '- 同步不可用或未匹配时保留手填 Cookie，不覆盖配置、不重复提交分享\n'
        '\n'
        'v0.1.5 修复分享与观看的视频候选隔离\n'
        '- 分享和观看分别选取有效 aid/cid，首个视频缺字段时继续检查后续候选\n'
        '- 分享不再依赖观看的 cid，保留各自视频来源与单次提交保护\n'
        '- 配置和失败详情补充 -403 排查说明，官网拒绝或未完成不记为成功\n'
        '\n'
        'v0.1.4 修复分享签到请求与完成核验\n'
        '- 分享前检查今日任务，已完成不重复提交\n'
        '- 使用视频 aid 与视频页来源提交，失败后只读复核今日状态\n'
        '- 保留账号异常等业务失败，不重试分享且不影响其他签到\n'
        '\n'
        'v0.1.3 新增只读仪表盘卡片\n'
        '- 新增仪表盘签到结果卡片，展示最近成功与未成功账号数量，不包含账号信息\n'
        '\n'
        'v0.1.2 精简签到通知\n'
        '- 通知仅显示失败项目、简短错误码和完成/跳过数量，避免长错误日志撑开表格\n'
        '- 限制通知详情长度，完整原因继续保留在运行日志、最近结果和历史记录中\n'
        '\n'
        'v0.1.1 显示具体失败项目\n'
        '- 通知、立即执行、最近结果和历史逐项显示签到状态、HTTP 状态及业务错误码\n'
        '- 分享、观看、直播和漫画独立处理，单项异常或缺少 bili_jct 不再中断其他项目\n'
        '- 漫读券查询失败仅提示查询异常，不再覆盖已完成的签到结果\n'
        '- 修复历史时间和明细丢失，收紧成功、已签到及活动下线判定\n'
        '\n'
        'v0.1.0 修复 B 站综合签到\n'
        '- 动态视频接口为空时使用公开视频详情兜底，补齐 cid 与观看心跳参数\n'
        '- 直播签到活动下线时标记为跳过，不再导致整轮失败\n'
        '\n'
        'v0.0.9 修复保存后账号列表恢复\n'
        '- 不再对整个账号列表做脱敏，避免平台读取时变成 ******** 导致账号行消失\n'
        '- 每行 Cookie 继续使用 password 字段默认隐藏并支持眼睛查看\n'
        '\n'
        'v0.0.8 修复残留 Cookie 导致保存失败\n'
        '- 兼容清理旧配置中的顶层 Cookie 键，避免平台提示包含未声明配置项\n'
        '- 旧 Cookie 启动时自动转入首个账号并清空隐藏旧字段，界面仍保持逐账号配置\n'
        '\n'
        'v0.0.7 修复原生配置保存\n'
        '- 显式声明使用平台原生 schema 渲染，确保保存按钮绑定标准配置提交流程\n'
        '- 保持逐账号名称与 Cookie 字段及独立显隐功能\n'
        '\n'
        'v0.0.6 修复账号配置界面\n'
        '- 使用平台原生逐账号列表配置，账号名称与 Cookie 分开填写\n'
        '- Cookie 默认隐藏，每个账号独立支持眼睛显示/隐藏、添加与删除\n'
        '\n'
        'v0.0.1 首次发布\n'
        '- 接入分享、观看心跳、直播签到和漫画签到接口\n'
        '- 支持多账号 Cookie、定时 Cron、立即执行、硬币/等级/漫读券信息和富文本通知\n'
        '- 仅依据 B 站接口 code 与明确重复签到提示判断结果'
    )
    ),
    "scope": "standalone",
    "plugin_api_version": 2,
    "render_mode": "schema",
    "tags": ["B站", "每日签到", "Cookie"],
    "default_enabled": False,
    "requirements": ["requests>=2.28"],
    "cookie_domains": ["api.bilibili.com"],
    "resources": {"timeout_seconds": 600, "max_concurrency": 1, "max_background_tasks": 2},
    "config_schema": {
        "enabled": {"type": "boolean", "default": False, "label": "启用自动签到", "section": "功能开关", "order": 1},
        "notify": {"type": "boolean", "default": True, "label": "推送签到结果", "section": "功能开关", "order": 2},
        "accounts": {
            "type": "list", "default": [],
            "label": "B站账号", "item_label": "账号",
            "help": "填写完整 Cookie，需包含 DedeUserID、SESSDATA、bili_jct。",
            "section": "账号", "cols": 12, "order": 10,
            "fields": {
                "name": {"type": "string", "label": "账号名称"},
                "cookie": {"type": "password", "label": "Cookie", "secret": True},
            },
        },
        # 旧版本/误填配置可能残留顶层 cookie；隐藏声明仅用于一次性清理，界面不展示。
        "cookie": {"type": "password", "default": "", "secret": True, "show_if": {"_legacy_cookie_visible": True}, "label": ""},
        "prefer_synced_cookie": {"type": "boolean", "default": True, "label": "自动使用同步的登录信息", "help": "优先使用同账号的同步 Cookie；未匹配时使用手填 Cookie，不覆盖原内容。", "section": "账号", "order": 11},
        "share": {"type": "boolean", "default": True, "label": "每日分享签到", "help": "返回 -403 时，请到官网检查账号与分享功能；本轮不重复提交。", "section": "签到项目", "order": 20},
        "heartbeat": {"type": "boolean", "default": True, "label": "每日观看签到", "section": "签到项目", "order": 21},
        "live": {"type": "boolean", "default": True, "label": "直播签到", "section": "签到项目", "order": 22},
        "manga": {"type": "boolean", "default": True, "label": "漫画签到", "section": "签到项目", "order": 23},
        "delay": {"type": "number", "default": 10, "min": 0, "max": 60, "step": 1, "label": "项目间隔（秒）", "section": "签到设置", "order": 30},
        "cron": {"type": "string", "format": "cron", "default": "10 8 * * *", "label": "签到 Cron", "help": "五段格式：分 时 日 月 星期。", "section": "签到设置", "order": 31},
        "timeout": {"type": "number", "default": 30, "min": 5, "max": 120, "step": 1, "label": "请求超时（秒）", "section": "签到设置", "order": 32},
        "run_now": {"type": "action", "label": "立即签到", "action": "run_now", "section": "操作", "order": 40},
        "last_result": {"type": "info", "default": "尚未运行", "label": "最近结果", "section": "运行状态", "cols": 12, "order": 50},
        "history": {"type": "info", "default": "暂无记录", "label": "最近签到记录", "section": "运行状态", "cols": 12, "order": 51},
    },
}

API = "https://api.bilibili.com"
DAILY_REWARD = f"{API}/x/member/web/exp/reward"
LIVE_SIGN = "https://api.live.bilibili.com/xlive/web-ucenter/v1/sign/DoSign"
MANGA_CLOCKIN = "https://manga.bilibili.com/twirp/activity.v1.Activity/ClockIn"
MANGA_COUPONS = "https://manga.bilibili.com/twirp/user.v1.User/GetCoupons"
_run_lock: asyncio.Lock | None = None
FALLBACK_BVIDS = ("BV1xx411c7mD", "BV1GJ411x7h7", "BV1Q541167Qg")


def _bounded_int(value: Any, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _cron_fields(expression: str) -> Dict[str, str]:
    parts = str(expression or "").strip().split()
    if len(parts) != 5:
        raise ValueError("必须是标准五段 Cron：分 时 日 月 星期")
    return dict(zip(("minute", "hour", "day", "month", "day_of_week"), parts))


def _accounts(raw: Any) -> List[Dict[str, str]]:
    if isinstance(raw, list):
        result = []
        for index, item in enumerate(raw, 1):
            if not isinstance(item, dict):
                continue
            cookie = str(item.get("cookie") or "").strip()
            if cookie:
                result.append({"name": str(item.get("name") or f"账号 {index}").strip(), "cookie": cookie})
        if result:
            return result
    result = []
    for index, line in enumerate(re.split(r"(?:\r?\n|\s+&\s+)", str(raw or "")), 1):
        line = line.strip()
        if not line or line == "********":
            continue
        if "----" in line:
            name, cookie = line.split("----", 1)
        else:
            name, cookie = f"账号 {index}", line
        if cookie.strip():
            result.append({"name": name.strip() or f"账号 {index}", "cookie": cookie.strip()})
    return result


def _json(response: requests.Response) -> dict:
    try:
        data = response.json()
        return data if isinstance(data, dict) else {}
    except (ValueError, json.JSONDecodeError):
        return {}


def _message(body: dict, text: str = "") -> str:
    for key in ("message", "msg", "message_text", "error"):  # B 站不同业务接口字段不完全一致
        if body.get(key):
            return str(body[key]).strip()
    return str(text or "").strip()[:180]


def _already_done(body: dict) -> bool:
    code = body.get("code")
    if "code" in body and (type(code) not in (int, str) or code == ""):
        return False
    if str(code) in {"-101", "-111", "-400", "-403", "-412", "-509"}:
        return False
    message = _message(body).lower()
    if any(word in message for word in ("未登录", "未完成", "未签到", "尚未", "不能", "禁止", "not signed", "not logged")):
        return False
    return any(word in message for word in (
        "已签到", "已经签到", "今日已完成", "今天已完成", "今日已分享", "已经分享", "今日已观看",
        "already signed", "already checked in", "already shared", "already watched",
    ))


def _api_ok(body: dict, text: str = "", allow_duplicate: bool = True, *, http_status: int = 200) -> bool:
    if http_status not in (200, 201):
        return False
    code = body.get("code")
    if type(code) in (int, str) and code in (0, "0"):
        return True
    # Only a structured business receipt can confirm a repeated check-in.
    # An HTML error/login page mentioning "already" is not a receipt.
    return allow_duplicate and _already_done(body)


def _response_detail(response, body: dict) -> str:
    code = body.get("code")
    if _api_ok(body, http_status=response.status_code):
        return "今天已签到" if _already_done(body) else "签到成功"
    hints = {"-101": "未登录或 Cookie 已失效", "-111": "CSRF 校验失败，请重新获取完整 Cookie",
             "-400": "请求参数错误", "-403": "访问权限不足", "-412": "请求被风控拦截，请稍后重试",
             "-509": "请求过于频繁，请稍后重试"}
    message = _message(body) or hints.get(str(code)) or ("缺少明确的业务结果" if body else "接口未返回有效 JSON")
    message = re.sub(r"\s+", " ", message)[:180]
    code_text = f"，code={code}" if "code" in body else "，缺少 code"
    return f"HTTP {response.status_code}{code_text}：{message}"


def _request_error(error: Exception) -> str:
    # Do not echo request headers/cookies or a complete raw response to users.
    if isinstance(error, requests.Timeout):
        return "请求超时，请稍后重试"
    if isinstance(error, requests.ConnectionError):
        return "网络连接失败，请检查服务器网络或代理"
    return f"请求处理失败（{type(error).__name__}）"


def _finish_result(result: dict) -> dict:
    actions = result.get("actions", [])
    failed = [item["项目"] for item in actions if item["状态"] == "失败"]
    result["ok"] = bool(actions) and not failed
    result["message"] = ("部分签到失败：" + "、".join(failed) if failed else
                         "综合签到完成" if actions else "未启用任何签到项目")
    return result


def _result_details(item: dict) -> str:
    lines = []
    for action in item.get("actions", []):
        detail = action.get("详情", "")
        suffix = f"（{detail}）" if detail and detail not in {"签到成功", "今天已签到"} else ""
        lines.append(f"{action['项目']}：{action['状态']}{suffix}")
    if not lines:
        lines.append(str(item.get("message") or "未返回签到结果"))
    for warning in item.get("warnings", []):
        lines.append(f"{warning['项目']}：{warning['详情']}（不影响签到结果）")
    return "；".join(lines)


def _notification_error_suffix(detail: str) -> str:
    code = re.search(r"\bcode\s*=\s*(-?\d{1,6})(?!\d)", detail, re.IGNORECASE)
    if code and int(code[1]) != 0:
        return f"({code[1]})"
    status = re.search(r"\bHTTP\s+([1-5]\d{2})\b", detail, re.IGNORECASE)
    if status and not 200 <= int(status[1]) < 300:
        return f"(HTTP{status[1]})"
    if "超时" in detail or "timeout" in detail.lower():
        return "(超时)"
    if "网络连接失败" in detail:
        return "(网络异常)"
    if "缺少 bili_jct" in detail:
        return "(缺bili_jct)"
    return ""


def _notification_details(item: dict) -> str:
    # Notifications use a bounded summary; logs/history keep _result_details.
    actions = item.get("actions") or []
    parts = []
    if actions:
        labels = {"分享签到": "分享", "观看签到": "观看", "直播签到": "直播", "漫画签到": "漫画"}
        failed = [action for action in actions if action.get("状态") == "失败"]
        for action in failed[:2]:
            label = labels.get(action.get("项目"), "项目")
            parts.append(f"{label}失败{_notification_error_suffix(str(action.get('详情') or ''))}")
        if len(failed) > 2:
            parts.append(f"另{len(failed) - 2}项失败")
        completed = sum(action.get("状态") in {"已完成", "已签到"} for action in actions)
        skipped = sum(action.get("状态") == "跳过" for action in actions)
        counts = []
        if completed:
            counts.append(f"完成{completed}项")
        if skipped:
            counts.append(f"跳过{skipped}项")
        if counts:
            parts.append("，".join(counts))
    else:
        message = str(item.get("message") or "")
        suffix = _notification_error_suffix(message)
        if "未配置" in message and "Cookie" in message:
            parts.append("未配置Cookie")
        elif "已失效" in message or "未登录" in message:
            parts.append("Cookie失效" + suffix)
        elif "未启用" in message:
            parts.append("未启用签到项目")
        elif suffix == "(超时)":
            parts.append("请求超时")
        elif suffix == "(网络异常)":
            parts.append("网络连接失败")
        elif "账号校验失败" in message:
            parts.append("账号校验失败" + suffix)
        else:
            parts.append("签到完成" if item.get("ok") else "签到失败")
    if item.get("warnings"):
        coupon_warning = any(warning.get("项目") == "漫读券查询" for warning in item["warnings"])
        parts.append("漫读券查询失败" if coupon_warning else "附加查询失败")
    summary = "；".join(parts) or "结果待确认"
    return summary if len(summary) <= 48 else summary[:47] + "…"


def _display_result(item: dict) -> str:
    return f"{item.get('name', '账号')} · {item.get('message', '')}\n{_result_details(item)}"


def _cookie_jar(raw: str) -> requests.cookies.RequestsCookieJar:
    jar = requests.cookies.RequestsCookieJar()
    for part in str(raw or "").split(";"):
        if "=" not in part:
            continue
        name, value = part.strip().split("=", 1)
        if name:
            jar.set(name.strip(), value.strip(), domain=".bilibili.com", path="/")
    return jar


def _account_uid(value: Any) -> str | None:
    if type(value) not in (int, str):
        return None
    uid = str(value)
    return uid if re.fullmatch(r"[1-9][0-9]{0,19}", uid) else None


def _cookie_uid(raw: str) -> str | None:
    # 同名但冲突的 UID 不可用于账号关联，也不按昵称或列表顺序猜测。
    values = {part.strip().split("=", 1)[1].strip() for part in str(raw or "").split(";")
              if "=" in part and part.strip().split("=", 1)[0].strip() == "DedeUserID"}
    return _account_uid(next(iter(values))) if len(values) == 1 else None


async def _accounts_with_synced_cookies(ctx, accounts: List[Dict[str, str]]) -> List[Dict[str, str]]:
    resolved = [dict(account) for account in accounts]
    if not ctx.config.get("prefer_synced_cookie", True) or not any(_cookie_uid(a.get("cookie", "")) for a in resolved):
        return resolved
    cookies = getattr(ctx, "cookies", None)
    if not callable(getattr(cookies, "header", None)) or getattr(cookies, "available", True) is False:
        return resolved
    try:
        # 只读取平台按域名/路径/有效期筛选的快照；不读取平台凭据、不自行拉取远程。
        raw = await asyncio.wait_for(cookies.header("api.bilibili.com", path="/"), timeout=10)
    except Exception:
        ctx.log.warning("[B站每日综合签到] 读取平台同步 Cookie 失败，本轮使用手填 Cookie")
        return resolved
    if not isinstance(raw, str) or "\r" in raw or "\n" in raw:
        return resolved
    uid = _cookie_uid(raw)
    fields = {c.name: c.value for c in _cookie_jar(raw)}
    if uid is None or not fields.get("SESSDATA") or not fields.get("bili_jct"):
        return resolved
    matched = 0
    for account in resolved:
        if _cookie_uid(account.get("cookie", "")) == uid:
            account["cookie"] = raw
            account["_expected_uid"] = uid
            matched += 1
    if matched:
        ctx.log.info("[B站每日综合签到] 本轮为 %d 个同账号匹配项使用平台同步 Cookie，不覆盖手填配置", matched)
    return resolved


def _daily_share_completed(session, timeout: int) -> bool | None:
    """只接受官方当天任务的布尔状态；查询失败不推断完成或未完成。"""
    try:
        response = session.get(DAILY_REWARD, headers={
            "Referer": "https://account.bilibili.com/account/home",
            "Origin": "https://account.bilibili.com",
        }, timeout=timeout)
        body = _json(response)
        if not _api_ok(body, allow_duplicate=False, http_status=response.status_code):
            return None
        data = body.get("data")
        state = data.get("share") if isinstance(data, dict) else None
        return state if type(state) is bool else None
    except Exception:
        return None


def _signin_one(account: Dict[str, str], enabled: Dict[str, bool], delay: int, timeout: int, log=None, *, activity=None) -> Dict[str, Any]:
    name = account.get("name") or "默认账号"
    result: Dict[str, Any] = {"name": name, "ok": False, "actions": [], "warnings": []}
    activities: list[bool] = []
    if not any(enabled.get(key) for key in ("share", "heartbeat", "live", "manga")):
        return _finish_result(result)
    session = requests.Session()
    session.cookies.update(_cookie_jar(account.get("cookie", "")))
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Origin": "https://www.bilibili.com",
        "Referer": "https://www.bilibili.com/",
    })
    try:
        nav = session.get(f"{API}/x/web-interface/nav", timeout=timeout)
        nav_body = _json(nav)
        nav_data = nav_body.get("data") if isinstance(nav_body.get("data"), dict) else {}
        if not _api_ok(nav_body, allow_duplicate=False, http_status=nav.status_code):
            return {**result, "message": "账号校验失败：" + _response_detail(nav, nav_body)}
        if nav_data.get("isLogin") is not True:
            return {**result, "message": "Cookie 已失效或 B 站未登录，未取得登录确认"}
        expected_uid = account.get("_expected_uid")
        if expected_uid is not None and (_account_uid(expected_uid) is None or _account_uid(nav_data.get("mid")) != expected_uid):
            return {**result, "message": "同步 Cookie 的实际账号与原账号不一致，未执行任何签到"}
        level_info = nav_data.get("level_info") if isinstance(nav_data.get("level_info"), dict) else {}
        level_exp = nav_data.get("level_exp") if isinstance(nav_data.get("level_exp"), dict) else {}
        result.update({"uid": nav_data.get("mid", "-"), "uname": nav_data.get("uname", name),
                       "level": level_info.get("current_level", "-"), "coin": nav_data.get("money", "-"),
                       "exp": level_exp.get("current_exp", "-")})
        csrf = next((c.value for c in session.cookies if c.name == "bili_jct"), "")

        def record(label: str, status: str, message: str, *, attempted=False):
            if attempted and status not in {"已签到", "跳过"} and callable(activity):
                activities.append(status == "已完成")
            result["actions"].append({"项目": label, "状态": status, "详情": message})
            if log:
                (log.warning if status == "失败" else log.info)(
                    "[B站每日综合签到] [%s] %s：%s（%s）", name, label, status, message)

        def perform(label: str, callback, *, live: bool = False):
            try:
                response = callback()
                body = _json(response)
                message = _message(body)
                live_offline = (live and response.status_code == 200 and type(body.get("code")) in (int, str)
                                and str(body["code"]) not in {"-101", "-111", "-400", "-403", "-412", "-509"} and any(
                    word in message for word in ("签到活动已下线", "签到活动已结束", "签到活动未开放", "签到活动暂未开放"))
                                )
                if live_offline:
                    record(label, "跳过", message)
                elif _api_ok(body, http_status=response.status_code):
                    record(label, "已签到" if _already_done(body) else "已完成", _response_detail(response, body), attempted=True)
                else:
                    record(label, "失败", _response_detail(response, body), attempted=True)
            except Exception as exc:  # One task must not prevent other independent check-ins.
                record(label, "失败", _request_error(exc), attempted=True)
            if delay:
                time.sleep(delay)

        share_completed = _daily_share_completed(session, timeout) if enabled.get("share") else None
        share_pending = bool(enabled.get("share")) and share_completed is not True
        if share_completed is True:
            record("分享签到", "已签到", "B站今日任务已确认分享完成，未重复提交")
        bvid = ""
        share_bvid = ""
        aid = None
        video_error = "Cookie 中缺少 bili_jct，请重新获取完整 Cookie"
        if csrf and (share_pending or enabled.get("heartbeat")):
            matches = []
            video_errors = []
            try:
                dynamic = session.get(f"{API}/x/web-interface/dynamic/region", params={"pn": 1, "ps": 12, "rid": 0}, timeout=timeout)
                if dynamic.status_code == 200:
                    matches = re.findall(r"BV[A-Za-z0-9]{10}", dynamic.text or "")
                else:
                    video_errors.append(_response_detail(dynamic, _json(dynamic)))
            except Exception as exc:
                video_errors.append(_request_error(exc))
            candidates = list(dict.fromkeys(matches + list(FALLBACK_BVIDS)))
            # A broken dynamic endpoint or candidate must not stop the fallback list.
            for candidate in candidates:
                try:
                    view = session.get(f"{API}/x/web-interface/view", params={"bvid": candidate}, timeout=timeout)
                    view_body = _json(view)
                    data = view_body.get("data") if isinstance(view_body.get("data"), dict) else {}
                    cid = data.get("cid")
                    valid_cid = type(cid) in (int, str) and re.fullmatch(r"[0-9]+", str(cid)) and int(cid) > 0
                    if _api_ok(view_body, allow_duplicate=False, http_status=view.status_code):
                        if valid_cid and not bvid:
                            bvid = candidate
                            result["cid"] = int(cid)
                        video_aid = data.get("aid")
                        valid_aid = type(video_aid) in (int, str) and re.fullmatch(r"[0-9]+", str(video_aid)) and int(video_aid) > 0
                        if share_pending and valid_aid and aid is None:
                            aid = int(video_aid)
                            share_bvid = candidate
                        # 分享需要 aid，观看需要 cid；各自保留可用视频，不让另一项缺字段时提前退出。
                        if (not share_pending or aid is not None) and (not enabled.get("heartbeat") or bvid):
                            break
                    video_errors.append(_response_detail(view, view_body) if not _api_ok(
                        view_body, allow_duplicate=False, http_status=view.status_code) else
                        "视频详情缺少有效 aid" if share_pending and aid is None else "视频详情缺少有效 cid")
                except Exception as exc:
                    video_errors.append(_request_error(exc))
            video_error = "未找到可用视频" + ("：" + "；".join(dict.fromkeys(video_errors[-2:])) if video_errors else "")
        if share_pending:
            if share_bvid and aid:
                try:
                    # 使用视频详情返回的 aid 与视频页来源，不制造/替换设备凭据。
                    response = session.post(f"{API}/x/web-interface/share/add", data={
                        "aid": aid, "csrf": csrf, "source": "web_normal",
                    }, headers={"Referer": f"https://www.bilibili.com/video/{share_bvid}/"}, timeout=timeout)
                    body = _json(response)
                    if _api_ok(body, http_status=response.status_code):
                        record("分享签到", "已签到" if _already_done(body) else "已完成", _response_detail(response, body), attempted=True)
                    elif _daily_share_completed(session, timeout) is True:
                        record("分享签到", "已签到", "B站今日任务已确认分享完成；本次请求返回：" + _response_detail(response, body))
                    else:
                        detail = _response_detail(response, body)
                        if str(body.get("code")) == "-403":
                            detail += "；B站拒绝本次分享，请先在官网检查账号提示与分享功能；登录有效不代表分享可用，今日任务未确认完成，不重复提交"
                        record("分享签到", "失败", detail, attempted=True)
                except Exception as exc:
                    if _daily_share_completed(session, timeout) is True:
                        record("分享签到", "已签到", "B站今日任务已确认分享完成；本次请求异常：" + _request_error(exc))
                    else:
                        record("分享签到", "失败", _request_error(exc), attempted=True)
                if delay:
                    time.sleep(delay)
            else:
                record("分享签到", "失败", "视频详情缺少有效 aid，未提交分享" if bvid else video_error)
        if enabled.get("heartbeat"):
            if bvid:
                perform("观看签到", lambda: session.post(f"{API}/x/click-interface/web/heartbeat", data={
                    "bvid": bvid, "cid": result["cid"], "csrf": csrf,
                    "played_time": 2, "realtime": 2, "start_ts": int(time.time()) - 2,
                    "type": 3, "dt": 2, "play_type": 1,
                }, timeout=timeout))
            else:
                record("观看签到", "失败", video_error)
        if enabled.get("live"):
            perform("直播签到", lambda: session.get(LIVE_SIGN, timeout=timeout), live=True)
        if enabled.get("manga"):
            perform("漫画签到", lambda: session.post(MANGA_CLOCKIN, data={"platform": "ios"}, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=timeout))
            try:
                response = session.post(MANGA_COUPONS, json={"notExpired": True, "pageNum": 1, "pageSize": 20, "tabType": 1, "type": 0}, headers={"Content-Type": "application/json; charset=utf-8"}, timeout=timeout)
                body = _json(response)
                data = body.get("data") if isinstance(body.get("data"), dict) else {}
                if not _api_ok(body, allow_duplicate=False, http_status=response.status_code):
                    raise ValueError(_response_detail(response, body))
                result["manga"] = data.get("total_remain_amount", "-")
            except Exception as exc:
                message = str(exc) if isinstance(exc, ValueError) else _request_error(exc)
                result["warnings"].append({"项目": "漫读券查询", "详情": message})
                if log:
                    log.warning("[B站每日综合签到] [%s] 漫读券查询失败，不影响签到结果：%s", name, message)
        return _finish_result(result)
    except requests.RequestException as exc:
        return {**result, "ok": False, "message": "账号校验失败：" + _request_error(exc)}
    except Exception as exc:  # noqa: BLE001
        return {**result, "ok": False, "message": f"账号信息处理失败（{type(exc).__name__}）"}
    finally:
        session.close()
        # Keep reporting outside business exception handlers: a stopped context
        # must not be converted into a second failed operation.
        for success in activities:
            activity(success=success)




async def setup(ctx):
    global _run_lock
    if hasattr(ctx, "dashboard"):
        async def dashboard_results():
            record = await ctx.storage.get("last_result", {})
            record = record if isinstance(record, dict) else {}
            results = [item for item in record.get("results", []) if isinstance(item, dict)] if isinstance(record.get("results"), list) else []
            success = sum(item.get("ok") is True for item in results)
            stamp = record.get("time", "")
            stamp = stamp if isinstance(stamp, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", stamp) else "尚无记录"
            return {"metrics": [{"label": "最近成功", "value": success, "unit": "个", "tone": "success"}, {"label": "最近未成功", "value": len(results) - success, "unit": "个", "tone": "warning"}], "rows": [{"label": "运行状态", "value": "签到中" if _run_lock and _run_lock.locked() else "空闲"}, {"label": "最近记录", "value": stamp}], "message": "仅展示已保存的账号汇总，不包含账号名称和接口错误正文。"}
        ctx.dashboard.register("checkin-results", dashboard_results, title="B站每日签到", refresh_interval=120)
    defaults = {}
    for key, spec in __plugin__["config_schema"].items():
        if "default" not in spec or spec.get("type") == "action":
            continue
        current = ctx.config.get(key)
        if key not in ctx.config or current is None or (isinstance(current, str) and not current.strip()):
            defaults[key] = spec["default"]
    if defaults:
        ctx.update_config(defaults)
    raw_accounts = ctx.config.get("accounts")
    normalized_accounts = _accounts(raw_accounts)
    legacy_cookie = str(ctx.config.get("cookie") or "").strip()
    if legacy_cookie and not normalized_accounts:
        normalized_accounts = [{"name": "账号 1", "cookie": legacy_cookie}]
        ctx.update_config({"accounts": normalized_accounts, "cookie": ""})
        ctx.log.info("[B站每日综合签到] 已将残留顶层 Cookie 转入逐账号列表")
    elif legacy_cookie:
        ctx.update_config({"cookie": ""})
        ctx.log.info("[B站每日综合签到] 已清理残留顶层 Cookie 配置")
    if isinstance(raw_accounts, str) and normalized_accounts and not legacy_cookie:
        ctx.update_config({"accounts": normalized_accounts})
        ctx.log.info("[B站每日综合签到] 已将旧账号 Cookie 文本转换为逐账号列表")
    _run_lock = asyncio.Lock()
    jobs = []

    async def save_results(results: List[Dict[str, Any]], source: str):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        history = await ctx.storage.get("history", [])
        if not isinstance(history, list): history = []
        history.append({"time": stamp, "source": source, "results": results})
        history = history[-100:]
        await ctx.storage.set("history", history)
        await ctx.storage.set("last_result", {"time": stamp, "source": source, "results": results})
        ok_count = sum(bool(item.get("ok")) for item in results)
        history_lines = []
        for run in reversed(history[-10:]):
            if not isinstance(run, dict):
                continue
            saved_results = run.get("results", [])
            if not isinstance(saved_results, list):
                continue
            for item in saved_results:
                if isinstance(item, dict):
                    history_lines.append(f"{run.get('time', '-')} · {_display_result(item)}")
        ctx.update_config({
            "last_result": f"{stamp} · 成功 {ok_count}/{len(results)}\n" + "\n\n".join(_display_result(item) for item in results),
            "history": "\n\n".join(history_lines),
        })

    async def run_once(source: str):
        assert _run_lock is not None
        if _run_lock.locked(): return {"ok": False, "message": "B站签到任务正在运行"}
        async with _run_lock:
            accounts = _accounts(ctx.config.get("accounts"))
            if not accounts:
                result = {"ok": False, "message": "未配置 B 站 Cookie"}
                await save_results([result], source)
                return result
            enabled = {key: bool(ctx.config.get(key, True)) for key in ("share", "heartbeat", "live", "manga")}
            delay = _bounded_int(ctx.config.get("delay"), 10, 0, 60)
            timeout = _bounded_int(ctx.config.get("timeout"), 30, 5, 120)
            ctx.log.info("[B站每日综合签到] 开始执行，来源=%s，账号=%d", source, len(accounts))
            if any(enabled.values()):
                accounts = await _accounts_with_synced_cookies(ctx, accounts)
            results = await asyncio.gather(*(asyncio.to_thread(_signin_one, account, enabled, delay, timeout, ctx.log, activity=getattr(ctx, "record_activity", None)) for account in accounts))
            await save_results(results, source)
            if ctx.config.get("notify", True):
                rows = []
                for item in results:
                    rows.append({"账号": item.get("name", "-"), "状态": "成功" if item.get("ok") else "失败", "等级": item.get("level", "-"), "硬币": item.get("coin", "-"), "漫读券": item.get("manga", "-"), "详情": _notification_details(item)})
                try: await asyncio.wait_for(ctx.notify(rows, category="B站每日综合签到", count_activity=False), timeout=30)
                except Exception as exc: ctx.log.warning("[B站每日综合签到] 通知发送失败：%r", exc)
            ok_count = sum(bool(item.get("ok")) for item in results)
            (ctx.log.info if ok_count == len(results) else ctx.log.warning)("[B站每日综合签到] 完成：成功 %d/%d", ok_count, len(results))
            return {"ok": ok_count == len(results), "results": results,
                    "message": f"成功 {ok_count}/{len(results)}\n" + "\n\n".join(_display_result(item) for item in results)}

    @ctx.action("run_now")
    async def run_now(): return await run_once("手动")

    @ctx.on_api("/run", methods=["POST"])
    async def api_run(request): return await run_once("API")

    @ctx.on_api("/status", methods=["GET"])
    async def api_status(request): return {"running": bool(_run_lock and _run_lock.locked()), "last_result": await ctx.storage.get("last_result", None), "history": await ctx.storage.get("history", [])}

    if ctx.config.get("enabled", False):
        try:
            jobs.append(ctx.schedule_cron("B站每日综合签到·定时", lambda: run_once("定时"), **_cron_fields(ctx.config.get("cron") or "10 8 * * *")))
            ctx.log.info("[B站每日综合签到] 定时任务已启用：%s", ctx.config.get("cron") or "10 8 * * *")
        except ValueError as exc: ctx.log.error("[B站每日综合签到] Cron 配置无效：%s", exc)

    async def cleanup():
        for job in jobs:
            try:
                if hasattr(job, "cancel"): job.cancel()
            except Exception: pass
    ctx.add_cleanup(cleanup)


async def teardown(ctx):
    ctx.log.info("[B站每日综合签到] 插件已停用")

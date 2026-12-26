"""GPT-GOD 自动签到：使用平台托管浏览器完成登录和网页签到。"""

from __future__ import annotations

import asyncio
from datetime import datetime
import re
import time

from ._activity_stats import attempted as _activity_attempted, tracked as _tracked


__plugin__ = {
    "name": "GPT-GOD 自动签到",
    "id": "gptgod_checkin",
    "version": '2.1.7',
    "author": "AWdress",
    "description": "使用平台托管浏览器为多个 GPT-GOD 账号定时自动签到，支持每日时分、Cron、独立会话复用、立即签到和汇总通知，通知附带各账号剩余积分。",
    "changelog": (
        'v2.1.7 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.1.6 适配新版免费积分页\n'
        '- 识别中英文签到控件，处理可选的两步验证引导，遇到身份验证时提示手动完成\n'
        '- 缩短点击等待，修复过期会话清理和签到回执误判\n'
        '\n'
        'v2.1.5 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.1.4 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v2.1.3 新增只读仪表盘卡片\n'
        '- 新增仪表盘签到结果卡片，仅读取本实例已保存汇总，不访问站点或显示账号凭据\n'
        '\n'
        'v2.1.2 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v2.1.1 修复英文界面下积分读取失败\n'
        '- 平台托管浏览器默认 en-US，站点渲染英文界面导致中文正则全部落空\n'
        '- 首选站点接口 /api/user/info 的 data.tokens，与界面语言无关\n'
        '- 兜底按积分卡片结构读取，并补充 Available/Current/Remaining Credits 等英文文案\n'
        '- 本地使用真实账号验证 zh-CN 与 en-US 均可正确读取\n'
        '\n'
        'v2.1.0 恢复剩余积分读取与通知\n'
        '- 签到完成后重新读取各账号“当前可用积分”，并写入签到结果与历史记录\n'
        '- 汇总通知新增“剩余积分”列，未读取到时明确显示未读取\n'
        '- 兼容全角标点与 万/K/W 单位，Docker 下积分卡片拆分节点时定向拼接读取\n'
        '- 积分读取失败不影响签到结果，仅记录日志\n'
        '\n'
        'v2.0.4 恢复多账号列表配置\n'
        '- 恢复逐个添加、删除 GPT-GOD 账号的配置方式\n'
        '- 整个账号列表按敏感字段受控读取，每个密码默认隐藏并可单独显示\n'
        '- 自动将 2.0.3 单行账号配置还原为列表，不丢失已保存账号\n'
        '\n'
        'v2.0.3 适配平台敏感配置规范\n'
        '- 多账号凭据整体脱敏，避免嵌套列表密码经配置接口泄露\n'
        '\n'
        'v2.0.2 新增双定时方式\n'
        '- 可选择每天指定时分或标准五段 Cron 表达式\n'
        '- 非法 Cron 会记录明确错误且不影响插件启用和手动签到\n'
        '\n'
        'v1.1.9 修复定时签到完成后仍显示运行中\n'
        '- 定时触发改为投递平台托管后台任务，避免浏览器或通知收尾占住计划任务状态\n'
        '- 签到结果通知增加 30 秒超时，不再无限等待\n'
        '\n'
        'v1.1.8 修复新版福利页误点快捷入口\n'
        '- 严格匹配‘签到 领取 N 积分’按钮，不再误点‘签到 / 兑换码’快捷入口\n'
        '- 本地使用真实账号完成首次签到并取得服务端 success 回执\n'
        '- 二次运行正确识别今天已签到，不会重复提交\n'
        '\n'
        'v1.1.7 适配 GPT-GOD 新版签到回执\n'
        '- 兼容空 2xx、纯文本与 JSON 三类响应\n'
        '- 修复 JSON 解析失败时丢弃成功 HTTP 状态导致的误报失败'
    ),
    "icon": "https://gptgod.online/favicon.ico",
    "scope": "standalone",
    "min_platform_version": '2.0.5.3',
    "plugin_api_version": 2,
    "default_enabled": False,
    "resources": {
        "timeout_seconds": 1800,
        "max_concurrency": 1,
        "max_background_tasks": 2,
        "failure_threshold": 3,
        "recovery_seconds": 120,
    },
    "config_schema": {
        "auto_checkin": {
            "type": "boolean", "default": True, "label": "启用自动签到",
            "section": "功能开关", "cols": 4, "order": 1,
        },
        "notify": {
            "type": "boolean", "default": True, "label": "推送签到结果",
            "section": "功能开关", "cols": 4, "order": 2,
        },
        "auto_retry": {
            "type": "boolean", "default": True, "label": "失败后自动重试",
            "help": "仅重试临时异常；账号密码错误不重试。",
            "section": "功能开关", "cols": 4, "order": 3,
        },
        "accounts": {
            "type": "list", "default": [], "label": "签到账号", "item_label": "账号",
            "secret": True,
            "section": "账号", "cols": 12, "order": 10,
            "fields": {
                "email": {"type": "string", "label": "登录邮箱"},
                "password": {"type": "password", "label": "账户密码"},
            },
        },
        "email": {
            "type": "string", "default": "", "label": "旧版登录邮箱",
            "show_if": {"legacy_account_visible": True}, "section": "兼容迁移", "order": 90,
        },
        "password": {
            "type": "password", "default": "", "label": "旧版账户密码",
            "show_if": {"legacy_account_visible": True}, "section": "兼容迁移", "order": 91,
        },
        "checkin_hour": {
            "type": "slider", "default": 8, "label": "签到小时",
            "min": 0, "max": 23, "step": 1, "section": "定时", "cols": 6, "order": 21,
            "show_if": {"schedule_mode": "daily"},
        },
        "checkin_minute": {
            "type": "slider", "default": 5, "label": "签到分钟",
            "min": 0, "max": 59, "step": 1, "section": "定时", "cols": 6, "order": 22,
            "show_if": {"schedule_mode": "daily"},
        },
        "schedule_mode": {
            "type": "select", "default": "daily", "label": "定时方式",
            "options": [
                {"value": "daily", "label": "每天指定时间"},
                {"value": "cron", "label": "Cron 表达式"},
            ],
            "section": "定时", "cols": 12, "order": 20,
        },
        "cron_expression": {
            "type": "string", "default": "5 8 * * *", "label": "Cron 表达式",
            "help": "五段格式：分 时 日 月 星期。",
            "section": "定时", "cols": 12, "order": 23,
            "show_if": {"schedule_mode": "cron"},
        },
        "retry_count": {
            "type": "slider", "default": 2, "label": "失败重试次数",
            "min": 0, "max": 5, "step": 1,
            "section": "重试", "cols": 6, "order": 24,
        },
        "retry_interval": {
            "type": "slider", "default": 20, "label": "重试间隔（秒）",
            "min": 5, "max": 300, "step": 5,
            "help": "建议至少 20 秒，减少限流。",
            "section": "重试", "cols": 6, "order": 25,
        },
        "run_now": {
            "type": "action", "label": "立即签到", "action": "run_now",
            "section": "操作", "cols": 6, "order": 30,
        },
        "last_result": {
            "type": "info", "default": "尚未运行", "label": "最近结果",
            "section": "运行状态", "cols": 12, "order": 40,
        },
        "checkin_history": {
            "type": "info", "default": "暂无记录", "label": "最近签到记录",
            "section": "运行状态", "cols": 12, "order": 41,
        },
    },
}


LOGIN_URL = "https://gptgod.online/login"
WELFARE_URL = "https://gptgod.online/token/welfare"
HISTORY_KEY = "checkin_history"
HISTORY_LIMIT = 30
SESSION_KEY = "account_sessions"
LEGACY_SESSION_KEY = "account_session"
_run_lock: asyncio.Lock | None = None
_background_tasks: set[asyncio.Task] = set()


def _bounded_int(value, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _cron_fields(expression: str) -> dict[str, str]:
    """把标准五段 crontab 表达式转换为平台 APScheduler 字段。"""
    parts = str(expression or "").strip().split()
    if len(parts) != 5:
        raise ValueError("Cron 表达式必须包含 5 段：分钟 小时 日 月 星期")
    minute, hour, day, month, day_of_week = parts
    return {
        "minute": minute,
        "hour": hour,
        "day": day,
        "month": month,
        "day_of_week": day_of_week,
    }


def _page_text(page) -> str:
    try:
        return page.locator("body").inner_text(timeout=10_000)
    except Exception:  # noqa: BLE001 - 兼容不同浏览器引擎
        return page.content()


def _matching_locators(page, selector: str):
    try:
        locator = page.locator(selector)
        count = min(locator.count(), 20)
    except Exception:  # noqa: BLE001 - 页面切换时 locator 可能短暂失效
        return

    for index in range(count):
        try:
            yield locator.nth(index)
        except Exception:  # noqa: BLE001 - 尝试同一选择器的下一个元素
            continue


def _click_first_visible(
    page,
    selectors: tuple[str, ...],
    *,
    require_enabled: bool = False,
):
    for selector in selectors:
        for candidate in _matching_locators(page, selector):
            try:
                if not candidate.is_visible(timeout=1_000):
                    continue
                if require_enabled and not candidate.is_enabled():
                    continue
                candidate.click()
                return True
            except Exception:  # noqa: BLE001 - 尝试下一个可见元素或选择器
                continue
    return False


def _click_visible_button_text(page, labels: tuple[str, ...]) -> bool:
    """按可见按钮实际文字精确点击，忽略网站在“登 录”中插入的空格。"""
    normalized_labels = {"".join(str(label).split()).lower() for label in labels}
    try:
        buttons = page.locator("button")
        count = min(buttons.count(), 30)
    except Exception:  # noqa: BLE001 - 页面切换时按未匹配处理
        return False
    matches = []
    for index in range(count):
        try:
            candidate = buttons.nth(index)
            text = "".join(candidate.inner_text().split()).lower()
            if candidate.is_visible(timeout=1_000) and text in normalized_labels:
                matches.append(candidate)
        except Exception:  # noqa: BLE001 - 尝试下一个按钮
            continue
    if len(matches) != 1:
        return False
    try:
        matches[0].click()
        return True
    except Exception:  # noqa: BLE001 - 交给 Enter 兜底
        return False


def _type_like_user(locator, value: str) -> None:
    """触发真实键盘事件；GPT-GOD 受控表单不会可靠接收 Playwright.fill。"""
    locator.click()
    locator.press("Control+A")
    locator.type(str(value), delay=20)


def _wait_for_any_visible(page, selectors: tuple[str, ...], timeout_ms: int = 45_000):
    """等待 SPA 渲染出任一目标控件，返回第一个可见 locator。"""
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        for selector in selectors:
            for candidate in _matching_locators(page, selector):
                try:
                    if candidate.is_visible(timeout=500):
                        return candidate
                except Exception:  # noqa: BLE001 - SPA 导航过程中 locator 可能短暂失效
                    continue
        page.wait_for_timeout(500)
    return None


def _current_url(page) -> str:
    value = getattr(page, "url", "")
    return str(value() if callable(value) else value)


def _clear_site_frontend_cache(page) -> None:
    """清除持久 Docker 浏览器中的旧前端构建缓存，不触碰登录 Cookie。"""
    try:
        page.evaluate("""async () => {
            if ('caches' in window) {
                for (const key of await caches.keys()) await caches.delete(key);
            }
            if ('serviceWorker' in navigator) {
                for (const reg of await navigator.serviceWorker.getRegistrations()) {
                    await reg.unregister();
                }
            }
        }""")
    except Exception:  # noqa: BLE001 - 站点未启用相关能力时无需处理
        pass


def _fresh_url(url: str) -> str:
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}_aw_checkin={int(time.time() * 1000)}"


def _goto_fresh(page, url: str) -> None:
    page.goto(_fresh_url(url), wait_until="domcontentloaded", timeout=30_000)


def _loading_error(page, area: str) -> RuntimeError:
    text = _page_text(page)
    if any(marker in text for marker in (
        "Loading CSS chunk", "Loading chunk", "ChunkLoadError",
        "Failed to fetch dynamically imported module", "Something went wrong",
    )):
        return RuntimeError(f"{area}前端资源加载失败，已清理缓存但 GPT-GOD 当前发布资源仍不可用")
    if any(marker in text for marker in (
        "Just a moment", "Checking your browser", "验证您是否是真人",
        "请完成安全验证", "Cloudflare",
    )):
        return RuntimeError(f"{area}被 Cloudflare 验证拦截，平台浏览器暂时无法自动通过")
    if any(marker in text for marker in ("502 Bad Gateway", "503 Service", "网络异常", "连接超时")):
        return RuntimeError(f"{area}加载失败，GPT-GOD 当前网络或服务异常")
    return RuntimeError(f"{area}加载超时，未找到预期控件")


def _extract_points(text: str) -> str | None:
    """从页面文字提取当前可用积分，兼容中英文界面与全角标点、万/K/W 单位。"""
    normalized = str(text or "").replace("，", ",").replace(" ", " ")
    patterns = (
        r"当前可用积分[\s:：]*([\d, ]+(?:\.\d+)?)\s*(万|[KkWw])?",
        r"(?:剩余|可用)积分[\s:：]*([\d, ]+(?:\.\d+)?)\s*(万|[KkWw])?\s*(?:积分)?(?:\s|$)",
        r"当前可用积分[\s\S]{0,30}?([\d, ]+(?:\.\d+)?)\s*(万|[KkWw])?\s*积分",
        r"(?:Available|Current|Remaining)\s+Credits[\s:：]*([\d, ]+(?:\.\d+)?)\s*(万|[KkWw])?",
        r"(?:Credits?|Points?)\s+Left[\s:：]*([\d, ]+(?:\.\d+)?)\s*(万|[KkWw])?",
    )
    for pattern in patterns:
        match = re.search(pattern, normalized, re.IGNORECASE | re.MULTILINE)
        if not match:
            continue
        value = _normalize_points_value(match.group(1), match.group(2))
        if value is not None:
            return value
    return None


def _normalize_points_value(raw, unit):
    """把抓到的数字与单位换算成带千分位的积分数值。"""
    digits = re.sub(r"\s+", "", str(raw or "").replace(",", ""))
    if not digits:
        return None
    try:
        suffix = str(unit or "").casefold()
        if suffix in {"万", "w"}:
            value = int(float(digits) * 10_000)
        elif suffix == "k":
            value = int(float(digits) * 1_000)
        else:
            value = int(float(digits))
    except (TypeError, ValueError):
        return None
    return f"{value:,}"


# 积分卡片由站点自身类名承载，与界面语言无关，优先按结构读取。
_POINTS_SCRIPT = """() => {
    const visible = (node) => {
        if (!node || !node.getBoundingClientRect) return false;
        const style = getComputedStyle(node);
        const box = node.getBoundingClientRect();
        return style.display !== 'none' && style.visibility !== 'hidden'
            && box.width > 0 && box.height > 0;
    };
    const classes = ['balanceValue', 'balanceValueRow', 'balanceMain', 'balanceMetric'];
    for (const name of classes) {
        for (const node of document.querySelectorAll('[class*="' + name + '"]')) {
            if (!visible(node)) continue;
            const text = (node.innerText || '').trim();
            if (text) return text;
        }
    }
    return '';
}"""


def _extract_points_from_page(page) -> str | None:
    points = _extract_points(_page_text(page))
    if points:
        return points
    # 中英文文案都可能变化，再按站点自身积分卡片结构读取。
    try:
        card_text = str(page.evaluate(_POINTS_SCRIPT) or "")
    except Exception:  # noqa: BLE001 - 引擎不支持时退回文字匹配
        card_text = ""
    points = _extract_points(card_text)
    if points:
        return points
    if card_text.strip():
        match = re.search(r"([\d,]+(?:\.\d+)?)\s*(万|[KkWw])?", card_text)
        if match:
            return _normalize_points_value(match.group(1), match.group(2))
    return None


def _points_from_api(page) -> str | None:
    """站点接口 /api/user/info 返回 tokens，与界面语言无关，最可靠。"""
    try:
        raw = page.evaluate("""async () => {
            const response = await fetch('/api/user/info', {credentials: 'include'});
            if (!response.ok) return '';
            const payload = await response.json();
            const value = payload && payload.data && payload.data.tokens;
            return value === undefined || value === null ? '' : String(value);
        }""")
    except Exception:  # noqa: BLE001 - 接口不可用时退回页面读取
        return None
    digits = str(raw or "").strip().replace(",", "")
    if not digits or not re.fullmatch(r"\d+(?:\.\d+)?", digits):
        return None
    return _normalize_points_value(digits, None)


def _read_current_points(page, timeout_ms: int = 15_000, trace=None) -> str | None:
    trace = trace or (lambda _message: None)
    trace("开始读取当前积分")
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        points = _points_from_api(page) or _extract_points_from_page(page)
        if points:
            trace(f"已读取当前积分：{points}")
            return points
        if "/login" in _current_url(page):
            trace("读取积分时会话失效并返回登录页")
            return None
        page.wait_for_timeout(500)
    trace("当前页面未找到积分，清理前端缓存后重载一次")
    try:
        _clear_site_frontend_cache(page)
        _goto_fresh(page, WELFARE_URL)
    except Exception:  # noqa: BLE001 - 重载失败时放弃积分读取
        return None
    # 重载兜底只再等一半时间，避免在平台浏览器 240 秒超时内挤占签到收尾。
    retry_deadline = time.monotonic() + max(timeout_ms / 2000, 5)
    while time.monotonic() < retry_deadline:
        points = _points_from_api(page) or _extract_points_from_page(page)
        if points:
            trace(f"重载后已读取当前积分：{points}")
            return points
        if "/login" in _current_url(page):
            trace("重载积分页后会话失效并返回登录页")
            return None
        page.wait_for_timeout(500)
    trace("积分读取超时：页面与接口均未返回可用积分")
    return None


def _checkin_result(page, status: str, message: str, trace=None) -> dict:
    points = None
    try:
        points = _read_current_points(page, trace=trace)
    except Exception:  # noqa: BLE001 - 积分读取失败不能改变签到结果
        pass
    return {"status": status, "message": message, "points": points}


def _displayed_account_matches(page, email: str) -> bool:
    displayed_emails = {
        value.casefold()
        for value in re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", _page_text(page))
    }
    return not displayed_emails or email.casefold() in displayed_emails


def _masked_email(email: str) -> str:
    local, separator, domain = str(email or "").partition("@")
    if not separator:
        return (local[:2] + "***") if local else "未知账号"
    visible = local[:2] if len(local) > 2 else local[:1]
    return f"{visible}***@{domain}"


_CLAIM = re.compile(
    r"^(?:签\s*到(?:\s*领取\s*[\d,，.]+\s*积分)?|"
    r"check[\s‑–-]*in(?:\s*for\s*[\d,.]+\s*(?:points?|credits?))?)$", re.I,
)
_ALREADY = re.compile(r"^(?:今[天日]已签到|(?:Already )?Checked In Today)$", re.I)
_PROMPT = re.compile(
    r"^(?:为账[户号]加上一道锁：开启两步验证|Add a lock to your account: enable two-factor authentication)$", re.I,
)


def _claim_button(page):
    # 不依赖动态 CSS 类名。优先使用积分卡片操作区，排除导航和下载提示。
    buttons = page.locator('button:visible, [role="button"]:visible, .ant-btn:visible').filter(has_text=_CLAIM)
    action = page.locator('[class*="cardAction"]').locator(buttons)
    return action if action.count() else buttons


def _visible_checkin_state(page) -> str | None:
    """只认已签到徽标或唯一可操作控件，标题和说明不能作为可领取凭据。"""
    try:
        if any(node.is_visible() for node in page.get_by_text(_ALREADY).all()):
            return "already"
        target = _claim_button(page)
        if target.count() == 1 and target.is_enabled(timeout=500):
            return "claim"
    except Exception:  # 页面正在重新挂载
        pass
    return None


def _dismiss_optional_prompt(page, trace):
    dialog = page.locator('[role="dialog"]:visible, .ant-modal:visible').filter(
        has=page.locator(".ant-modal-title").filter(has_text=_PROMPT)
    ).last
    if not dialog.count() or dialog.locator("input").count():
        return False
    if not dialog.get_by_text(re.compile(r"^(?:稍后提醒|Remind me later)$", re.I)).count():
        return False
    # 网站关闭按钮等价于一天后再提醒，不选择永久关闭，不处理验证挑战。
    try:
        dialog.locator("button.ant-modal-close").click(timeout=2000)
        dialog.wait_for(state="hidden", timeout=2500)
    except Exception:
        raise RuntimeError("请手动处理网站两步验证引导弹窗") from None
    trace("已关闭可选的两步验证引导，网站将在一天后提醒")
    return True


def _click_checkin(page, email, trace):
    for attempt in range(2):
        _dismiss_optional_prompt(page, trace)
        current = _visible_checkin_state(page)
        if current == "already":
            return "already"
        target = _claim_button(page)
        try:
            # 只重试可点击性检查，避免超时后再次触发领取。
            target.click(trial=True, timeout=2500)
        except Exception:
            if not attempt:
                continue
            if page.locator('[role="dialog"]:visible, .ant-modal:visible').count():
                raise RuntimeError("签到按钮被弹窗遮挡，请手动处理网站提示或安全验证") from None
            raise RuntimeError("签到控件不可点击，请检查页面遮挡或加载状态") from None
        if _visible_checkin_state(page) == "already":
            return "already"
        if not _displayed_account_matches(page, email):
            raise RuntimeError("网站实际登录账号与插件当前配置邮箱不一致，已停止签到以防串号")
        try:
            _activity_attempted(confirmed=True)
            target.click(timeout=3000, no_wait_after=True)
        except Exception:
            trace("点击结果不确定，等待回执并复核签到状态")
        return "submitted"


def _classify_checkin_response(response) -> tuple[str, str] | None:
    """只监听站点自己的签到提交，不采信预检、初始化或其他接口。"""
    if (response.request.method != "POST"
            or response.url.partition("?")[0].rstrip("/") not in {
                "https://gptgod.online/api/user/checkin", "https://gptgod.online/user/checkin"
            }):
        return None
    status = response.status
    if not 200 <= status < 300:
        return "failure", f"签到接口返回 HTTP {status}"
    try:
        body = response.text().strip()
    except Exception:
        return None
    if not body:
        return "success", "签到接口已确认成功"
    try:
        payload = response.json()
    except Exception:
        payload = body
    message = payload if isinstance(payload, str) else ""
    if isinstance(payload, dict):
        message = str(payload.get("message") or payload.get("msg") or "")
        data = payload.get("data")
        if isinstance(data, dict):
            message = str(data.get("message") or data.get("msg") or message)
    if re.search(r"已签到|重复签到|already (?:checked[ -]?in|signed in today)", message, re.I):
        return "already", "今天已经签到"
    if isinstance(payload, dict):
        code = payload.get("code")
        if payload.get("success") is False or isinstance(code, bool) or code not in (None, 0, "0", 200, "200"):
            return "failure", "签到接口拒绝领取，请检查网站提示"
        if payload.get("success") is True or code is not None:
            return "success", "签到接口已确认成功"
    if re.fullmatch(r"签到成功|check[ -]?in success(?:ful)?|success", message.strip(), re.I):
        return "success", "签到接口已确认成功"
    return None


def _start_checkin_response_watch(page):
    watch = {"results": []}

    def _on_response(response):
        result = _classify_checkin_response(response)
        if result is not None:
            watch["results"].append(result)

    try:
        page.on("response", _on_response)
        watch["callback"] = _on_response
    except Exception:  # noqa: BLE001 - 不支持事件监听时继续使用页面核验
        watch["callback"] = None
    return watch


def _stop_checkin_response_watch(page, watch) -> None:
    callback = watch.get("callback") if watch else None
    if callback:
        try:
            page.remove_listener("response", callback)
        except Exception:  # noqa: BLE001
            pass


def _wait_for_checkin_state(
    page, timeout_ms: int = 45_000, *, stop_on_login: bool = False,
) -> str | None:
    """等待 SPA 签到卡片稳定。Docker 首屏渲染慢时会自动滚动并重载一次。"""
    deadline = time.monotonic() + timeout_ms / 1000
    reloaded = False
    while time.monotonic() < deadline:
        if "/verify-2fa" in _current_url(page).lower():
            raise RuntimeError("请手动完成网站两步验证")
        if stop_on_login and "/login" in _current_url(page):
            return None
        state = _visible_checkin_state(page)
        if state:
            return state
        try:
            page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        except Exception:  # noqa: BLE001
            pass
        remaining = deadline - time.monotonic()
        if not reloaded and remaining < timeout_ms / 2000:
            try:
                _clear_site_frontend_cache(page)
                _goto_fresh(page, WELFARE_URL)
                reloaded = True
            except Exception:  # noqa: BLE001 - 继续在当前页面等待
                pass
        page.wait_for_timeout(750)
    return None


def _browser_cookies(raw):
    # 让浏览器按域管理会话。固定 Cookie 请求头在 clear_cookies 后仍会覆盖新登录。
    cookies = []
    for pair in raw.split(";"):
        name, sep, value = pair.strip().partition("=")
        if sep and name and value:
            cookies.append({"name": name, "value": value, "url": "https://gptgod.online/"})
    return cookies or None


def _session_cookie(page) -> str:
    try:
        return "; ".join(
            f"{item['name']}={item['value']}"
            for item in page.context.cookies(WELFARE_URL)
            if item.get("name") and item.get("value")
        )
    except Exception:  # noqa: BLE001 - Cookie 缓存失败不影响本次签到
        return ""


def _finish_checkin(page, email: str, trace=None) -> dict:
    trace = trace or (lambda _message: None)
    trace("核验当前登录账号")
    if not _displayed_account_matches(page, email):
        raise RuntimeError("网站实际登录账号与插件当前配置邮箱不一致，已停止签到以防串号")
    account = _masked_email(email)
    trace("等待免费积分页签到控件")
    state = _wait_for_checkin_state(page)
    trace(f"签到状态识别结果：{state or '未识别'}")
    if state == "already":
        trace("网站显示今天已签到，当前账号完成")
        return _checkin_result(page, "already", f"账号 {account} 今天已经签到，无需重复领取", trace)
    if state != "claim":
        raise RuntimeError("未找到可见的签到状态按钮，网站页面可能已更新")

    trace("点击签到控件并监听服务端结果")
    watch = _start_checkin_response_watch(page)
    try:
        if _click_checkin(page, email, trace) == "already":
            return _checkin_result(page, "already", f"账号 {account} 今天已经签到，无需重复领取", trace)

        deadline = time.monotonic() + 15
        try:
            while time.monotonic() < deadline and not watch["results"]:
                page.wait_for_timeout(250)
                if _visible_checkin_state(page) == "already":
                    break
        except Exception:
            if not watch["results"]:
                raise RuntimeError("签到后页面已关闭，请手动核实结果") from None
        if watch["results"]:
            api_state, api_message = watch["results"][-1]
            trace(f"签到接口结果：{api_state}（{api_message}）")
            if api_state == "success":
                return _checkin_result(page, "success", f"账号 {account} 签到成功，服务端已确认", trace)
            if api_state == "already":
                return _checkin_result(page, "already", f"账号 {account} 今天已经签到，无需重复领取", trace)
            raise RuntimeError(api_message or "签到接口返回失败")

        if _visible_checkin_state(page) == "already":
            return _checkin_result(page, "success", f"账号 {account} 签到成功，页面状态已确认", trace)
    finally:
        _stop_checkin_response_watch(page, watch)

    trace("尚未收到签到回执，重新加载免费积分页确认结果")
    try:
        _goto_fresh(page, WELFARE_URL)
        if (_wait_for_checkin_state(page, timeout_ms=12_000, stop_on_login=True) == "already"
                and _displayed_account_matches(page, email)):
            return _checkin_result(page, "success", f"账号 {account} 签到成功，已领取每日积分", trace)
    except Exception:
        pass
    raise RuntimeError("签到结果未确认，请手动核实，避免重复提交")


def _browser_checkin(
    page, email: str, password: str, reuse_session: bool = False, trace=None,
) -> dict:
    """同步浏览器动作；由 ctx.browser.run 在线程中执行。"""
    trace = trace or (lambda _message: None)
    email_selectors = (
            "#email",
            'input[name="email"]',
            'input[type="email"]',
            'input[placeholder*="邮箱"]',
            'input[placeholder*="Email"]',
    )

    if reuse_session:
        trace("检测到同账号缓存会话，清理旧前端缓存")
        _clear_site_frontend_cache(page)
        trace("使用缓存会话打开免费积分页")
        _goto_fresh(page, WELFARE_URL)
        cached_state = _wait_for_checkin_state(
            page, timeout_ms=75_000, stop_on_login=True,
        )
        trace(f"缓存会话状态：{cached_state or '无效或页面未加载'}")
        if cached_state is not None and _displayed_account_matches(page, email):
            trace("缓存会话有效，无需重新登录")
            result = _finish_checkin(page, email, trace)
            result["session_cookie"] = _session_cookie(page)
            return result
        cached_login_input = _wait_for_any_visible(page, email_selectors, timeout_ms=2_000)
        if cached_login_input is not None or "/login" in _current_url(page):
            trace("缓存 Cookie 被网站拒绝并返回登录页，切换为干净登录流程")
        else:
            trace("缓存 Cookie 未被退回登录页，但页面长期未渲染签到控件，重新登录恢复")

    # Docker 浏览器内核可能残留旧站点会话。每次清理状态并使用当前配置
    # 重新登录，避免换号后沿用旧账号的“今天已签到”状态。
    try:
        trace("清理旧账号 Cookie")
        page.context.clear_cookies()
    except Exception:  # noqa: BLE001 - 部分浏览器内核可能不暴露该方法
        pass
    trace("打开 GPT-GOD 登录页")
    _goto_fresh(page, LOGIN_URL)
    try:
        trace("清理站点本地存储和旧前端缓存")
        page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        _clear_site_frontend_cache(page)
        _goto_fresh(page, LOGIN_URL)
    except Exception:  # noqa: BLE001 - 页面未使用本地存储时不影响登录
        pass

    email_input = _wait_for_any_visible(page, email_selectors, timeout_ms=33_000)
    if email_input is None:
        raise _loading_error(page, "登录页")
    trace("登录页邮箱输入框已加载")
    password_input = _wait_for_any_visible(page, (
        "#password",
        'input[name="password"]',
        'input[type="password"]',
    ), timeout_ms=10_000)
    if password_input is None:
        raise _loading_error(page, "登录页密码框")
    trace("填写登录表单（敏感内容不写入日志）")
    _type_like_user(email_input, email)
    _type_like_user(password_input, password)
    submitted = _click_visible_button_text(page, ("登 录", "登录", "Login", "Sign in"))
    if not submitted:
        try:
            password_input.press("Enter")
            submitted = True
        except Exception:  # noqa: BLE001 - 下方统一返回表单提交错误
            pass
    if not submitted:
        raise RuntimeError("登录表单无法提交，网站页面可能已更新")
    trace("登录表单已提交，等待网站建立会话")

    try:
        page.wait_for_url(re.compile(r"/(?:session/|verify-2fa\b)"), timeout=15_000)
    except Exception:  # noqa: BLE001 - 以受保护页面的实际访问结果为最终依据
        pass
    if "/verify-2fa" in _current_url(page).lower():
        raise RuntimeError("请手动完成网站两步验证")
    login_text = _page_text(page)
    for marker in ("邮箱或密码错误", "密码错误", "登录失败", "账号不存在", "网络异常"):
        if marker in login_text:
            raise RuntimeError(marker)

    trace("登录响应未发现账号错误，清理前端缓存")
    _clear_site_frontend_cache(page)
    trace("打开免费积分页")
    _goto_fresh(page, WELFARE_URL)
    welfare_state = _wait_for_checkin_state(page, timeout_ms=60_000)
    trace(f"免费积分页状态：{welfare_state or '未找到签到控件'}")
    if welfare_state is None:
        login_input = _wait_for_any_visible(page, email_selectors, timeout_ms=2_000)
        if login_input is not None or "/login" in _current_url(page):
            raise RuntimeError("登录状态未生效，请检查邮箱、密码或网站安全验证")
        raise _loading_error(page, "免费积分页")

    result = _finish_checkin(page, email, trace)
    result["session_cookie"] = _session_cookie(page)
    return result


def _configured_accounts(config: dict) -> list[dict]:
    accounts = []
    seen = set()
    raw_accounts = config.get("accounts") or []
    if isinstance(raw_accounts, list):
        for item in raw_accounts:
            if not isinstance(item, dict):
                continue
            email = str(item.get("email") or "").strip()
            password = str(item.get("password") or "")
            key = email.casefold()
            if email and password and key not in seen:
                seen.add(key)
                accounts.append({"email": email, "password": password})
    elif isinstance(raw_accounts, str):
        for item in re.split(r"(?:\r?\n|\s+&\s+)", raw_accounts):
            if "----" not in item:
                continue
            email, password = item.split("----", 1)
            email, password = email.strip(), password.strip()
            key = email.casefold()
            if email and password and key not in seen:
                seen.add(key)
                accounts.append({"email": email, "password": password})
    # 兼容升级前已经保存的单账号字段；列表中存在同邮箱时不重复添加。
    legacy_email = str(config.get("email") or "").strip()
    legacy_password = str(config.get("password") or "")
    if legacy_email and legacy_password and legacy_email.casefold() not in seen:
        accounts.append({"email": legacy_email, "password": legacy_password})
    return accounts


def _retryable_error(exc: Exception) -> bool:
    message = str(exc or "")
    permanent_markers = (
        "邮箱或密码错误", "密码错误", "账号不存在",
        "请手动", "防串号", "签到接口拒绝领取",
        "账户不存在", "账号已禁用", "账户已禁用",
    )
    return not any(marker in message for marker in permanent_markers)


def _friendly_error(exc: Exception) -> str:
    message = str(exc or "未知错误")
    lowered = message.casefold()
    if "executable doesn't exist" in lowered or "headless_shell" in lowered:
        return "平台托管浏览器运行文件不存在，请更新或重建容器的浏览器运行时"
    return message


async def _run(ctx, source: str) -> dict:
    global _run_lock
    if _run_lock is None:
        _run_lock = asyncio.Lock()
    if _run_lock.locked():
        return {"ok": False, "message": "已有签到任务正在运行，请稍后再试"}

    async with _run_lock:
        accounts = _configured_accounts(dict(ctx.config or {}))
        if not accounts:
            result = {"ok": False, "message": "请先添加至少一个 GPT-GOD 签到账号"}
        else:
            ctx.log.info("开始%s签到，共 %s 个账号", source, len(accounts))
            sessions = await ctx.storage.get(SESSION_KEY, {}) or {}
            if not isinstance(sessions, dict):
                sessions = {}
            legacy_session = await ctx.storage.get(LEGACY_SESSION_KEY, {}) or {}
            if isinstance(legacy_session, dict):
                legacy_email = str(legacy_session.get("email") or "").casefold()
                legacy_cookie = str(legacy_session.get("cookie") or "")
                if legacy_email and legacy_cookie and legacy_email not in sessions:
                    sessions[legacy_email] = legacy_cookie

            account_results = []
            for index, account in enumerate(accounts, 1):
                email, password = account["email"], account["password"]
                account_key = email.casefold()
                masked = _masked_email(email)
                cached_cookie = str(sessions.get(account_key) or "")
                ctx.log.info(
                    "[签到流程][%s/%s][%s] 启动托管浏览器；会话缓存=%s",
                    index, len(accounts), masked, "有" if cached_cookie else "无",
                )

                def trace(message: str, label=masked) -> None:
                    ctx.log.info("[签到流程][%s] %s", label, message)

                @_tracked(ctx=ctx)
                def browser_action(page):
                    try:
                        return _browser_checkin(
                            page, email, password, bool(cached_cookie), trace,
                        )
                    except Exception as exc:
                        ctx.log.error("[签到流程][%s] 浏览器步骤失败：%s", masked, exc)
                        raise

                auto_retry = bool(ctx.config.get("auto_retry", True))
                retry_count = _bounded_int(ctx.config.get("retry_count"), 2, 0, 5) if auto_retry else 0
                retry_interval = _bounded_int(ctx.config.get("retry_interval"), 20, 5, 300)
                max_attempts = retry_count + 1
                item = None

                for attempt in range(1, max_attempts + 1):
                    ctx.log.info(
                        "[签到流程][%s] 开始第 %s/%s 次尝试",
                        masked, attempt, max_attempts,
                    )
                    try:
                        browser_result = await ctx.browser.run(
                            LOGIN_URL, browser_action,
                            cookies=_browser_cookies(cached_cookie),
                            headless=True, timeout=240,
                        )
                        session_cookie = str((browser_result or {}).get("session_cookie") or "")
                        if session_cookie:
                            sessions[account_key] = session_cookie
                            ctx.log.info("[签到流程][%s] 已更新独立会话缓存", masked)
                        status = str((browser_result or {}).get("status") or "")
                        if status not in ("success", "already"):
                            raise RuntimeError(
                                str((browser_result or {}).get("message") or "签到结果未确认")
                            )
                        message = str((browser_result or {}).get("message") or "签到完成")
                        if attempt > 1:
                            message = f"{message}（第 {attempt} 次尝试成功）"
                        item = {
                            "account": masked,
                            "ok": True,
                            "already": status == "already",
                            "message": message,
                            "attempts": attempt,
                            "points": str((browser_result or {}).get("points") or ""),
                        }
                        ctx.log.info(
                            "[签到流程][%s] 完成，结果=%s，尝试=%s",
                            masked, status, attempt,
                        )
                        break
                    except Exception as exc:  # noqa: BLE001 - 按配置重试或继续下一个账号
                        can_retry = attempt < max_attempts and _retryable_error(exc)
                        if can_retry:
                            ctx.log.warning(
                                "[签到流程][%s] 第 %s/%s 次尝试失败：%s；%s 秒后重试",
                                masked, attempt, max_attempts, _friendly_error(exc), retry_interval,
                            )
                            await asyncio.sleep(retry_interval)
                            continue
                        item = {
                            "account": masked,
                            "ok": False,
                            "message": f"账号 {masked} 签到失败：{_friendly_error(exc)}",
                            "attempts": attempt,
                        }
                        ctx.log.error(
                            "[签到流程][%s] 签到失败，已尝试 %s 次：%r",
                            masked, attempt, exc,
                        )
                        break
                account_results.append(item)

            await ctx.storage.set(SESSION_KEY, sessions)
            await ctx.storage.delete(LEGACY_SESSION_KEY)
            success_count = sum(1 for item in account_results if item["ok"])
            failed_count = len(account_results) - success_count
            summary = f"多账号签到完成：成功 {success_count}，失败 {failed_count}"
            details = "\n".join(item["message"] for item in account_results)
            result = {
                "ok": failed_count == 0,
                "partial": success_count > 0 and failed_count > 0,
                "message": f"{summary}\n{details}",
                "accounts": account_results,
            }

        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        display = f"{stamp} · {result['message']}"
        record = {"time": stamp, **result}
        history = await ctx.storage.get(HISTORY_KEY, [])
        if not isinstance(history, list):
            history = []
        history = [*history, record][-HISTORY_LIMIT:]
        history_display = "\n\n".join(
            f"{item.get('time', '')} · {item.get('message', '')}"
            for item in reversed(history[-10:])
        )
        ctx.update_config({
            "last_result": display,
            "checkin_history": history_display or "暂无记录",
        })
        await ctx.storage.set("last_result", record)
        await ctx.storage.set(HISTORY_KEY, history)
        if ctx.config.get("notify", True):
            try:
                level = "success" if result["ok"] else ("warning" if result.get("partial") else "error")
                rows = [
                    {
                        "账号": item.get("account", ""),
                        "结果": "已签到" if item.get("already") else ("成功" if item.get("ok") else "失败"),
                        "剩余积分": item.get("points") or "未读取",
                        "尝试次数": item.get("attempts", 1),
                        "详情": item.get("message", ""),
                    }
                    for item in result.get("accounts", [])
                ]
                await asyncio.wait_for(
                    ctx.notify(
                        rows or [{"运行结果": result["message"]}],
                        level=level, category="GPT-GOD 签到", count_activity=False,
                    ),
                    timeout=30,
                )
            except Exception as exc:  # noqa: BLE001 - 通知失败不改变签到结果
                ctx.log.warning("签到结果通知失败：%r", exc)
        ctx.log.info("%s", result["message"])
        return result






async def setup(ctx):
    global _run_lock
    if hasattr(ctx, "dashboard"):
        async def dashboard_results():
            record = await ctx.storage.get("last_result", {})
            record = record if isinstance(record, dict) else {}
            results = [item for item in record.get("accounts", []) if isinstance(item, dict)] if isinstance(record.get("accounts"), list) else []
            if not results and "ok" in record:
                results = [record]
            success = sum(item.get("ok") is True for item in results)
            stamp = record.get("time", "")
            stamp = stamp if isinstance(stamp, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", stamp) else "尚无记录"
            return {"metrics": [{"label": "最近成功", "value": success, "unit": "个", "tone": "success"}, {"label": "最近未成功", "value": len(results) - success, "unit": "个", "tone": "warning"}], "rows": [{"label": "运行状态", "value": "签到中" if _run_lock and _run_lock.locked() else "空闲"}, {"label": "最近记录", "value": stamp}], "message": "仅读取已保存的签到统计，不发起签到或积分查询。"}
        ctx.dashboard.register("checkin-results", dashboard_results, title="GPT-GOD 签到", refresh_interval=120)
    _run_lock = asyncio.Lock()
    config = dict(ctx.config or {})
    configured = _configured_accounts(config)
    raw_accounts = config.get("accounts")
    if configured and (
        isinstance(raw_accounts, str)
        or bool(config.get("email"))
        or bool(config.get("password"))
    ):
        ctx.update_config({
            "accounts": configured,
            "email": "",
            "password": "",
        })
        ctx.log.info("已将旧账号配置迁移为受控账号列表")

    @ctx.action("run_now")
    async def _run_now():
        if not _configured_accounts(dict(ctx.config or {})):
            return {"ok": False, "message": "请先添加至少一个 GPT-GOD 签到账号"}
        if _run_lock and _run_lock.locked():
            return {"ok": True, "message": "签到任务已在后台运行，请查看运行日志"}
        task = ctx.create_task(ctx.execute("checkin_run", lambda: _run(ctx, "手动")), name="GPT-GOD 手动签到")
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
        return {"ok": True, "message": "多账号签到已在后台开始，请查看运行日志"}

    @ctx.on_api("/run", methods=["POST"])
    async def _api_run(request):
        return await _run_now()

    @ctx.on_api("/status", methods=["GET"])
    async def _api_status(request):
        return {
            "running": bool(_run_lock and _run_lock.locked()),
            "last_result": await ctx.storage.get("last_result", None),
            "history": (await ctx.storage.get(HISTORY_KEY, []) or [])[-10:],
        }

    if ctx.config.get("auto_checkin", True):
        hour = _bounded_int(ctx.config.get("checkin_hour"), 8, 0, 23)
        minute = _bounded_int(ctx.config.get("checkin_minute"), 5, 0, 59)
        schedule_mode = str(ctx.config.get("schedule_mode") or "daily").strip().lower()

        async def _scheduled_checkin():
            ctx.log.info("定时任务已触发")
            if _run_lock and _run_lock.locked():
                ctx.log.warning("已有签到任务运行，跳过本次定时触发")
                return
            ctx.create_task(ctx.execute("checkin_run", lambda: _run(ctx, "定时")), name="GPT-GOD 定时签到")
            ctx.log.info("定时签到已投递后台执行")

        if schedule_mode == "cron":
            expression = str(ctx.config.get("cron_expression") or "5 8 * * *").strip()
            try:
                fields = _cron_fields(expression)
                ctx.schedule_cron("GPT-GOD 自动签到", _scheduled_checkin, **fields)
            except Exception as exc:
                ctx.log.error("Cron 定时配置无效，未注册自动签到：%s", exc)
            else:
                ctx.log.info("已注册 Cron 签到任务：%s", expression)
        else:
            ctx.schedule_cron("GPT-GOD 每日签到", _scheduled_checkin, hour=hour, minute=minute)
            ctx.log.info("已注册每日签到任务：%02d:%02d", hour, minute)
    else:
        ctx.log.info("自动签到未启用，仅保留手动签到")


async def teardown(ctx):
    for task in list(_background_tasks):
        if not task.done():
            task.cancel()
    _background_tasks.clear()
    ctx.log.info("GPT-GOD 自动签到插件已停用")

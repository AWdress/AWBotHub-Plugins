# =============================================================================
# AWBotHub 插件：AWPulse 色花堂助手（awpulse）· Vue 模式
#
# 迁移自独立项目 AWPulse（Playwright/CloakBrowser 浏览器自动化）。功能：账号登录、
# 每日签到、智能回复（模板/规则/特征）、AI 回复、AI 帖子类型识别/过滤、自动发帖、
# 论坛消息、统计、Cookie(storage_state) 管理、定时任务。配置/管理界面由自带 Vue
# 组件渲染（frontend/src/Config.vue，模块联邦）。
#
# 平台落地要点：
# - CloakBrowser 依赖、内核、License Key、代理和免费会话队列由平台统一治理；容器无
#   显示器时使用 headless。整轮运行（分钟级、同步阻塞）跑在 asyncio.to_thread，
#   绝不阻塞平台事件循环。
# - 砍掉原项目的 License 授权、Flask/PWA/登录、容器自更新（平台负责鉴权与热重载）。
# - 所有可写文件（storage_state / stats / 缓存 / 日志 / 发帖文件夹）落在 ctx.data_dir，
#   显式注入给 _core，各实例不通过进程级环境变量传递路径。
# =============================================================================

import asyncio
import concurrent.futures
import json
import logging
import os
import time
import traceback
from collections import deque
from datetime import datetime

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "name": "AWPulse 色花堂助手",
    "id": "awpulse",
    "version": '2.1.4',
    "author": "AWdress",
    "description": "色花堂论坛自动化：登录/每日签到/智能回复/平台AI回复与帖子过滤/自动发帖/消息统计。基于平台内置浏览器(headless)，定时运行+结果推送，自带 Vue 管理界面。",
    "changelog": (
        'v2.1.4 修复账号密码自动登录\n'
        '- 配置账号密码后，每轮从空白会话登录，不读取或覆盖已保存的 Cookie\n'
        '- 登录验证码复用签到识别，换题最多 3 次；限频或停止后不再尝试\n'
        '- 修复文字识别模式、提示目标误切分及验证结果过早判失败\n'
        '- 同一表单内填写账号、密码和安全提问，仅提交一次，以官网真实状态确认登录\n'
        '\n'
        'v2.1.3 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.1.2 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.1.1 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v2.1.0 适配官方访问确认页\n'
        '- 支持“确认访问 / Continue”入口，保留原有登录和签到流程\n'
        '- 确认后返回原登录或资料页面，兼容已保存登录状态\n'
        '- 仅点击明确可见的确认控件，失败不误报成功或反复点击\n'
        '\n'
        'v2.0.11 适配仪表盘与独立功能页\n'
        '- 新增论坛工作台和本地统计卡片；显式隔离实例数据路径与日志，不再使用进程共享路径环境变量\n'
        '\n'
        'v2.0.10 修复缺少 HTML 解析器时运行失败\n'
        '- 页面解析改用 Python 内置 html.parser，不再依赖 lxml\n'
        '\n'
        'v1.2.1 修复验证码结束后未提交签到\n'
        '- 签到状态只读取真实按钮，避免页面统计文字干扰判断\n'
        '- 状态确认加入防缓存参数，确保读取服务端最新结果\n'
        '- 验证结束后仍明确未签到时仅受控重试一次\n'
        '\n'
        'v1.2.0 修复定时任务结束后仍显示运行中\n'
        '- 定时触发只负责投递平台托管后台任务，计划任务状态会立即正常结束\n'
        '- 通知增加 30 秒超时，任务取消时强制复位 Vue 运行状态\n'
        '\n'
        'v1.1.9 优化计划任务名称\n'
        '- 计划任务明确显示“色花堂自动化”，便于在平台任务列表中辨认\n'
        '\n'
        'v1.1.8 修复 Docker 定时任务时区\n'
        '- Cron 与每日时刻统一绑定平台的 Asia/Shanghai 时区，不再随容器 UTC 时区偏移 8 小时\n'
        '- 过滤重复时刻并严格校验小时、分钟，注册日志输出实际下次运行时间\n'
        '\n'
        'v1.1.7 提升点选验证码识别率\n'
        '- 连续中文提示按实际点击顺序拆分，不再把整句误当成一个目标\n'
        '- DOM 取不到提示时自动 OCR 验证码提示小图\n'
        '- 任一目标无法可靠匹配时放弃本轮等待新题，不再乱点全部候选消耗次数\n'
        '\n'
        'v1.1.6 加固验证码成功判定\n'
        '- 监听验证码 XHR/fetch 响应，优先采用服务端明确的验证成功或失败结果\n'
        '- 不再仅凭验证码弹窗消失判定通过，未知结果交由签到页最终状态确认\n'
        '- 验证窗口关闭但响应不可读时使用中性日志，避免误报识别成功\n'
        '\n'
        'v1.1.5 修复签到结果确认\n'
        '- 验证码通过后使用退避轮询刷新签到状态，不再盲目重复点击触发频率限制\n'
        '- 签到失败会正确向上返回，整轮运行和通知不再误报成功\n'
        '- 修复签到失败调试文件目录未定义的问题'
    ),
    "scope": "standalone",
    "default_enabled": False,
    "render_mode": "vue",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/awpulse/logo.png",
    # HTML 解析使用 Python 内置 html.parser；完整运行依赖由插件入口声明。
    "requirements": [
        "cloakbrowser>=0.5.10",
        "requests>=2.32.0",
    ],
    "resources": {
        "timeout_seconds": 7200,
        "max_concurrency": 1,
        "max_background_tasks": 2,
        "failure_threshold": 3,
        "recovery_seconds": 120,
    },
}

# ── 配置默认值（vue 模式无 config_schema，默认集中在此，供后端/定时任务读取；
#    前端 Config.vue 用同一套默认初始化表单）。源自 AWPulse config.json.example。 ──
DEFAULTS = {
    "base_url": "https://sehuatang.org/",
    "username": "",
    "password": "",
    "security_question_id": "0",
    "security_answer": "",
    # headless 恒为 True（容器无显示器），此处仅占位，运行时强制覆盖。
    "headless": True,
    "enable_auto_reply": True,
    "enable_daily_checkin": True,
    "enable_smart_reply": True,
    "enable_ai_reply": False,
    "enable_ai_post_filter": True,
    "enable_auto_post": False,
    "enable_random_delay": False,
    # 测试模式（只跑单个动作，便于验证流程）
    "enable_test_mode": False,
    "enable_test_checkin": False,
    "enable_test_reply": False,
    "enable_test_post": False,
    "skip_admin_posts": True,
    "max_replies_per_day": 3,
    "reply_interval": [60, 120],
    # 定时：优先 schedule_cron，其次 schedule_times（每天多个时刻），兜底 schedule_time。
    "schedule_cron": "",
    "schedule_times": ["03:00", "09:00", "15:00", "21:00"],
    "schedule_time": "03:00",
    "notify": True,
    "target_forums": ["fid=141"],
    "forum_names": {
        "fid=141": "网友原创区", "fid=2": "亚洲无码原创区", "fid=36": "亚洲有码原创区",
        "fid=37": "中字原创区", "fid=103": "国产原创区", "fid=139": "色花文学",
    },
    "auto_post": {
        "enabled": False, "target_fid": 139, "category_id": None,
        "post_folder": "novels", "posted_folder": "posted",
        "post_interval": 300, "max_posts_per_day": 5,
        "content_preview_length": 500, "move_after_post": True, "skip_posted_files": True,
    },
    "skip_keywords": [
        "公告", "通知", "规则", "版规", "置顶", "热门", "2024年永久访问本站方法",
        "APP下载", "白名单", "邀请码", "访问方法", "屏蔽", "封禁", "违规", "删除",
        "警告", "发布器", "最新方法", "申诉", "二次验证", "禁止申诉", "高薪", "招聘",
    ],
    "skip_prefixes": ["【公告】", "【通知】", "【规则】", "【版规】", "公告:", "通知:", "规则:", "版规:"],
    "admin_usernames": ["admin", "管理员", "版主"],
    "reply_templates": [
        "谢谢楼主分享！", "感谢分享，收藏了！", "好资源，支持一下！", "楼主辛苦了，谢谢分享！",
        "不错的内容，学习了！", "感谢楼主的无私分享！", "收藏了，慢慢看！", "好东西，必须支持！",
    ],
    "smart_reply_templates": {
        "general": ["内容很不错！", "楼主辛苦了！", "感谢分享！", "支持原创！", "很有意思！"],
        "resource": ["资源很棒，感谢分享！", "好东西，必须收藏！", "链接有效，谢谢楼主！", "资源质量很高！"],
        "photo": ["照片拍得真不错！", "颜值很高啊，赞！", "摄影技术很棒！", "拍摄角度很好，学习了！"],
        "video": ["视频质量不错！", "内容很精彩，感谢分享！", "画质清晰，很棒！", "剪辑得很好，专业！"],
        "story": ["好精彩的故事！情节很吸引人！", "写得真好，很有代入感！", "故事很棒，期待后续！"],
    },
    # 自定义特征规则（可选）：{features:{名:{keywords:[],replies:[]}}, generic_fallback:[]}
    "reply_rules": None,
    # AI
    "ai_system_prompt": "你是一个论坛用户，需要根据帖子标题和内容生成简短的回复。回复要自然、简洁，不超过50字。",
    "ai_reply_reject_markers": "",
    # 浏览器代理；平台 AI 使用平台统一代理设置。
    "proxy": {
        "enabled": False, "http_proxy": "", "https_proxy": "",
        "no_proxy": "localhost,127.0.0.1", "use_for_browser": False,
    },
    "browser_headers": {
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36",
        "accept_language": "zh-CN,zh;q=0.9,en;q=0.8",
    },
    "log_level": "INFO",
}

# ── 运行态（单进程内模块级；插件热重载会重置，可接受）──
_RUN = {
    "running": False,
    "task": None,          # 当前 label（手动/定时/消息刷新）
    "started_at": "",
    "finished_at": "",
    "last_result": "",
    "stop": False,
}
_LOG_RING = deque(maxlen=800)   # 供前端「日志」页展示的环形缓冲
_log_handler = None             # 挂到 root 的日志采集器（按 pathname 过滤本插件）


class _PlatformAIProxy:
    """让同步浏览器线程安全调用平台异步 ctx.ai。"""

    def __init__(self, ctx, loop):
        self._ai = ctx.ai
        self._loop = loop

    def is_available(self, capability: str = "text") -> bool:
        checker = getattr(self._ai, "is_available", None)
        if callable(checker):
            return bool(checker(capability))
        return bool(getattr(self._ai, "available", False))

    def chat(self, prompt: str, **kwargs) -> str:
        future = asyncio.run_coroutine_threadsafe(
            self._ai.chat(prompt=prompt, **kwargs),
            self._loop,
        )
        try:
            return str(future.result())
        except concurrent.futures.CancelledError as exc:
            raise RuntimeError("平台 AI 请求已取消") from exc


class _RingHandler(logging.Handler):
    """把 AWPulse `_core` 产生的日志（无论用哪个 logger）采集进环形缓冲，供 UI 展示。

    `_core` 按实例包名创建 logger；仅收集当前实例子包日志。
    """

    def __init__(self, logger_prefix: str, forward=None):
        super().__init__()
        self._logger_prefix = logger_prefix
        # 转发到 ctx.log，供平台内置日志视图展示。
        self._forward = forward

    def emit(self, record):
        try:
            if not record.name.startswith(self._logger_prefix + "."):
                return
            msg = record.getMessage()
            _LOG_RING.append("%s - %s - %s" % (
                datetime.fromtimestamp(record.created).strftime("%H:%M:%S"),
                record.levelname,
                msg,
            ))
            fwd = self._forward
            if fwd is not None:
                # ctx.log 不属于 _core logger 子树，不会再次捕获。
                fn = getattr(fwd, record.levelname.lower(), None) or fwd.info
                fn("%s", msg)
        except Exception:
            pass


def _effective_cfg(ctx) -> dict:
    """默认值 + 已保存配置合并（保存的覆盖默认）。"""
    cfg = {**DEFAULTS, **dict(ctx.config or {})}
    for key in (
        "ai_api_type", "ai_api_url", "ai_api_key", "ai_model",
        "ai_temperature", "ai_max_tokens", "ai_timeout", "ai_proxy",
    ):
        cfg.pop(key, None)
    if isinstance(cfg.get("proxy"), dict):
        cfg["proxy"] = {key: value for key, value in cfg["proxy"].items() if key != "use_for_ai"}
    # 容器内无显示器：无论用户如何配置，强制 headless。
    cfg["_activity"] = getattr(ctx, "record_activity", None)
    cfg["headless"] = True
    return cfg


def _data_root(ctx) -> str:
    root = str(ctx.data_dir)
    for sub in ("data", "logs", "debug", "novels", "posted"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    return root


def _storage_state_path(ctx) -> str:
    return os.path.join(str(ctx.data_dir), "data", "storage_state.json")


def _stats(ctx):
    """构造 StatsManager（读写 data_dir/data/stats.json）。"""
    from ._core.stats_manager import StatsManager
    return StatsManager(os.path.join(str(ctx.data_dir), "data", "stats.json"))


# ────────────────────────── 运行（整轮自动化） ──────────────────────────
def _run_bot_sync(cfg: dict, base: str) -> tuple[bool, str]:
    """同步执行整轮：登录 → 回复 → 签到 → 发帖。跑在 to_thread 里，不碰事件循环。"""
    from ._core.playwright_auto_bot import PlaywrightAutoBot
    bot = PlaywrightAutoBot(config=cfg, data_dir=base)
    bot.stop_flag = lambda: _RUN["stop"]
    if _RUN["task"] == "手动":
        def on_slider(waiting):
            _RUN["last_result"] = "正在自动处理官网登录验证码，完成后核验登录状态" if waiting else ""
        bot.on_login_slider = on_slider
    ok = bool(bot.run())
    return ok, getattr(bot, "login_failure", "")


async def _run(ctx, label: str) -> str:
    """执行一轮自动化并落地状态/通知。返回汇总文本。"""
    if _RUN["running"]:
        msg = "已有任务在运行中，忽略本次触发"
        ctx.log.warning("[AWPulse] %s(%s)", msg, label)
        _RUN["last_result"] = msg
        return msg
    cfg = _effective_cfg(ctx)
    if not cfg.get("username") or not cfg.get("password"):
        msg = "未配置论坛账号/密码，跳过"
        ctx.log.warning("[AWPulse] %s", msg)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _RUN.update(task=label, started_at=now, finished_at=now, last_result=msg)
        if cfg.get("notify", True):
            try:
                await asyncio.wait_for(
                    ctx.notify({"任务": label, "状态": "已跳过", "详情": msg}, level="warning", category="AWPulse", count_activity=False),
                    timeout=30,
                )
            except Exception as e:  # noqa: BLE001
                ctx.log.warning("[AWPulse] 跳过通知投递失败：%r", e)
        return msg

    base = _data_root(ctx)
    cfg["_platform_ai"] = _PlatformAIProxy(ctx, asyncio.get_running_loop())
    _RUN.update(running=True, task=label, stop=False,
                started_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                finished_at="", last_result="")
    ctx.log.info("[AWPulse] 开始运行(%s)", label)
    ok = False
    try:
        ok, login_failure = await asyncio.to_thread(_run_bot_sync, cfg, base)
    except Exception as e:  # noqa: BLE001
        ctx.log.error("[AWPulse] 运行异常：%s\n%s", e, traceback.format_exc())
        _RUN.update(running=False, finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    last_result="运行异常：%s" % e)
        if cfg.get("notify", True):
            try:
                await asyncio.wait_for(
                    ctx.notify({"状态": "运行异常", "详情": str(e)}, level="error", category="AWPulse", count_activity=False),
                    timeout=30,
                )
            except Exception:
                pass
        return "运行异常：%s" % e

    # 汇总今日统计
    try:
        st = _stats(ctx)
        today = st.get_today_stats()
        summary = ("📊 AWPulse · %s\n%s今日回复 %s，签到 %s\n本轮结果：%s" % (
            label,
            "" if ok else "⚠️ 部分步骤失败\n",
            today.get("reply_count", 0),
            "已签到" if today.get("checkin_success") else "未签到",
            "完成" if ok else "失败",
        ))
    except Exception:
        summary = "AWPulse · %s：%s" % (label, "完成" if ok else "失败")

    if not ok and login_failure:
        summary = f"AWPulse · {label}\n登录未完成：{login_failure}\n本轮未执行论坛任务"
    _RUN.update(running=False, finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                last_result=summary)
    ctx.update_config({"last_run": _RUN["finished_at"]})
    if cfg.get("notify", True):
        try:
            lines = [line.strip() for line in str(summary or "").splitlines() if line.strip()]
            rows = [
                {"项目": "状态" if index == 0 else f"详情 {index}", "内容": line}
                for index, line in enumerate(lines)
            ]
            await asyncio.wait_for(
                ctx.notify(
                    rows or [{"项目": "详情", "内容": "暂无内容"}],
                    level="success" if ok else "error",
                    category="AWPulse", count_activity=False,
                ),
                timeout=30,
            )
        except Exception as e:  # noqa: BLE001 - 通知失败不影响运行结果
            ctx.log.warning("[AWPulse] 结果通知投递失败（不影响运行）：%r", e)
    ctx.log.info("[AWPulse] 完成(%s)：%s", label, "成功" if ok else "失败")
    return summary


# ────────────────────────── 消息刷新（独立浏览器任务） ──────────────────────────
def _refresh_messages_sync(cfg: dict, base: str) -> dict:
    from ._core.playwright_auto_bot import PlaywrightAutoBot
    bot = PlaywrightAutoBot(config=cfg, data_dir=base)
    bot.stop_flag = lambda: _RUN["stop"]
    try:
        if not bot.setup_browser():
            return {"ok": False, "message": "浏览器启动失败"}
        logged = False
        if bot.is_cookie_valid():
            try:
                bot.page.goto(bot.base_url + "home.php?mod=space", wait_until="domcontentloaded")
                time.sleep(2)
                logged = bot.check_login_status()
            except Exception:
                return {"ok": False, "message": "会话核验异常，已保留原登录状态，请稍后重试"}
            if getattr(bot, "login_failure", ""):
                return {"ok": False, "message": bot.login_failure}
            if getattr(bot, "_visit_confirmation_failed", False):
                return {"ok": False, "message": "官方访问确认尚未完成，已保留原登录状态，请稍后重试"}
        if not logged and not bot.login():
            return {"ok": False, "message": getattr(bot, "login_failure", "") or "登录失败"}
        # get_messages 返回 {success, messages:[...], total, unread}（不是列表）
        res = bot.message_service.get_messages(max_count=20) if bot.message_service else {}
        if not isinstance(res, dict):
            res = {}
        msgs = res.get("messages", []) or []
        cache = {
            "messages": msgs,
            "total": res.get("total", len(msgs)),
            "unread": res.get("unread", 0),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(os.path.join(base, "data", "messages_cache.json"), "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
        return {"ok": True, "count": len(msgs), "unread": cache["unread"]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": str(e)}
    finally:
        bot.cleanup()


def _read_messages_cache(ctx) -> dict:
    path = os.path.join(str(ctx.data_dir), "data", "messages_cache.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"messages": [], "total": 0, "unread": 0, "timestamp": None}


# ────────────────────────── Cookie(storage_state) 管理 ──────────────────────────
def _cookie_status(ctx) -> dict:
    from ._core.session_state import session_status
    cfg = _effective_cfg(ctx)
    if cfg.get("username") and cfg.get("password"):
        return {"password_login": True, "exists": os.path.isfile(_storage_state_path(ctx)),
                "valid": False, "message": "账号密码登录，不使用已保存的会话"}
    return session_status(_storage_state_path(ctx), cfg["base_url"])


# ────────────────────────── 定时任务注册 ──────────────────────────
def _cron_specs(cfg: dict):
    """返回平台 ``schedule_cron`` 所需字段与中文任务名。"""
    expr = str(cfg.get("schedule_cron") or "").strip()
    if expr:
        parts = expr.split()
        if len(parts) != 5:
            raise ValueError("Cron 必须是五段表达式：分 时 日 月 星期")
        fields = dict(zip(("minute", "hour", "day", "month", "day_of_week"), parts))
        return [(fields, "色花堂自动化 · Cron (%s)" % expr)]
    times = cfg.get("schedule_times") or ([cfg.get("schedule_time")] if cfg.get("schedule_time") else [])
    specs = []
    seen = set()
    for t in times:
        try:
            hh, mm = str(t).split(":")[:2]
            hh, mm = int(hh), int(mm)
            if not (0 <= hh <= 23 and 0 <= mm <= 59) or (hh, mm) in seen:
                continue
            seen.add((hh, mm))
            specs.append((
                {"hour": hh, "minute": mm},
                "色花堂自动化 · 每日 %02d:%02d" % (hh, mm),
            ))
        except Exception:
            continue
    return specs






async def setup(ctx):
    global _log_handler
    _data_root(ctx)
    scheduled_jobs = []
    if hasattr(ctx, "pages"):
        ctx.pages.register("workspace", title="论坛工作台", component="./Workspace", icon="layout-dashboard", description="运行任务、查看回复记录和日志")
    if hasattr(ctx, "dashboard"):
        async def dashboard_results():
            def read_saved_stats():
                path = os.path.join(str(ctx.data_dir), "data", "stats.json")
                try:
                    with open(path, "rb") as stream:
                        content = stream.read(2 * 1024 * 1024 + 1)
                    if len(content) > 2 * 1024 * 1024:
                        return {}
                    value = json.loads(content)
                    return value if isinstance(value, dict) else {}
                except (OSError, ValueError, UnicodeError):
                    return {}
            stats = await asyncio.to_thread(read_saved_stats)
            today = stats.get("today") == datetime.now().strftime("%Y-%m-%d")
            def count(key):
                value = stats.get(key, 0) if today else 0
                return max(0, min(value, 1000000)) if type(value) is int else 0
            return {"metrics": [{"label": "今日回复", "value": count("reply_count"), "unit": "条"}, {"label": "今日发帖", "value": count("post_count"), "unit": "篇"}], "rows": [{"label": "运行状态", "value": "运行中" if _RUN["running"] else "空闲"}, {"label": "今日签到", "value": "已签到" if today and stats.get("checkin_success") is True else "未确认"}], "message": "仅读取本实例本地统计，不访问论坛，也不展示账号与消息正文。"}
        ctx.dashboard.register("forum-status", dashboard_results, title="AWPulse", refresh_interval=120)

    # 按实例的独立模块 logger 采集，不向进程 root logger 挂采集器。
    if _log_handler is None:
        package_logger = logging.getLogger(__package__ + "._core")
        package_logger.setLevel(logging.INFO)
        _log_handler = _RingHandler(logger_prefix=__package__ + "._core", forward=ctx.log)
        _log_handler.setLevel(logging.INFO)
        package_logger.addHandler(_log_handler)
        package_logger.propagate = False

        def _remove_handler():
            global _log_handler
            try:
                if _log_handler is not None:
                    package_logger.removeHandler(_log_handler)
            except Exception:
                pass
            finally:
                # 置空，保证下次启用能重新挂载采集器（否则重载后不再采日志）。
                _log_handler = None
        ctx.add_cleanup(_remove_handler)

    # ── 前端(Config.vue)用的后端接口 ──
    @ctx.on_api("/status", methods=["GET"])
    async def _api_status(req):
        cfg = _effective_cfg(ctx)
        out = {
            "running": _RUN["running"], "task": _RUN["task"],
            "started_at": _RUN["started_at"], "finished_at": _RUN["finished_at"],
            "last_result": _RUN["last_result"], "stop_requested": _RUN["stop"],
            "cookie": _cookie_status(ctx),
        }
        try:
            st = _stats(ctx)
            out["today"] = st.get_today_stats()
            out["user_info"] = st.get_user_info()
        except Exception:
            out["today"], out["user_info"] = {}, {}
        # 下次计划（仅展示配置文本）
        out["schedule"] = cfg.get("schedule_cron") or "、".join(cfg.get("schedule_times") or [])
        next_runs = []
        for job in scheduled_jobs:
            next_run = getattr(job, "next_run_time", None)
            if next_run is not None:
                next_runs.append(next_run.strftime("%Y-%m-%d %H:%M:%S"))
        out["next_runs"] = next_runs
        return out

    @ctx.on_api("/run", methods=["POST"])
    async def _api_run(req):
        # 整轮跑分钟级：改后台任务，立即返回；结果走通知 + 状态落地，日志见「日志」页。
        if _RUN["running"]:
            return {"ok": False, "message": "已有任务在运行中"}

        async def _bg():
            try:
                await _run(ctx, "手动")
            except Exception as e:  # noqa: BLE001
                ctx.log.error("[AWPulse] 手动运行后台异常：%s\n%s", e, traceback.format_exc())
            finally:
                if _RUN["running"]:
                    _RUN.update(
                        running=False,
                        finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        last_result=_RUN["last_result"] or "任务已结束或被平台取消",
                    )
        ctx.create_task(_bg(), name="AWPulse 手动运行")
        return {"ok": True, "started": True,
                "message": "已在后台开始运行。可在「运行状态 / 日志」查看进度，完成后推送通知。"}

    @ctx.on_api("/stop", methods=["POST"])
    async def _api_stop(req):
        if not _RUN["running"]:
            return {"ok": True, "message": "当前没有运行中的任务"}
        _RUN["stop"] = True
        return {"ok": True, "message": "已请求停止，将在当前步骤结束后停下"}

    @ctx.on_api("/stats", methods=["GET"])
    async def _api_stats(req):
        try:
            st = _stats(ctx)
            return {
                "ok": True, "all": st.get_all_stats(),
                "today": st.get_today_stats(), "ai": st.get_ai_stats(),
                "user_info": st.get_user_info(),
            }
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": str(e)}

    @ctx.on_api("/posts", methods=["GET"])
    async def _api_posts(req):
        try:
            return {"ok": True, "items": _stats(ctx).get_all_posts(limit=100)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "items": [], "message": str(e)}

    @ctx.on_api("/replies", methods=["GET"])
    async def _api_replies(req):
        try:
            return {"ok": True, "items": _stats(ctx).get_all_replies(limit=100)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "items": [], "message": str(e)}

    @ctx.on_api("/messages", methods=["GET"])
    async def _api_messages(req):
        return {"ok": True, **_read_messages_cache(ctx)}

    @ctx.on_api("/messages/refresh", methods=["POST"])
    async def _api_messages_refresh(req):
        cfg = _effective_cfg(ctx)
        if not cfg.get("username") or not cfg.get("password"):
            return {"ok": False, "message": "未配置论坛账号/密码"}
        if _RUN["running"]:
            return {"ok": False, "message": "有任务运行中，请稍后再刷新消息"}
        try:
            return await asyncio.to_thread(_refresh_messages_sync, cfg, _data_root(ctx))
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": str(e)}

    @ctx.on_api("/logs", methods=["GET"])
    async def _api_logs(req):
        return {"ok": True, "lines": list(_LOG_RING)}

    @ctx.on_api("/logs/clear", methods=["POST"])
    async def _api_logs_clear(req):
        _LOG_RING.clear()
        return {"ok": True}

    @ctx.on_api("/cookie/check", methods=["GET"])
    async def _api_cookie_check(req):
        return {"ok": True, **_cookie_status(ctx)}

    @ctx.on_api("/cookie/import", methods=["POST"])
    async def _api_cookie_import(req):
        data = req.json or {}
        raw = data.get("storage_state") or data.get("content")
        if not raw:
            return {"ok": False, "message": "请粘贴 storage_state JSON 内容"}
        try:
            obj = raw if isinstance(raw, dict) else json.loads(raw)
            if not isinstance(obj, dict) or not isinstance(obj.get("cookies"), list) or not obj["cookies"]:
                return {"ok": False, "message": "内容不是有效的 storage_state（缺少 cookies）"}
            path = _storage_state_path(ctx)
            from ._core.session_state import write_state
            write_state(path, obj)
            return {"ok": True, "message": "已导入 %d 个 cookie" % len(obj.get("cookies", []))}
        except Exception:
            return {"ok": False, "message": "无法导入登录状态，请检查 storage_state 格式和保存目录"}

    @ctx.on_api("/cookie/delete", methods=["POST"])
    async def _api_cookie_delete(req):
        path = _storage_state_path(ctx)
        try:
            if os.path.exists(path):
                os.remove(path)
            return {"ok": True, "message": "已删除登录状态"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": str(e)}

    # ── 定时任务 ──
    # 注意：必须把「协程函数」交给 ctx.schedule（AsyncIOScheduler 会在事件循环里 await 它）。
    # 不能用 lambda: asyncio.create_task(...)——同步回调会在线程池里跑，那里没有运行中的事件
    # 循环，create_task 会抛 "no running event loop"，任务看似注册了却永远不触发。
    async def _scheduled_run():
        ctx.log.info("[AWPulse] 定时任务已触发")
        if _RUN["running"]:
            ctx.log.warning("[AWPulse] 已有任务运行，跳过本次定时触发")
            return

        async def _bg():
            try:
                await _run(ctx, "定时")
            finally:
                # 即使平台取消后台任务，也不能让 Vue 状态永久停留在“运行中”。
                if _RUN["running"]:
                    _RUN.update(
                        running=False,
                        finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        last_result=_RUN["last_result"] or "任务已结束或被平台取消",
                    )

        ctx.create_task(_bg(), name="AWPulse 定时运行")
        ctx.log.info("[AWPulse] 定时任务已投递后台执行")

    cfg = _effective_cfg(ctx)
    specs = []
    try:
        specs = _cron_specs(cfg)
    except Exception as e:  # noqa: BLE001
        ctx.log.error("[AWPulse] 定时表达式无效：%r", e)
    for fields, name in specs:
        scheduled_jobs.append(ctx.schedule_cron(name, _scheduled_run, **fields))
    if specs:
        ctx.log.info(
            "[AWPulse] 已注册 %d 个定时任务：%s",
            len(specs), "、".join(n for _, n in specs),
        )
    else:
        ctx.log.warning("[AWPulse] 未注册定时任务：Cron 与每日时刻均为空或格式无效")


async def teardown(ctx):
    _RUN["stop"] = True

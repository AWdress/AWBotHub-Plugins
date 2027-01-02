"""AI 福利快讯 · 官方公告与开发者动态。"""

__plugin__ = {
    "id": "ai_perks", "name": "AI 福利快讯", "version": '1.0.9',
    "author": "AWdress", "scope": "bot", "instance_mode": "shared",
    "plugin_api_version": 2, "render_mode": "schema", "default_enabled": False,
    "description": "监测 AI 官方活动公告及免费开发者动态 RSS，平台 AI 提炼重置、加量和补偿快讯，由 Bot 发布。",
    "changelog": (
        'v1.0.9 补充 Bot 入群和发布权限提示\n'
        '- 配置页说明群组、频道和置顶所需权限，目标解析失败时提示核对 Bot 和目标 ID\n'
        '\n'
        'v1.0.8 补查其他产品的额度活动\n'
        '- 启动日志和来源记录显示监控产品、活动类型及未选产品\n'
        '- 补读 Claude 活动与 DeepSeek 公告正文，分别判断 Claude 手动重置和双倍用量截止时间\n'
        '- 补充六个产品明确重置声明的识别，排除例行刷新和密码重置\n'
        '\n'
        'v1.0.7 补查开发者动态与重置进展\n'
        '- 扩大 RSS 历史读取范围，跨批次保留同账号前文，记录中可查看近 7 天重置线索\n'
        '- 识别按下按钮、分批生效和另行安排重置等表述，推测进展单独标记\n'
        '- 手动检查显示未到期来源和下次可查时间，检查摘要仅统计本轮抓取\n'
        '\n'
        'v1.0.6 修复开发者重置公告漏报\n'
        '- 新增免费 RSS 备用通道，旧动态滞后时检查其他来源，排除引用内容\n'
        '- 补识别明确重置短帖，升级后重查已有来源近 48 小时的遗漏，不重复投递已记录活动\n'
        '\n'
        'v1.0.5 显示平台 AI 失败原因\n'
        '- 按平台错误分类显示认证、权限、限流、协议、响应及 HTTP 状态，不再只显示异常名\n'
        '- 来源记录保留识别失败原因和重试时间，同批重复警告合并\n'
        '- 不输出上游原始错误或凭据，保留候选、退避和原有 AI 调用参数\n'
        '\n'
        'v1.0.4 补齐运行进度日志\n'
        '- 启用时显示来源数、抓取周期和目标数量，正常抓取无新活动也记录摘要\n'
        '- 显示各来源读取、过滤、基线、退避及 AI 识别、发布、更新和提醒结果\n'
        '- 未到期空轮保持静默，不输出凭据、公告正文或目标标识\n'
        '\n'
        'v1.0.3 修复连续重置与短动态漏报\n'
        '- 同账号近期明确重置公告辅助识别间接表述，校验本条及前文证据\n'
        '- 不同日期的新重置分开记录，升级后一次性重查最近 48 小时已读开发者动态\n'
        '- 增加 Claude 开发者 RSS 备用通道，显示来源最新动态时间\n'
        '\n'
        'v1.0.2 调度与活动提醒适配\n'
        '- 公告抓取按配置周期注册；活动提醒和待处理队列按实际到期时间等待\n'
        '- 未配置目标不注册空任务，无变化不刷 INFO 日志，保留来源错误、退避和投递防重\n'
        '\n'
        'v1.0.1 内置免费开发者动态 RSS\n'
        '- 默认监测 thsottiaux、bcherny，无需 X API Token；内置来源和故障切换，标注第三方转发\n'
        '- thsottiaux 同时覆盖 ChatGPT 与 Codex，显示基线、覆盖范围和检查摘要\n'
        '- 保留官方公告及可选付费 X 接口，不保证第三方 RSS 完整、及时或长期可用\n'
        '\n'
        'v1.0.0 首次发布\n'
        '- 支持八个产品、官方公告及可选 X 来源\n'
        '- 首次建立基线、不补发旧闻，支持跨来源合并、编辑、置顶和起止提醒'
    ),
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/ai_perks/icon.svg",
    "tags": ["AI", "福利", "额度重置", "Telegram Bot"],
    "requirements": ["beautifulsoup4>=4.12"],
    "resources": {"timeout_seconds": 240, "max_concurrency": 2, "max_background_tasks": 1},
    "config_schema": {
        "targets": {"label": "群组或频道", "type": "text", "default": "", "cols": 12,
                    "help": "请先将所选 Bot 拉进群并允许发言。发到频道时，请将 Bot 设为管理员并授予发布消息权限。每行填写一个负数 ID 或公开的 @用户名。",
                    "section": "发布", "order": 1},
        "pin": {"label": "静默置顶快讯", "type": "boolean", "default": False,
                "help": "群组需授予 Bot 置顶消息权限，频道需授予编辑消息权限。",
                "section": "发布", "order": 2},
        "start_min": {"label": "开始前提醒（分钟，0 关闭）", "type": "number", "default": 30,
                      "min": 0, "max": 1440, "step": 1, "section": "发布", "order": 3},
        "end_min": {"label": "结束前提醒（分钟，0 关闭）", "type": "number", "default": 60,
                    "min": 0, "max": 1440, "step": 1, "section": "发布", "order": 4},
        "products": {"label": "产品", "type": "multiselect", "section": "监控范围", "order": 10,
                     "default": ["chatgpt", "codex", "claude", "gemini", "grok", "cursor", "copilot", "deepseek"],
                     "options": [{"value": "chatgpt", "label": "ChatGPT"}, {"value": "codex", "label": "Codex"},
                                 {"value": "claude", "label": "Claude / Claude Code"},
                                 {"value": "gemini", "label": "Gemini"}, {"value": "grok", "label": "Grok"},
                                 {"value": "cursor", "label": "Cursor"}, {"value": "copilot", "label": "GitHub Copilot"},
                                 {"value": "deepseek", "label": "DeepSeek"}]},
        "kinds": {"label": "活动", "type": "multiselect", "section": "监控范围", "order": 11,
                  "default": ["reset", "boost", "free", "credit"],
                  "options": [{"value": "reset", "label": "临时重置"}, {"value": "boost", "label": "限时加量"},
                              {"value": "free", "label": "限免与折扣"}, {"value": "credit", "label": "补偿与赠额"}]},
        "interval": {"label": "公告检查间隔（分钟）", "type": "number", "default": 15,
                     "min": 5, "max": 180, "step": 1, "section": "监控范围", "order": 12},
        "rss_enabled": {"label": "免费开发者动态（RSS）", "type": "boolean", "default": True,
                        "help": "内置 thsottiaux、bcherny 来源，无需 Token；第三方转发可能延迟或漏报。",
                        "section": "监控范围", "order": 13},
        "x_enabled": {"label": "监测官方及开发者 X 动态", "type": "boolean", "default": False,
                      "help": "X API 可能按量收费，启用后最短每 30 分钟查询一次。",
                      "section": "X（可选）", "order": 20},
        "x_token": {"label": "X API Bearer Token", "type": "password", "secret": True,
                    "show_if": {"x_enabled": True}, "section": "X（可选）", "order": 21},
        "check": {"label": "立即检查并发布", "type": "action", "action": "check",
                  "section": "运行", "order": 30},
        "status": {"label": "查看来源和发布记录", "type": "action", "action": "status",
                   "section": "运行", "order": 31},
    },
}


PRODUCTS, KINDS = (
    {o["value"]: o["label"] for o in __plugin__["config_schema"][k]["options"]}
    for k in ("products", "kinds")
)


async def setup(ctx):
    from .core import Monitor, coverage
    monitor = Monitor(ctx)
    await monitor.load()
    ctx.log.info("AI 福利快讯 v%s 已加载：待识别 %d 条，已有活动 %d 条",
                 __plugin__["version"], len(monitor.state["queue"]), len(monitor.state["events"]))
    ctx.action("check", monitor.manual)
    ctx.action("status", monitor.status, read_only=True)
    if getattr(getattr(ctx, "dashboard", None), "register", None):
        ctx.dashboard.register("overview", monitor.overview, title="AI 福利快讯",
                               default_size={"w": 4, "h": 6}, min_size={"w": 3, "h": 4},
                               refresh_interval=120)
    try:
        from .core import options
        cfg = options(ctx.config)
    except (ValueError, TypeError):
        ctx.log.info("AI 福利快讯 定时监控未启动：配置格式有误，修正后保存并重载")
        await monitor.blocked("请检查群组、频道及监控范围；保存后重载插件")
        return
    if not cfg["targets"] or not cfg["products"] or not cfg["kinds"]:
        ctx.log.info("AI 福利快讯 定时监控未启动：缺少目标或监控范围，配置后保存并重载")
        await monitor.blocked("请先选择产品、活动类型并填写目标群组或频道；保存后重载插件")
        return
    sources = monitor.selected_sources(cfg)
    ctx.log.info("AI 福利快讯 %s", coverage(cfg))
    if sources:
        interval = min(max(source.floor, cfg["interval"]) for source in sources)
        ctx.schedule_interval("公告与动态抓取", monitor.tick, seconds=interval * 60)
        ctx.log.info("AI 福利快讯 定时监控已注册：来源 %d 个，目标 %d 个，抓取调度周期 %d 分钟；"
                     "各来源遵守自身最短间隔和失败退避，首轮等待调度或点击立即检查",
                     len(sources), len(cfg["targets"]), interval)
    ctx.add_cleanup(monitor.close)
    monitor.task = ctx.create_task(monitor.wait_for_work(), name="ai-perks-activity-deadline")

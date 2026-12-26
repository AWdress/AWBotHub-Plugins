"""AI 福利快讯 · 只监测官方公开活动。"""

__plugin__ = {
    "id": "ai_perks", "name": "AI 福利快讯", "version": "1.0.0",
    "author": "AWdress", "scope": "bot", "instance_mode": "shared",
    "plugin_api_version": 2, "render_mode": "schema", "default_enabled": False,
    "description": "监测 AI 官方临时重置、限时加量和补偿公告，平台 AI 提炼中文快讯，由 Bot 发布至群组或频道。",
    "changelog": "v1.0.0 首次发布\n- 支持八个产品、官方公告及可选 X 来源\n- 首次建立基线、不补发旧闻，支持跨来源合并、编辑、置顶和起止提醒",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/ai_perks/icon.svg",
    "tags": ["AI", "福利", "额度重置", "Telegram Bot"],
    "requirements": ["beautifulsoup4>=4.12"],
    "resources": {"timeout_seconds": 240, "max_concurrency": 2, "max_background_tasks": 0},
    "config_schema": {
        "targets": {"label": "群组或频道", "type": "text", "default": "", "cols": 12,
                    "help": "每行一个负数 ID 或 @频道名。首次检查只记录已有公告。",
                    "section": "发布", "order": 1},
        "pin": {"label": "静默置顶快讯", "type": "boolean", "default": False,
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
    from .core import Monitor
    monitor = Monitor(ctx)
    await monitor.load()
    ctx.action("check", monitor.manual)
    ctx.action("status", monitor.status, read_only=True)
    if getattr(getattr(ctx, "dashboard", None), "register", None):
        ctx.dashboard.register("overview", monitor.overview, title="AI 福利快讯",
                               default_size={"w": 4, "h": 6}, min_size={"w": 3, "h": 4},
                               refresh_interval=120)
    ctx.schedule_interval("AI 福利快讯", monitor.tick, seconds=60)

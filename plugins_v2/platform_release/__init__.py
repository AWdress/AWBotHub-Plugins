"""通过平台 Telegram Bot 发布更新、回复文档问题并收取问题反馈。"""

__plugin__ = {
    "id": "platform_release",
    "name": "开发者助手",
    "version": '0.2.1',
    "author": "AWdress",
    "scope": "bot",
    "instance_mode": "shared",
    "plugin_api_version": 2,
    "render_mode": "schema",
    "default_enabled": False,
    "description": "使用平台 Telegram Bot 发布最新版本并置顶，同版本变动编辑原公告；支持常用主题关键词、内置 Wiki 简答、可选平台 AI 群聊识别答疑、自定义关键词到期双删和问题反馈。",
    "changelog": "v0.0.9 平台扩展接口适配\n- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n\n"
              "v0.0.8\n- 平台发布迁移到 AWBotHub，文档来源改用官方 main/docs/guide，更新品牌与仓库链接\n- 保留旧发布与消息记录，精确迁移旧仓库缓存并失效旧接口 ETag；同版本编辑原公告，不重发\nv0.0.7\n- 同步 2026-11-03 官方 v2.0.2.7 Wiki，内置 12 篇文档、80 条简明问答\n- 新增系统助手配对、图片语音、预约、修改确认、源码排障与能力边界问答\n- 更新快捷入口、内存回收、匿名统计、企微文件回传和开放 API 说明，避免通用 Bot/AI 答案抢占系统助手问题\nv0.0.6\n- 同版本发布标题或正文更新时编辑原公告，不重复发送或置顶\n- 分段正文逐段同步并保存进度，失败或重启后继续编辑，保留旧发布记录\n- 缩短正文时替换过期续段，后续内容增加优先复用原消息\nv0.0.5\n- 群内直接提问，不必输入命令或 @Bot；识别口语求助和故障描述\n- 区分 Cookie 同步失败、Bot 收不到通知和企微接收图片等问题，优先给出对应排障要点\n- 保留 49 条问答、11 篇手册离线简答及来源链接，不额外请求 Wiki 或调用 AI\nv0.0.4\n- 关键词回复到期同时清理 Bot 答复和触发消息，Wiki 问题与反馈原文保留\n- 内置 49 条有来源的简明问答，覆盖 11 个文档领域，不再粘贴长篇原文\n- 支持别称、短句以及 /wiki、/问答、@当前Bot 提问，不调用网络或 AI 作答\n- 无删除权限等明确拒绝停止重试，网络与限流错误退避处理\nv0.0.3\n- 更名开发者助手，保留发布缓存和原有发布设置\n- 新增自定义关键词回复，内置 v2.0.1.6 手册的 11 篇文档，离线检索原文与来源链接\n- 问答不请求 GitHub Wiki，手册随插件升级更新\n- 新增 #bug反馈 通知平台主人，不规范时提示填写方式\n- 临时答复支持延迟删除、持久队列与重启恢复，不删除公告和用户原文\nv0.0.2\n- 新增包含预发行版开关，按发布时间只选最新一条，草稿不发送\n- 分页及条件缓存按接口隔离，切换版本类型不回发旧版\n- 通知标注预发行版，同一发布转为正式版不重复发送，兼容原缓存\nv0.0.1 首次发布\n- 使用平台 Telegram Bot 发布最新正式版本并置顶\n- 持久化缓存及逐目标防重，默认关闭自动检查，检查间隔 15 分钟",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/platform_release/icon.svg?v=0.0.8",
    "tags": ["开发者助手", "版本更新", "Telegram Bot", "Wiki问答"],
    "requirements": ["Pillow>=10.0"],
    "resources": {"timeout_seconds": 300, "max_concurrency": 4, "max_background_tasks": 2},
    "config_schema": {
        "message_style": {
            "type": "select", "default": "poster", "label": "消息样式",
            "enum": ["poster", "receipt"],
            "options": [{"value": "poster", "label": "典藏海报"}, {"value": "receipt", "label": "简洁票据"}],
            "section": "发布设置", "order": 5,
        },
        "auto_check": {
            "type": "boolean", "default": False, "label": "自动检查最新版本",
            "help": "只发布最新版本；同版本有变动时编辑原公告，不补发历史。",
            "section": "发布设置", "order": 1,
        },
        "include_prereleases": {
            "type": "boolean", "default": False, "label": "包含预发行版",
            "section": "发布设置", "order": 2,
        },
        "targets": {
            "type": "text", "default": "", "label": "发到哪些群组或频道",
            "help": "每行一个群组／频道 ID 或 @用户名，不支持私聊。Bot 需有发送及置顶权限；频道需有发布及编辑权限。",
            "section": "发布设置", "cols": 12, "order": 3,
        },
        "check_interval": {
            "type": "number", "default": 15, "min": 5, "max": 1440, "step": 1,
            "label": "检查间隔（分钟）",
            "section": "发布设置", "order": 4,
        },
        "run_now": {
            "type": "action", "action": "run_now", "label": "检查并发布最新版本",
            "section": "发布设置", "order": 10,
        },
        "show_status": {
            "type": "action", "action": "show_status", "label": "查看发布记录",
            "section": "发布设置", "order": 11,
        },
        "retry_uncertain": {
            "type": "action", "action": "retry_uncertain", "danger": True,
            "label": "确认未发送并重试",
            "help": "先到目标会话确认未收到。网络中断时可能已送达，直接重试会重复发送。",
            "section": "发布设置", "order": 12,
        },
        "reformat_existing": {
            "type": "action", "action": "reformat_existing", "label": "更新已发布公告格式",
            "help": "仅修改有记录的原公告，不补发；版本、图片和置顶不变。",
            "section": "发布设置", "order": 13,
        },
        "last_result": {
            "type": "info", "default": "尚未检查", "label": "检查结果与发布记录",
            "help": "按钮使用已保存配置；执行后重新打开本页查看结果。",
            "section": "发布设置", "cols": 12, "order": 20,
        },
        "keyword_enabled": {
            "type": "boolean", "default": False, "label": "启用关键词回复",
            "section": "关键词回复", "order": 30,
        },
        "keyword_rules": {
            "type": "list", "label": "关键词与回复内容", "item_label": "回复规则",
            "default": [
                {"keywords": "最新版本,版本", "match": "exact", "reply": "当前最新版本：{version}\n{release_url}"},
                {"keywords": "帮助", "match": "exact", "reply": "使用文档：{wiki_url}\n提交问题请以 #bug反馈 开头，并说明版本、操作步骤和报错。"},
            ],
            "help": "命中首条即停止。可用变量：{version} 版本号、{release_url} 发布链接、{wiki_url} 文档链接。",
            "fields": {
                "keywords": {
                    "type": "string", "default": "", "label": "关键词",
                    "help": "多个词用逗号分隔，如：最新版本,版本。",
                },
                "match": {
                    "type": "select", "default": "exact", "label": "匹配方式",
                    "options": [{"value": "exact", "label": "完全一致"}, {"value": "contains", "label": "包含关键词"}],
                },
                "reply": {
                    "type": "text", "default": "", "label": "回复内容",
                    "help": "纯文本，可换行；不解析 HTML 或 Markdown。",
                },
            },
            "section": "关键词回复", "cols": 12, "order": 31,
        },
        "wiki_enabled": {
            "type": "boolean", "default": False, "label": "启用 Wiki 问答",
            "help": "群内直接提问即可；使用内置手册，随插件升级更新。自定义关键词优先。",
            "section": "Wiki问答", "order": 40,
        },
        "refresh_wiki": {
            "type": "action", "action": "refresh_wiki", "label": "重新读取内置文档",
            "help": "仅重新读取本地手册，不下载新内容。重新打开本页查看状态。",
            "section": "Wiki问答", "order": 41,
        },
        "wiki_status": {
            "type": "info", "default": "内置手册：v2.0.4.5（13篇）", "label": "内置手册状态",
            "section": "Wiki问答", "cols": 12, "order": 42,
        },
        "ai_enabled": {
            "type": "boolean", "default": False, "label": "启用 AI 智能答疑",
            "help": "需配置平台 AI 并授权本插件。仅分析本地问答未命中的提问；候选文字与文档会发送给模型服务商，请勿发送敏感信息。",
            "section": "AI智能答疑", "cols": 12, "order": 43,
        },
        # update_config merges; empty retired keys can remain in saved forms.
        # Keep schema tombstones so strict saves and secret masking still work.
        # No defaults: fresh installs do not create independent AI settings.
        "ai_base_url": {
            "type": "password", "secret": True, "readonly": True, "label": "旧版 AI 接口（已停用）",
            "show_if": {"ai_enabled": "__retired__"},
            "help": "仅兼容历史配置，启动即清空，不参与 AI 请求。",
            "section": "AI智能答疑", "order": 44,
        },
        "ai_api_key": {
            "type": "password", "secret": True, "readonly": True, "label": "旧版 AI 密钥（已停用）",
            "show_if": {"ai_enabled": "__retired__"},
            "help": "仅兼容历史配置，启动即清空，不参与 AI 请求。",
            "section": "AI智能答疑", "order": 45,
        },
        "ai_model": {
            "type": "password", "secret": True, "readonly": True, "label": "旧版 AI 模型（已停用）",
            "show_if": {"ai_enabled": "__retired__"},
            "help": "仅兼容历史配置，启动即清空，不参与 AI 请求。",
            "section": "AI智能答疑", "order": 46,
        },
        "ai_requests_per_minute": {
            "type": "number", "default": 12, "min": 1, "max": 120, "step": 1,
            "label": "每分钟最多分析消息数",
            "help": "所有回复会话共用；分析后未回复的消息也可能计费。",
            "section": "AI智能答疑", "order": 47,
        },
        "ai_timeout_seconds": {
            "type": "number", "default": 30, "min": 5, "max": 90, "step": 1,
            "label": "AI 请求超时（秒）",
            "section": "AI智能答疑", "order": 48,
        },
        "ai_max_tokens": {
            "type": "number", "default": 500, "min": 128, "max": 1500, "step": 1,
            "label": "AI 输出 Token 上限",
            "help": "仅限制输出，不限制输入计费。",
            "section": "AI智能答疑", "order": 49,
        },
        "bug_feedback_enabled": {
            "type": "boolean", "default": False, "label": "启用问题反馈",
            "help": "以 #bug反馈 开头，私聊通知平台主人；勿附密码或密钥。需设置 Bot 私聊接收人，对方先向 Bot 发送 /start。",
            "section": "问题反馈", "cols": 12, "order": 50,
        },
        "reply_chats": {
            "type": "text", "default": "", "label": "在哪些群组回复",
            "help": "每行一个负数群组 ID 或 @用户名；留空沿用发布群组，讨论群单独填写。Bot 需为管理员，或关闭 Privacy Mode 后重新加群，才能收到普通消息。",
            "section": "回复范围与清理", "cols": 12, "order": 60,
        },
        "reply_delete_seconds": {
            "type": "number", "default": 60, "min": 0, "max": 86400, "step": 1,
            "label": "回复保留时间（秒）",
            "help": "到期删除临时答复；关键词触发原消息及其附件也会删除，无法恢复，需 Bot 删除权限。Wiki 问题、反馈原文和公告保留。0 仅停止新增删除任务。",
            "section": "回复范围与清理", "order": 61,
        },
        "reply_cooldown": {
            "type": "number", "default": 15, "min": 3, "max": 300, "step": 1,
            "label": "同一用户回复间隔（秒）",
            "section": "回复范围与清理", "order": 62,
        },
    },
}


async def setup(ctx):
    from .core import setup as setup_core

    await setup_core(ctx)

__plugin__["changelog"] = "v0.1.0 单条海报图文\n- 新发布公告使用单张海报、原文链接并置顶；同版本更新编辑原图，历史文本公告不重发。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = "v0.1.1 优化发布说明排版\n- 海报下方更新说明保留简介、空行和分条列表，支持粗体、代码及安全链接\n- 按单条图注实际容量保留内容，超长时明确节选并保留 GitHub 发布详情\n- 海报样式不变，同版本仅编辑原消息，不重复发布或置顶\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.2 更新已发布公告格式\n- 新增手动更新已发布公告格式按钮，按当前配置和发送记录原地整理正文\n- 保留原版本、图片、消息 ID 和置顶，不发送新公告、不补发续段\n- 仅处理仍有记录的当前 Bot 与目标；记录缺失或原消息已删除时明确提示\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.3 更新内置 Wiki 与问答\n- 同步 2026-12-08 官方 v2.0.4.5 手册，内置 13 篇文档并校验来源提交及内容完整性\n- 更新简明问答，新增插件分身、功能页、仪表盘、透明主题和系统授权等说明\n- 校正浏览器、跨设备偏好和系统助手入口，继续离线回答并保留旧文档链接兼容\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.4 修复插件市场安装\n- 系统授权文档改用安全英文文件名，解决市场安装与更新的路径校验失败\n- 保留官方中文 Wiki 链接、文档原文和完整性校验，不修改平台安全规则\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.5 修复文档关键词触发\n- 群内直接发送文档、开发文档及明确索要文档的短句即可获取官方入口\n- 使用文档提供官网、Wiki 和部署教程，开发文档提供入门、指南、规范与 UI 工具箱链接\n- 保留自定义关键词优先、Wiki 开关、回复范围、冷却防重与原消息保留，不请求在线文档\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.6 扩展关键词与可选 AI 群聊答疑\n- 补齐常见主题别称、短关键词和口语提问，本地命中优先并保留简短来源回复\n- 新增独立 AI 接口、模型和敏感密钥配置，识别允许群组中的自然提问并根据内置 Wiki 作答\n- AI 默认关闭，不传历史或附件；提供每分钟限额、有限队列、超时、错误退避和停用取消\n- 保留 Bot 身份、群组范围、授权与资源检查、冷却防重和问题原文，闲聊及其他 Bot 命令不接管\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.7 AI 答疑接入平台服务\n- 统一使用平台 AI 文本能力及插件权限，模型和密钥由平台管理，无需独立配置接口\n- 移除独立接口、模型和密钥设置，启动时清空旧配置，不保留备用直连\n- 发送前复检平台 AI 可用权限，保留本地 Wiki 优先、限额、超时、取消与防重复回复\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v0.1.8 修复旧版 AI 配置保存\n- 保留隐藏的旧字段兼容声明，修复升级后提示包含未声明配置项\n- 旧接口、模型与密钥仍在启动时清空，清理前按敏感字段遮罩，新安装不创建旧配置\n- 不恢复独立 AI 设置或直连接口，智能答疑继续使用平台 AI 与权限\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.1.9 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.2.0 同步官方 Wiki 开发文档\n- 同步 2026-12-09 官方 Wiki，更新开发入门及故障排查原文与完整性校验\n- 开发文档回复统一使用插件开发规范、UI 工具箱与命令响应优化章节入口\n- 保留 13 篇本地手册、103 条简明问答及平台 AI 答疑，不增加在线 Wiki 请求\n\n' + __plugin__["changelog"]
__plugin__["changelog"] = 'v0.2.1 更新官方手册与问答\n- 同步 2026-12-30 官方 v2.0.5.5 Wiki，校验 13 篇原文及固定来源提交\n- 更新 Telegram 登录、浏览器通道与仪表板入口，新增活动统计、仓库发现、实时日志和浏览器 SDK 问答\n- 内置 107 条有来源的简明问答，关键词和平台 AI 共用新手册，不增加在线 Wiki 请求\n\n' + __plugin__["changelog"]

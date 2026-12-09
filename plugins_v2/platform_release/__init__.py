"""通过平台 Telegram Bot 发布更新、回复文档问题并收取问题反馈。"""

__plugin__ = {
    "id": "platform_release",
    "name": "开发者助手",
    "version": "0.1.8",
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
            "help": "图片仅显示顶部摘要，更新节选保留在同条消息图注，完整发布说明通过 GitHub 原文链接查看。",
        },
        "auto_check": {
            "type": "boolean", "default": False, "label": "自动检查最新版本",
            "help": "默认关闭。开启并保存后按下方间隔检查；首次发布所选类型中的最新版本。同版本的标题或正文修改后编辑原公告，不重复发送；不补发历史。",
            "section": "发布设置", "order": 1,
        },
        "include_prereleases": {
            "type": "boolean", "default": False, "label": "包含预发行版",
            "help": "默认关闭，只检查正式版。开启后从正式版和预发行版中按发布时间选最新一条；不发送草稿、不补历史。关闭后若正式版更旧，也不会回发旧版。",
            "section": "发布设置", "order": 2,
        },
        "targets": {
            "type": "text", "default": "", "label": "发到哪些群组或频道",
            "help": "每行填写一个群组/频道 ID（例如 -1001234567890）或公开用户名（例如 @your_channel）。不支持用户私聊。先把平台 Bot 加入目标；群组需发送消息、置顶权限，频道需发布消息、编辑消息权限（用于置顶）。发送后固定置顶首条。",
            "section": "发布设置", "cols": 12, "order": 3,
        },
        "check_interval": {
            "type": "number", "default": 15, "min": 5, "max": 1440, "step": 1,
            "label": "每隔多少分钟检查",
            "help": "默认 15 分钟，每天最多约 96 次检查；可设 5～1440 分钟。使用缓存及 GitHub 条件请求，无变化不发消息，不持续占用浏览器。关闭自动检查后不创建定时任务。",
            "section": "发布设置", "order": 4,
        },
        "run_now": {
            "type": "action", "action": "run_now", "label": "检查并发布最新版本",
            "help": "使用已保存的配置。未收到最新版本的目标会发送公告；同版本标题或正文变化时编辑原消息，保留首条消息和置顶；置顶失败时只补置顶。执行后关闭并重新打开配置页，在下方查看具体结果。",
            "section": "发布设置", "order": 10,
        },
        "show_status": {
            "type": "action", "action": "show_status", "label": "查看发布记录",
            "help": "读取缓存、各目标发布和置顶状态，不发送消息；执行后关闭并重新打开配置页，在下方查看具体结果。",
            "section": "发布设置", "order": 11,
        },
        "retry_uncertain": {
            "type": "action", "action": "retry_uncertain", "danger": True,
            "label": "确认未发送并重试",
            "help": "仅在目标群/频道核对确实未收到后使用；网络中断可能实际已发送，盲目重试会重复。只恢复发送结果不明确的目标，不清除成功记录。执行后关闭并重新打开配置页查看具体结果。",
            "section": "发布设置", "order": 12,
        },
        "reformat_existing": {
            "type": "action", "action": "reformat_existing", "label": "更新已发布公告格式",
            "help": "更新当前目标中仍有发送记录的原公告；不补发、不换版本，图片和置顶不变。记录缺失或消息已删除则无法更新。",
            "section": "发布设置", "order": 13,
        },
        "last_result": {
            "type": "info", "default": "尚未检查", "label": "检查结果与发布记录",
            "section": "发布设置", "cols": 12, "order": 20,
        },
        "keyword_enabled": {
            "type": "boolean", "default": False, "label": "启用关键词回复",
            "help": "默认关闭。开启后先匹配下方规则，命中只回复这一条，不再检索 Wiki。保留时间到后清理 Bot 答复及发送者的这条触发消息，附带图片或文件也会随整条消息删除，插件无法恢复；群内需授予 Bot 删除消息权限。不会回复其他机器人或频道广播消息。",
            "section": "关键词回复", "order": 30,
        },
        "keyword_rules": {
            "type": "list", "label": "关键词与回复内容", "item_label": "回复规则",
            "default": [
                {"keywords": "最新版本,版本", "match": "exact", "reply": "当前最新版本：{version}\n{release_url}"},
                {"keywords": "帮助", "match": "exact", "reply": "使用文档：{wiki_url}\n提交问题请以 #bug反馈 开头，并说明版本、操作步骤和报错。"},
            ],
            "help": "按列表顺序匹配，命中第一条后停止。多个关键词用逗号分隔；回复按纯文本发送，可换行。支持变量 {version}（最新版本）、{release_url}（发布链接）、{wiki_url}（使用文档）。修改后请保存。",
            "fields": {
                "keywords": {
                    "type": "string", "default": "", "label": "关键词",
                    "help": "例如：最新版本,版本。多个关键词用英文或中文逗号分隔。",
                },
                "match": {
                    "type": "select", "default": "exact", "label": "匹配方式",
                    "options": [{"value": "exact", "label": "完全一致"}, {"value": "contains", "label": "包含关键词"}],
                    "help": "完全一致：整条消息等于关键词；包含关键词：消息中出现关键词即可。",
                },
                "reply": {
                    "type": "text", "default": "", "label": "回复内容",
                    "help": "直接填写要回复的文字，可换行；不解析 HTML 或 Markdown。",
                },
            },
            "section": "关键词回复", "cols": 12, "order": 31,
        },
        "wiki_enabled": {
            "type": "boolean", "default": False, "label": "启用 Wiki 问答",
            "help": "默认关闭。在允许的群组直接提问或发送主题关键词即可，支持常见别称和口语表达。使用内置 13 篇官方手册简答并附来源，不请求在线 Wiki；关键词优先。只有另行启用 AI 智能答疑后，未命中的消息才会交给 AI 判断。",
            "section": "Wiki问答", "order": 40,
        },
        "refresh_wiki": {
            "type": "action", "action": "refresh_wiki", "label": "重新读取内置文档",
            "help": "重新读取插件包中的离线手册，不连接 GitHub Wiki，也不会下载新手册；手册随插件升级更新。执行后关闭并重新打开配置页，查看下方文档状态。",
            "section": "Wiki问答", "order": 41,
        },
        "wiki_status": {
            "type": "info", "default": "内置手册：v2.0.4.5（13篇）", "label": "内置手册状态",
            "section": "Wiki问答", "cols": 12, "order": 42,
        },
        "ai_enabled": {
            "type": "boolean", "default": False, "label": "启用 AI 智能答疑",
            "help": "使用平台已配置并授权给本插件的 AI 文本能力，无需另填接口、密钥或模型。本地关键词和 Wiki 未命中时，判断群消息是否在询问 AWBotHub，并根据内置文档简短回答；闲聊不答复。开启后，候选文字及文档证据发送给平台选定的服务商，会尽力隐藏常见密钥；不上传历史、用户资料或附件，请勿发送敏感内容。独立于 Wiki 开关，默认关闭。",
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
            "help": "所有允许群组和私聊合计，默认 12 条；分析闲聊也可能计费。单请求顺序执行，最多排队 20 条，超限或等待超过 90 秒跳过，不补扫历史；本地命中的问题不占额度。",
            "section": "AI智能答疑", "order": 47,
        },
        "ai_timeout_seconds": {
            "type": "number", "default": 30, "min": 5, "max": 90, "step": 1,
            "label": "AI 请求超时（秒）",
            "help": "限制等待平台 AI 的总时间，插件不自行重试；平台按自己的配置选择模型及故障回退。异常后暂停新 AI 请求 60 秒，本地问答继续可用。",
            "section": "AI智能答疑", "order": 48,
        },
        "ai_max_tokens": {
            "type": "number", "default": 500, "min": 128, "max": 1500, "step": 1,
            "label": "AI 输出 Token 上限",
            "help": "只限制输出，不限制输入计费。每次 AI 分析会提交内置问答摘要及少量原文，以识别不同说法；最终答案仍保持简短并附来源，依据不足时只提示补充问题。",
            "section": "AI智能答疑", "order": 49,
        },
        "bug_feedback_enabled": {
            "type": "boolean", "default": False, "label": "启用问题反馈",
            "help": "默认关闭。用户以 #bug反馈 开头发送问题，Bot 通知平台主人；内容不规范时提示填写方式。建议包含版本、问题、操作步骤和报错，勿发送 Cookie、密码或 API 密钥。主人收件人读取平台默认 Bot 私聊接收人；未填写时由平台账号 SDK 解析，只接受正数用户 ID。主人须先私聊此 Bot 并发送 /start；通知成功后才回复已送达，主人收到的反馈不会自动删除。",
            "section": "问题反馈", "cols": 12, "order": 50,
        },
        "reply_chats": {
            "type": "text", "default": "", "label": "在哪些群组回复",
            "help": "每行填写一个负数群组 ID（如 -1001234567890）或 @群组用户名；留空沿用发布目标中的群组。Wiki、关键词和 AI 均遵守此范围；开启任一回复功能后 Bot 私聊可用。频道广播不答复，讨论群单独填写。群内需把 Bot 设为管理员，或在 BotFather 关闭 Privacy Mode 后重新加群，才能收到普通文字。只使用平台 Bot。",
            "section": "回复范围与清理", "cols": 12, "order": 60,
        },
        "reply_delete_seconds": {
            "type": "number", "default": 60, "min": 0, "max": 86400, "step": 1,
            "label": "回复保留多少秒",
            "help": "默认 60 秒，最长 86400 秒（1 天）。关键词命中后，到期清理 Bot 答复及发送者的触发消息，附带图片或文件也会随整条消息删除，插件无法恢复；群内需 Bot 删除消息权限。Wiki 问题和反馈原文保留，只清理 Bot 临时答复；发布公告（含置顶公告）与主人收到的反馈不清理。0 只让后续消息不再入队，不取消已有待删任务。手动置顶临时答复仍按时清理；重启恢复，停用期间不执行。",
            "section": "回复范围与清理", "order": 61,
        },
        "reply_cooldown": {
            "type": "number", "default": 15, "min": 3, "max": 300, "step": 1,
            "label": "同一用户回复间隔（秒）",
            "help": "默认 15 秒，可设 3～300 秒。同一用户短时间连续发消息只回复一次，避免刷屏。",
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

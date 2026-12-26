"""AWBotHub 远程打印：FRP / IPP 直连与可选 Windows 打印端。"""

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "id": "remote_print",
    "name": "远程打印",
    "version": '1.0.9',
    "author": "AWdress",
    "repository": "AWdress/AWBotHub-Plugins",
    "scope": "standalone",
    "instance_mode": "shared",
    "plugin_api_version": 2,
    "render_mode": "vue",
    "webhook": True,
    "description": "Telegram直接发送PDF、图片；企微／微信照片直发、文档网页上传，可在上传页确认单双面打印、份数与翻页方向，按本人和渠道隔离并防重，支持IPP或Windows打印端。",
    "changelog": (
        'v1.0.9 适配业务操作统计\n'
        '- 按实际打印提交结果统计，重复回执与准备失败不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v1.0.8 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v1.0.7 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v1.0.6 平台打印工作台\n'
        '- 新增独立任务列表、维护页面及只读队列统计卡片\n'
        '- 分身使用独立上传与电脑端接口；电脑端新增可选 plugin_id\n'
        '- 保持原聊天和单文件上传确认，不增加自动重打\n'
        '\n'
        'v1.0.5 上传状态修复与网页打印\n'
        '- 收件结果按持久队列及时更新，不再等待企业微信通知发送完成\n'
        '- 连接中断先核对是否已收件，区分上传进度、服务端检查与HTTP拒绝，避免一直转圈\n'
        '- 上传完成可直接在本页选择单面、双面、份数及翻页方向，支持取消与刷新\n'
        '- 网页只操作链接对应的文件，过期／撤权后拒绝操作，并发点击不重复打印\n'
        '- Telegram直接发送文件与原聊天命令保持不变，不修改平台\n'
        '\n'
        'v1.0.4 企微／微信文档上传\n'
        '- 新增“打印文件”临时上传入口，企微 App 与微信微工作台共用；照片仍可直接发送\n'
        '- 10分钟、单文件链接，沿用本人／渠道授权、文件校验、打印确认与防重复\n'
        '- Telegram 直接发送 PDF／图片的操作保持不变，不修改平台\n'
        '- 修正企微普通回调不推送文件消息的说明，平台 HTTPS 地址用于网页上传\n'
        '\n'
        'v1.0.3 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v1.0.2 黑白打印与企微按钮\n'
        '- 新增打印机默认、黑白和彩色选项，任务保存收件时颜色；IPP 与 Windows 驱动按能力校验，不静默降级\n'
        '- 企微可选择按钮卡片或文字指令，默认保留文字，微信微工作台用法不变\n'
        '- 企微卡片支持单双面、本批双面、取消与进度，单条收件回执并复验权限及防重\n'
        '- Windows 电脑端同步更新至1.0.2，旧端拒收显式颜色任务\n'
        '\n'
        'v1.0.1 Telegram 双面按钮\n'
        '- 新收件增加双面打印、双面两份及本批双面打印按钮，保留原打印、取消与进度按钮\n'
        '- 本批按钮绑定原任务批次，只处理本人同入口该批待打印文件，不选中其他批次\n'
        '- 复用自动方向与原子合并，重复点击、旧按钮及权限变更不重复提交；批量回执显示确认结果\n'
        '\n'
        'v1.0.0 自动识别双面方向\n'
        '- 普通双面打印按图片 EXIF 和 PDF 页面方向自动选择：竖向长边、横向短边，默认左右翻阅\n'
        '- 同批图片按首张方向统一横向或竖向排版，继续一次提交正反面、多份补白和防重复\n'
        '- 保留手动长边、短边覆盖；横竖混合 PDF 明确提示选择，不猜测翻页习惯\n'
        '- IPP 与 Windows 明确指定纸张方向并校验支持，电脑端同步更新为1.0.0\n'
        '\n'
        'v0.0.18 多张图片合并双面打印\n'
        '- 全部双面打印按本人当前入口及批次合并图片，按发送顺序正反打印，不混合旧批或 PDF\n'
        '- 奇数张每份末尾补空白背页，多份完整展开后只提交一次，避免跨份拼页\n'
        '- 合并任务共用状态、取消和防重复记录，准备失败不部分确认\n'
        '- 打印机处理中临时拒绝任务时在提交前最多等待30秒，不重试有歧义的提交\n'
        '\n'
        'v0.0.17 修复双面提交并简化文件口令\n'
        '- 双面 IPP 请求明确附带设备声明的默认纸张，修复 HP 拒绝 sides 参数的问题，不降级单面或自动重打\n'
        '- 本人当前入口 5 分钟未收新文件，下次收件从文件1开始；批次持久保存，历史文件按批次选择\n'
        '- 使用打印文件1／取消文件1／查看文件1，文件序号与份数分开；原按钮仍绑定原任务\n'
        '\n'
        'v0.0.16 简化文件选择与批量取消\n'
        '- 收件显示文件短编号，支持打印1／取消1／进度1，常用操作不用复制长任务 ID\n'
        '- 短编号持久保存且不复用，旧消息不会误操作后来文件；原任务 ID 高级命令保留\n'
        '- 全部取消仅处理本人当前渠道未开始提交的任务；已开始提交或结果待核查不远程重打\n'
        '- 保留全部打印、全部双面打印、身份隔离和安全默认设置\n'
        '\n'
        'v0.0.15 支持双面与多文件确认\n'
        '- 支持单面、长边双面、短边双面，设备不支持时明确拒绝，不静默降级\n'
        '- 全部打印／全部双面打印一次确认本人当前渠道待打印文件，保留逐文件队列及防重复\n'
        '- Windows 电脑端须同步更新，旧端不会接收显式单双面任务；每份独立提交，防止奇数页跨份拼页\n'
        '\n'
        'v0.0.14 修复空闲维护计数\n'
        '- 空闲连接检查、队列检查和文件清理不再累计运行次数，维护任务仍由平台托管\n'
        '- 每个实际领取的 IPP 任务记录一次处理活动，准备、提交和结果回执合并统计\n'
        '- 保留任务防重、停用取消、有效期及不确定结果不重打；不修改平台历史统计\n'
        '\n'
        'v0.0.13 减少空闲轮询\n'
        '- 已确认的网络打印任务即时处理，多任务顺序提交，不再每 3 秒空跑\n'
        '- 队列和机器人连接每 5 分钟兜底检查，文件每 15 分钟清理\n'
        '- 确认、领取和提交前检查有效期，停用、切换目标和不确定结果不自动重打\n'
        '\n'
        'v0.0.12 配置页布局整理\n'
        '- 打印设置、家人权限、任务与工具、使用帮助分为四个页签\n'
        '- 长说明按需展开，底部统一保存，跨页编辑保留填写内容\n'
        '- 工具结果自适应显示，桌面双列与手机单列布局\n'
        '- 保留配置默认值、密钥显隐和危险操作确认，不改变打印逻辑\n'
        '\n'
        'v0.0.11 单条确认与工具结果展示\n'
        '- 企微和微信微工作台只发送一条文字确认，保留旧卡片操作\n'
        '- 收件和结果按段排版，图片显示可读名称，失败原因在聊天、任务和日志中显示\n'
        '- 配置页保留字段和默认值，管理按钮直接展示完整结果，危险操作需确认\n'
        '- 图片收件完整解码，打印前规范为 RGB 普通 JPEG，不裁切，不自动重打\n'
        '\n'
        'v0.0.10 支持微信插件／微工作台打印\n'
        '- 每次企微收件先发送文字确认，微信端无需显示模板卡片也能打印\n'
        '- 保留企微 App 卡片按钮，文字发送失败不重复推送或自动打印\n'
        '- 多文件可使用对应编号打印、取消和查询进度，继续按成员隔离并防重复\n'
        '- 补充微信关注与成员授权说明，不新增配置开关\n'
        '\n'
        'v0.0.9 接入平台统一企业微信回调\n'
        '- 图片、PDF、文字和打印按钮通过正式平台消息接口接收，移除独立打印回调\n'
        '- 在平台关联企业微信渠道即可使用原回调，保留 /插件、/运行 等平台指令\n'
        '- 附件由平台鉴权下载，企微最大 20 MB；保留任务归属和防重复打印\n'
        '- 补充统一回调与旧版升级说明，发送卡片前重新核对授权和应用\n'
        '\n'
        'v0.0.8 明确企业微信打印接收设置\n'
        '- 配置页单独展示打印专用回调地址、企微后台填写位置与操作步骤\n'
        '- 明确平台文字指令回调不接收图片、文件和打印按钮，Token 与 AESKey 沿用平台\n'
        '- 查看回调地址按钮补充完整接入说明及单应用回调限制\n'
        '- 不改变文件接收、授权、队列或打印逻辑\n'
        '\n'
        'v0.0.7 配置页面说明与默认值\n'
        '- 按连接打印机、家人名单、开始接收分组，逐项补充中文说明与填写示例\n'
        '- 修复说明框空白，启用时仅保存缺失的默认值，不覆盖用户已有配置\n'
        '- 高级连接参数和限制默认收起，开关全部默认关闭\n'
        '- 说明后台检查频率，轮询不会重复打印同一任务\n'
        '\n'
        'v0.0.6 定时任务名称中文化\n'
        '- 打印任务处理、打印机器人连接检查、打印文件清理使用中文名称\n'
        '- 保持原有执行频率与打印逻辑不变\n'
        '\n'
        'v0.0.5 简化聊天打印操作\n'
        '- Telegram 和企业微信提供打印一份、打印两份、取消打印、查看进度按钮\n'
        '- 单个未结束文件可直接回复打印或取消，多个文件必须选择对应按钮\n'
        '- 操作消息持久去重，重复点击或回调不重复打印\n'
        '- 同步平台最新企微校验，支持官方合法 AESKey 和大小写不敏感的成员 ID\n'
        '- 操作在队列锁内重新检查授权，撤权或更换入口后不确认打印\n'
        '\n'
        'v0.0.4 适配平台企业微信回调配置\n'
        '- 回调 Token、EncodingAESKey 直接读取平台新增字段，不再生成或读取插件旧密钥\n'
        '- 尊重平台消息回调开关和成员授权，缺少配置时停止接收\n'
        '- 查看接收配置只显示插件回调地址，不在可远程调用的按钮中返回密钥\n'
        '\n'
        'v0.0.3 图片完整缩放与平台渠道接入\n'
        '- IPP 图片明确使用完整等比缩放，不裁切、不拉伸；设备不支持时停止提交\n'
        '- Telegram Bot、企业微信自建应用凭据读取平台配置，移除插件重复设置\n'
        '- 企业微信回调密钥自动生成并保存，用按钮查看后复制到企微后台\n'
        '- 打印回执只发送给原始上传人，切换应用不发送旧任务到其他应用\n'
        '\n'
        'v0.0.2 增加 FRP / IPP 直连并修复安装\n'
        '- 新增 VPS 直连 IPP 模式、只读连接测试及打印机能力检查\n'
        '- PDF/JPEG 直接提交，其他支持图片转 JPEG；不依赖 Windows 电脑\n'
        '- 切换打印模式或目标不会把旧任务送到另一台打印机；不重试有歧义的提交\n'
        '- 移除发布目录内的隐藏文件，修复平台安装器拒绝安装\n'
        '\n'
        'v0.0.1 首次发布\n'
        '- Telegram 与企业微信共用持久打印队列\n'
        '- 配套 Windows 打印端，主动连接服务器，无需开放电脑端口\n'
        '- 默认关闭自动打印，按用户授权，断线与重启不自动重打已提交任务\n'
        '- 支持 PDF、JPG、PNG、WebP、BMP；打印成功表示系统队列已接收，不代表实际出纸'
    ),
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/remote_print/icon.svg",
    "tags": ["打印机", "Telegram", "企业微信"],
    "requirements": ["Pillow>=11,<13", "pypdf>=6,<7"],
    "resources": {"timeout_seconds": 180, "max_concurrency": 8, "max_background_tasks": 16},
    "config_schema": {
        "usage": {
            "type": "info", "label": "第一次设置与日常使用", "section": "使用说明", "order": 1,
            "text": "Telegram 直接发送照片或 PDF；企微／微信文档先回复“打印文件”，通过临时链接上传。Word、Excel 先转 PDF。\n回复“打印文件1”“打印文件1两份”“取消文件1”或“查看文件1”；Telegram 也可点按钮。短口令只选最新批次，旧批回复“任务”查看。\n“全部打印／全部双面打印”包含旧批待确认文件；“全部取消”仅取消未开始提交的任务。双面默认左右翻阅，横竖混合 PDF 请指定长边或短边。\n微信微工作台须绑定企业成员并关闭“始终进入主页”，使用文字确认；企微 App 可选按钮。",
        },
        "print_mode": {
            "type": "select", "default": "ipp", "label": "打印机如何连接", "section": "连接打印机", "order": 1, "cols": 12,
            "options": [{"value": "ipp", "label": "直接连接网络打印机（推荐）"}, {"value": "agent", "label": "通过 Windows 电脑打印"}],
            "help": "网络打印机需支持 IPP；电脑打印需运行配套 Windows 程序。",
        },
        "ipp_url": {
            "type": "string", "default": "", "label": "打印机访问地址（直连时必填）", "section": "连接打印机", "order": 2, "cols": 12,
            "show_if": {"print_mode": "ipp"},
            "help": "填写平台能访问的 IPP 地址，如 http://192.168.1.50:631/ipp/print，不是管理网页。",
        },
        "test_ipp": {
            "type": "action", "label": "检查能否连接打印机（不打印）", "action": "test_ipp", "section": "连接打印机", "order": 3,
            "show_if": {"print_mode": "ipp"},
        },
        "device_id": {
            "type": "string", "default": "home-printer", "label": "电脑端设备名称", "section": "连接打印机", "order": 4, "cols": 12,
            "show_if": {"print_mode": "agent"}, "help": "与电脑端 device_id 一致。",
        },
        "device_token": {
            "type": "password", "secret": True, "default": "", "label": "电脑端连接密钥", "section": "连接打印机", "order": 5, "cols": 12,
            "show_if": {"print_mode": "agent"}, "help": "生成后复制到电脑端 device_token；不要填写平台密码或公开密钥。",
        },
        "generate_device_token": {
            "type": "action", "label": "生成电脑端连接密钥", "action": "generate_device_token", "danger": True, "section": "连接打印机", "order": 6,
            "show_if": {"print_mode": "agent"}, "help": "旧密钥立即失效，须同步更新电脑端。",
        },
        "printer_name": {
            "type": "string", "default": "", "label": "电脑上使用哪台打印机（可留空）", "section": "连接打印机", "order": 7, "cols": 12,
            "show_if": {"print_mode": "agent"}, "help": "留空使用电脑端默认打印机；指定名称须同时加入电脑端允许列表。",
        },
        "print_color_mode": {
            "type": "select", "default": "auto", "label": "打印颜色", "section": "连接打印机", "order": 8, "cols": 12,
            "options": [{"value": "auto", "label": "打印机默认（保持原设置）"}, {"value": "monochrome", "label": "黑白打印（不用彩色）"}, {"value": "color", "label": "彩色打印"}],
            "help": "仅影响新文件；设备不支持所选颜色时停止。Windows 电脑端需 1.0.2 或更新版。",
        },
        "channels_usage": {
            "type": "info", "label": "机器人与家人名单", "section": "允许谁打印", "order": 1,
            "text": "Bot 与企微应用沿用平台配置。只填写使用渠道的允许名单；留空拒绝该渠道所有人。",
        },
        "telegram_users": {
            "type": "text", "default": "", "label": "允许打印的 Telegram 用户 ID", "section": "允许谁打印", "order": 2,
            "help": "填写数字用户 ID，每行一个或逗号分隔；留空拒绝所有人，仅接收 Bot 私聊。",
        },
        "wecom_users": {
            "type": "text", "default": "", "label": "允许打印的企业微信成员账号", "section": "允许谁打印", "order": 3,
            "help": "填写通讯录 UserID，每行一个或逗号分隔；成员也须获平台回调授权。微信用户先绑定企业成员；留空拒绝所有人。",
        },
        "wecom_callback_usage": {
            "type": "info", "label": "企微打印使用平台统一回调", "section": "企业微信接收设置", "order": 1,
            "text": "接收地址：https://你的平台域名/api/wecom/callback/渠道ID\n填写位置：企业微信管理后台 → 应用管理 → 你的自建应用 → 接收消息 → 设置 API 接收。已使用平台正确地址时无需更换。\n在平台通知设置为“远程打印”关联这个自建应用，并开启应用的消息回调；只设置默认应用不能收取打印文件。Token、EncodingAESKey 在平台设置，不用在插件重复填写。\n平台把照片与操作指令交给本插件，/插件、/运行 等平台指令仍可使用。企微普通回调不推送 PDF，文档请回复“打印文件”打开临时链接上传；企微 App 与微信微工作台都可使用。先保存下面的平台 HTTPS 访问地址，再获取上传链接。旧卡片按钮仍可操作原任务。\n旧版若使用 /api/plugin/remote_print/wecom，请换回平台统一地址，旧入口已移除。只用 Telegram 时无需设置企微回调。",
        },
        "public_base_url": {
            "type": "string", "default": "", "label": "平台访问地址（企微／微信上传文档必填）", "section": "企业微信接收设置", "order": 2, "cols": 12,
            "help": "企微／微信文档上传必填。填写手机可访问的平台 HTTPS 地址，保留部署子路径，不含 /api。",
        },
        "show_wecom_setup": {
            "type": "action", "label": "查看平台企微回调地址", "action": "show_wecom_setup", "section": "企业微信接收设置", "order": 3,
            "help": "先关联企微自建应用并保存平台地址；群机器人不能接收文件。",
        },
        "wecom_reply_mode": {
            "type": "select", "default": "text", "label": "企微／微信如何确认打印", "section": "企业微信接收设置", "order": 4, "cols": 12,
            "options": [{"value": "text", "label": "文字指令（微信微工作台推荐）"}, {"value": "card", "label": "按钮卡片（企业微信 App）"}],
            "help": "企微 App 可选按钮；微信插件／微工作台须选文字。同一应用不能区分客户端，文字命令始终可用。",
        },
        "enabled": {
            "type": "boolean", "default": False, "label": "接收打印文件", "section": "开始接收", "order": 1, "cols": 12,
        },
        "auto_print": {
            "type": "boolean", "default": False, "label": "收到文件直接打印（不需要确认）", "section": "开始接收", "order": 2, "cols": 12,
        },
        "show_advanced": {
            "type": "boolean", "default": False, "label": "显示高级设置", "section": "高级设置", "order": 1, "cols": 12,
        },
        "advanced_usage": {
            "type": "info", "label": "推荐默认值与后台检查", "section": "高级设置", "order": 2, "show_if": {"show_advanced": True},
            "text": "推荐默认值：每次 1 份、最多 3 份；每个文件最多 20 MB、50 页；最多 30 个未结束任务，缓存最多 200 MB，保留 24 小时。\n网络直连模式在确认打印或自动打印文件收取完成后立即处理；每 5 分钟仅兜底检查漏处理的已确认任务。机器人连接每 5 分钟检查一次，到期文件每 15 分钟清理一次。空闲时不连接打印机，也不启动打印工作；过期任务不会提交，同一任务不会重复打印。电脑模式由电脑端领取任务，默认每 5 秒一次。",
        },
        "ipp_printer_uri": {
            "type": "string", "default": "", "label": "打印机内部地址（通常留空）", "section": "高级设置", "order": 3, "cols": 12,
            "show_if": {"show_advanced": True, "print_mode": "ipp"}, "help": "通常留空。穿透需要时填写打印机报告的 ipp:// 地址，不是 HTTP 访问地址。",
        },
        "ipp_timeout_seconds": {
            "type": "number", "default": 30, "min": 5, "max": 120, "label": "连接打印机最多等待多少秒", "section": "高级设置", "order": 4, "cols": 12,
            "show_if": {"show_advanced": True, "print_mode": "ipp"}, "help": "超时且结果不明时不自动重打。",
        },
        "default_copies": {
            "type": "number", "default": 1, "min": 1, "max": 5, "label": "默认打印几份", "section": "高级设置", "order": 5, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "用于自动打印和未指定份数的高级命令；“打印一份”和“打印”仍只打 1 份。",
        },
        "max_copies": {
            "type": "number", "default": 3, "min": 1, "max": 5, "label": "一份文件最多允许打印几份", "section": "高级设置", "order": 6, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "设为 1 时隐藏两份按钮；打印机不支持所选份数时拒绝提交。",
        },
        "max_pages": {
            "type": "number", "default": 50, "min": 1, "max": 50, "label": "一份文件最多允许多少页", "section": "高级设置", "order": 7, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "超限拒绝整份文件；单张图片计 1 页。",
        },
        "max_file_mb": {
            "type": "number", "default": 20, "min": 1, "max": 25, "label": "一份文件最大多大（MB）", "section": "高级设置", "order": 8, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "企微下载最高 20 MB；超限请压缩或拆分 PDF。",
        },
        "max_queue": {
            "type": "number", "default": 30, "min": 1, "max": 100, "label": "最多保留多少个未结束任务", "section": "高级设置", "order": 9, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "包含待确认、排队、打印中和待核查任务；满额拒绝新文件。",
        },
        "max_storage_mb": {
            "type": "number", "default": 200, "min": 25, "max": 1000, "label": "打印缓存最多占用多少空间（MB）", "section": "高级设置", "order": 10, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "包含待打印及暂存文件；满额拒绝新文件，不删除打印中的文件。",
        },
        "retention_hours": {
            "type": "number", "default": 24, "min": 1, "max": 168, "label": "打印文件保留多久（小时）", "section": "高级设置", "order": 11, "cols": 12,
            "show_if": {"show_advanced": True}, "help": "到期取消未打印任务并删除已结束文件；不自动重打待核查任务。",
        },
        "cleanup_files": {
            "type": "action", "label": "清理已结束任务的缓存文件", "action": "cleanup_files", "danger": True, "section": "高级设置", "order": 12,
            "show_if": {"show_advanced": True}, "help": "清理已结束任务文件，保留记录；待核查文件到期才清理，不取消队列或重打。",
        },
        "archive_unknown": {
            "type": "action", "label": "已人工核查的任务归档（不重打）", "action": "archive_unknown", "danger": True, "section": "高级设置", "order": 13,
            "show_if": {"show_advanced": True}, "help": "先核对打印机队列与出纸情况；归档全部待核查任务，不取消队列或重打。",
        },
        "show_connection": {
            "type": "action", "label": "查看打印机与接收地址", "action": "show_connection", "section": "查看打印状态", "order": 1,
        },
        "show_jobs": {
            "type": "action", "label": "查看最近的打印任务", "action": "show_jobs", "section": "查看打印状态", "order": 2,
            "help": "“已提交”仅表示队列已接收，实际出纸需核对打印机。",
        },
    },
}


async def setup(ctx):
    from .core import setup as start
    await start(ctx)


async def teardown(ctx):
    from .core import teardown as stop
    await stop(ctx)

"""VPS-Widget for AWBotHub; original platform-native implementation."""

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "id": "vps_widget", "name": "VPS-Widget", "version": '0.0.6', "author": "AWdress",
    "scope": "standalone", "instance_mode": "shared", "plugin_api_version": 2,
    "render_mode": "vue", "webhook": True,
    "description": "聚合十类影视榜单、匹配 TMDB 并生成 Forward 格式 Widget；使用平台网络、存储与定时任务，不需要额外 Node 服务。",
    "changelog": (
        'v0.0.6 适配业务操作统计\n'
        '- 只读抓取与状态摘要不计业务次数，实际消息投递继续由平台统计。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v0.0.5 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v0.0.4 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v0.0.3 平台榜单缓存统计\n'
        '- 新增只读缓存来源、条目与失败来源卡片\n'
        '- 分身生成当前实例的 Widget 地址与数据接口\n'
        '\n'
        'v0.0.2 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v0.0.1 首次发布\n'
        '- 十类影视榜单采集与 TMDB 匹配，失败保留旧缓存\n'
        '- 中文 Vue 配置页：榜单状态、配置、Widget 地址\n'
        '- 自动更新默认关闭，每天北京时间 17:00；公开只读服务与通知默认关闭\n'
        '- Widget 地址使用独立只读密钥，支持缓存与分页，不公开管理接口或 TMDB 密钥'
    ),
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/vps_widget/icon.svg",
    "tags": ["影视榜单", "Widget", "TMDB"], "requirements": ["starlette>=0.40,<2"],
    "resources": {"timeout_seconds": 120, "max_concurrency": 8, "max_background_tasks": 2},
    "config_schema": {
        "tmdb_key": {"type": "password", "secret": True, "default": "", "label": "TMDB 密钥",
                     "help": "必填，支持 v3 API Key 或 v4 Read Access Token。"},
        "trakt_client_id": {"type": "password", "secret": True, "default": "", "label": "Trakt Client ID",
                            "help": "填写应用 Client ID，不是 OAuth Token；留空跳过 Trakt。"},
        "sources": {"type": "multiselect", "default": ["guduo", "douban", "mgtv", "theater", "bangumi", "tmdb", "bili", "mal", "anilist", "trakt"],
                    "label": "采集哪些榜单", "options": [
                        {"value": "guduo", "label": "骨朵"}, {"value": "douban", "label": "豆瓣"},
                        {"value": "mgtv", "label": "芒果 TV"}, {"value": "theater", "label": "剧场片单"},
                        {"value": "bangumi", "label": "Bangumi"}, {"value": "tmdb", "label": "TMDB"},
                        {"value": "bili", "label": "B站"}, {"value": "mal", "label": "MyAnimeList"},
                        {"value": "anilist", "label": "AniList"}, {"value": "trakt", "label": "Trakt"}]},
        "category_limit": {"type": "number", "default": 30, "min": 10, "max": 100, "label": "每个分类最多采集多少条"},
        "auto_update": {"type": "boolean", "default": False, "label": "每天自动更新"},
        "update_time": {"type": "string", "default": "17:00", "label": "每天几点更新（北京时间）",
                        "help": "24 小时制，如 17:00。"},
        "notify_results": {"type": "boolean", "default": False, "label": "更新完成后通知"},
        "public_enabled": {"type": "boolean", "default": False, "label": "允许客户端读取 Widget",
                           "help": "持有地址的人可读取榜单，请勿公开分享。"},
        "public_base_url": {"type": "string", "default": "", "label": "平台访问地址",
                            "help": "填写客户端可访问的平台地址，保留部署子路径，不含 /api。"},
    },
}

_service = None




async def setup(ctx):
    global _service
    from .core import Service
    _service = Service(ctx)
    await _service.setup()


async def teardown(ctx):
    global _service
    if _service is not None:
        await _service.stop()
        _service = None

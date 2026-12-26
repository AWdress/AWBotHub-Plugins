"""Immortal source-embedded integration for AWBotHub."""

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "id": "immortal", "name": "Immortal", "version": '0.0.7', "author": "AWdress",
    "scope": "standalone", "instance_mode": "shared", "plugin_api_version": 2,
    "render_mode": "vue", "webhook": False,
    "description": "内置 Immortal 资源、影片、演员、订阅和下载管理；无需另行运行 Immortal 服务。",
    "changelog": (
        'v0.0.7 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v0.0.6 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v0.0.5 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v0.0.4 平台资源工作台\n'
        '- 内置管理台提供独立页面，运行状态与设置分开导航\n'
        '- 新增只读任务统计卡片，不请求数据库或外部服务\n'
        '\n'
        'v0.0.3 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v0.0.2\n'
        '- 修复配置页开关行与平台全局样式冲突导致的文字挤压、重叠\n'
        '- 改善窄屏帮助文字换行，保留原配置和默认关闭状态\n'
        'v0.0.1 首次发布\n'
        '- 内置业务源码与管理界面，默认独立 SQLite，安装无需另配数据库\n'
        '- 平台管理员接口、平台任务与通知\n'
        '- 自动任务及下载默认关闭，不启动独立机器人或 HTTP 服务'
    ),
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/immortal/icon.svg",
    "tags": ["资源管理", "订阅", "下载"],
    "requirements": ["SQLAlchemy>=2.0,<2.2", "pyquery>=2,<3", "requests>=2.32,<3",
                     "bencoder>=0.2,<1", "jinja2>=3.1,<4", "croniter>=3,<7",
                     "pandas>=2.2,<3", "openpyxl>=3.1,<4", "xlrd>=2,<3",
                     "PySocks>=1.7,<2", "python-multipart>=0.0.20,<1"],
    "resources": {"timeout_seconds": 7200, "max_concurrency": 8, "max_background_tasks": 36},
    "config_schema": {
        "auto_tasks": {"type": "boolean", "default": False, "label": "启用定时任务",
                       "help": "仅运行管理界面中已启用的任务，使用北京时间。"},
        "allow_downloads": {"type": "boolean", "default": False, "label": "允许提交下载",
                            "help": "开启后可提交下载任务，可能产生下载流量。"},
        "notify_results": {"type": "boolean", "default": False, "label": "发送任务通知",
                           "help": "使用平台通知渠道。"},
        "database_url": {"type": "password", "secret": True, "default": "", "label": "外部数据库地址（可留空）",
                         "help": "留空使用独立 SQLite；外部 PostgreSQL 需安装 psycopg2-binary。切换不迁移数据，请勿使用平台数据库。"},
    },
}

_service = None




async def setup(ctx):
    global _service
    from .core import Service
    if _service is not None:
        raise RuntimeError("Immortal 已在运行，请先停用旧实例")
    candidate = Service(ctx)
    try:
        await candidate.setup()
    except BaseException:
        await candidate.stop()
        raise
    _service = candidate


async def teardown(ctx):
    global _service
    if _service is not None:
        await _service.stop()
        _service = None

"""hhan_lottery AWBotHub 原生插件入口。"""
from __future__ import annotations

from .core import setup as _core_setup, teardown as _core_teardown
try:
    from .core import DEFAULTS as _defaults
except ImportError:
    _defaults = {}

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': '憨憨小助手',
 'id': 'hhan_lottery',
 'version': '2.1.5',
 'author': 'AWdress',
 'description': 'HHanClub 综合助手：赠豆、官方红包与抽奖自动参与、幸运转盘及消息管理。',
 'icon': 'https://hhanclub.net/favicon.ico',
 'changelog': (
        'v2.1.5 修复转发活动跨群触发\n'
        '- 红包和抽奖仅接受官方机器人本人直接发送的群消息，拒绝转发、代发及复制冒充\n'
        '- 真实发送者按用户 ID 严格核对，不使用转发来源或频道同号身份\n'
        '- 保留随机等待、开关及消息编辑防重，无关来源不查询身份\n'
        '\n'
        'v2.1.4 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.1.3 修复新版官方抽奖漏识别\n'
        '- 支持省略发起人首行的编号抽奖，通过奖品、人数、状态和口令识别\n'
        '- 兼容旧版消息，保留官方来源校验、随机等待及编辑防重复，拒绝已结束或多口令消息\n'
        '\n'
        'v2.1.2 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.1.1 单条海报图文\n'
        '- 单人和批量赠豆的最终结果使用绿色海报，保留预计到账和逐人结果。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.1.0 赠豆富文本结果\n'
        '- 单人及批量赠豆结果使用原生富文本表格，普通账号自动降级\n'
        '- 保留执行提示、冷却与赠送次数；分段结果可清理，展示异常不重复赠豆\n'
        '\n'
        'v2.0.9 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.0.8 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v2.0.7 平台扩展接口适配\n'
        '- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n'
        '- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n'
        '\n'
        'v2.0.6 修复 HHCLUB 缺少解析器导致访问失败\n'
        '- 转盘余额、赠豆回执及消息管理统一使用 Python 内置 HTML 解析器，不再依赖 lxml\n'
        '- 保留原有 Cookie 检查、站内跳转限制与操作次数，不自动重发赠豆或抽奖请求\n'
        '\n'
        'v2.0.5 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v2.0.4 新增官方抽奖自动参与并完善红包识别\n'
        '- 自动提取进行中抽奖的参与口令并发送\n'
        '- 普通红包兼容“每份金额”文案，不再要求正文包含总额\n'
        '- 同时支持官方机器人直接消息和 Telegram 原生转发消息\n'
        '- 抢红包与抽奖独立为配置分类，两个开关默认关闭\n'
        '\n'
        'v2.0.3 补齐 Cookie 显示按钮\n'
        '- 手动 Cookie 默认隐藏，点击眼睛后显示平台受控读取的真实值\n'
        '- 保存时兼容平台脱敏占位值，避免覆盖已有 Cookie\n'
        '\n'
        'v2.0.2 修复多行通知显示\n'
        '- 转盘运行摘要按状态、详情拆分为独立表格行\n'
        '- 避免完整正文挤入单个单元格导致裁切或显示不全\n'
        '\n'
        'v2.0.1 统一富文本表格通知\n'
        '- 转盘、赠豆和消息管理通知统一使用结构化表格\n'
        '\n'
        'v2.0.0 原生 AWBotHub 迁移\n'
        '- 使用 Telethon 原生事件、调度、存储与生命周期接口\n'
        '- 保留原有功能、配置项和运行数据\n'
        '- 移除旧版兼容运行层\n'
        '\n'
        'v2.9.12 适配新版异步存储接口\n'
        '- 兼容新版平台异步 KV 与原有同步 KV\n'
        '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
        '\n'
        'v2.9.11 适配新版 Vue 配置校验\n'
        '- Vue 页面业务字段按新规范由自定义配置页保存\n'
        '- schema 仅保留密码等敏感字段，避免数组或对象被旧类型声明拒绝\n'
        '\n'
        'v2.9.10 修复旧版默认配置恢复\n'
        '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
        '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
        '\n'
        'v2.9.9 适配平台原生富文本通知\n'
        '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
        '- 原生富文本不可用时保留可读的文本降级\n'
        '\n'
        'v2.9.7 AWBotHub 规范复核\n'
        '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
        '- 通过全量元数据、语法和发布清单检查\n'
        '\n'
        'AWBotHub 兼容发布\n'
        '- 使用 Telethon 原生事件、调度和生命周期托管\n'
        '- 保留原有数据\n'
        '\n'
        'v2.9.0 新增 HHanClub 随机红包自动参与\n'
        '- 仅监听官方机器人 8780479105\n'
        '- 自动解析“发送口令「…」领取”并在原群发送\n'
        '- 支持配置最短与最长随机延迟\n'
        '- 按账号、群组和红包消息持久化去重\n'
        '\n'
        'v2.8.0 新增憨豆转赠自动确认'
    ),
 'scope': 'user',
 'cookie_domains': ['hhanclub.net', '*.hhanclub.net'],
 'resources': {'timeout_seconds': 3600,
               'max_concurrency': 2,
               'max_background_tasks': 24,
               'failure_threshold': 5,
               'recovery_seconds': 60},
 'requirements': ['httpx>=0.27', 'beautifulsoup4>=4.12', "Pillow>=10.0"],
 'config_schema': {'manual_cookie': {'title': 'manual cookie',
                                     'section': '插件配置',
                                     'order': 2,
                                     'type': 'password',
                                     'secret': True,
                                     'default': ''}},
 'tags': ['红包', '抽奖', '幸运转盘', '赠豆', '消息管理'],
 'render_mode': 'vue',
 'plugin_api_version': 2}

_active_context = None

async def setup(ctx):
    global _active_context
    await _core_setup(ctx)

async def teardown(ctx):
    global _active_context
    await _core_teardown(ctx)

__plugin__["name"] = '憨憨小助手'


__plugin__["min_platform_version"] = '2.0.5.3'

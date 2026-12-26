"""AWBotHub 原生 U2 送糖插件。"""
from __future__ import annotations

from .core import setup as _native_setup, teardown as _native_teardown

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': 'U2送糖',
 'id': 'u2_dmhy',
 'version': '2.0.7',
 'plugin_api_version': 2,
 'requirements': ['httpx>=0.27', 'beautifulsoup4>=4.12', "Pillow>=10.0"],
 'author': 'AWdress',
 'description': '用 /u2 或 /u2s 带 cookie 给 u2.dmhy.org 用户赠送 UCoin。单人/批量，自带站点限频冷却。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/u2_dmhy.png',
 'changelog': (
        'v2.0.7 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.6 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.5 单条海报图文\n'
        '- 单人和批量送糖的最终结果使用靛蓝海报，保留逐人赠送结果。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.0.4 送糖富文本结果\n'
        '- 单人及批量送糖结果使用原生富文本表格，普通账号自动降级\n'
        '- 保留执行提示、站点限频与冷却；展示异常仅更新原提示，不重复赠送\n'
        '\n'
        'v2.0.3 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.0.2 新增只读仪表盘卡片\n'
        '- 新增只读赠送尝试和冷却卡片，明确尝试时间不等于站点确认成功\n'
        '\n'
        'v2.0.1 修复赠送回执的解析器依赖\n'
        '- HTML 回执改用 Python 内置解析器，无需安装 lxml\n'
        '- 保留赠送、跳转检查和冷却逻辑，不自动重发赠送请求\n'
        '\n'
        'v1.0.15 适配新版异步存储接口\n'
        '- 兼容新版平台异步 KV 与原有同步 KV\n'
        '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
        '\n'
        'v1.0.14 修复数值配置显示\n'
        '- 将滑块字段改为精确数值输入，确保当前值始终可见\n'
        '- 保留原有默认值、范围和步长校验\n'
        '\n'
        'v1.0.13 修复旧版默认配置恢复\n'
        '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
        '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
        '\n'
        'v1.0.12 适配平台原生富文本通知\n'
        '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
        '- 原生富文本不可用时保留可读的文本降级\n'
        '\n'
        'v1.0.10 AWBotHub 规范复核\n'
        '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
        '- 通过全量元数据、语法和发布清单检查\n'
        '\n'
        'AWBotHub 兼容发布\n'
        '- 使用 Telethon 原生事件、调度和生命周期托管\n'
        '- 保留原有数据\n'
        '\n'
        'v1.0.7 修复 U2 站内跳转\n'
        '- 正确处理赠送后的 HTTP 302 站内跳转，不再直接判定失败\n'
        '- 识别 Cookie 失效登录页、Cloudflare 验证和异常跨站跳转\n'
        '- 记录跳转目标日志，便于区分正常提交与登录失效\n'
        '\n'
        'v1.0.6 优化配置界面布局\n'
        '- 开关字段统一置顶，采用推荐的栅格布局\n'
        '- 参数字段添加 order 排序，提升扫描性\n'
        '- 符合 AWBotHub 插件开发规范\n'
        '\n'
        'v1.0.5 更新插件 Logo\n'
        '- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示'
    ),
 'scope': 'user',
 'config_schema': {'message_style': {'type': 'select', 'default': 'poster', 'label': '消息样式',
                                     'enum': ['poster', 'receipt'],
                                     'options': [{'value': 'poster', 'label': '典藏海报'}, {'value': 'receipt', 'label': '简洁票据'}],
                                     'section': '限频与清理', 'order': 29,
                                     'help': '长名单仅显示前几名和总数。'},
                   'cookie': {'type': 'password',
 'secret': True,
                              'default': '',
                              'label': 'u2 Cookie',
                              'section': '凭据',
                              'order': 10,
                              'help': '浏览器 F12 复制 u2.dmhy.org 的整条 Cookie 头。'},
                   'u2_command': {'type': 'string',
                                  'default': '.u2',
                                  'label': '单人命令',
                                  'section': '命令',
                                  'order': 20,
                                  'help': '/u2 与 .u2 等价。'},
                   'u2s_command': {'type': 'string',
                                   'default': '.u2s',
                                   'label': '批量命令',
                                   'section': '命令',
                                   'order': 21},
                   'cooldown_seconds': {'type': 'number',
                                        'default': 300,
                                        'label': '赠送冷却(秒)',
                                        'min': 0,
                                        'max': 1200,
                                        'step': 10,
                                        'section': '限频与清理',
                                        'order': 30,
                                        'help': '含批量赠送；建议至少 300 秒，减少站点限流。'},
                   'result_delete': {'type': 'number',
                                     'default': 90,
                                     'label': '结果自动删除(秒)',
                                     'min': 0,
                                     'max': 300,
                                     'step': 10,
                                     'section': '限频与清理',
                                     'order': 31}},
 'tags': ['U2赠魔', '魔力转赠', '站点Cookie']}
_active_context = None



__plugin__["min_platform_version"] = '2.0.5.3'

async def setup(ctx):
    global _active_context
    await _native_setup(ctx)


async def teardown(ctx):
    await _native_teardown(ctx)

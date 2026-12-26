"""AWBotHub native plugin entry."""
from __future__ import annotations

from copy import deepcopy

from .core import setup as _native_setup, teardown as _native_teardown


def _ensure_config_defaults(ctx) -> None:
    """修复旧配置页把文本默认值保存为空的问题。"""
    config = ctx.config if ctx.config is not None else {}
    updates = {}
    for key, spec in __plugin__.get("config_schema", {}).items():
        if "default" not in spec or spec.get("type") == "action":
            continue
        default = spec["default"]
        current = config.get(key)
        if default not in (None, "") and (
            key not in config
            or current is None
            or (isinstance(current, str) and not current.strip())
        ):
            updates[key] = deepcopy(default)
    if updates:
        ctx.update_config(updates)
        config.update(updates)

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': '猫站赠粮',
 'id': 'pterclub_bonus',
 'version': '2.0.9',
 'plugin_api_version': 2,
 'author': 'AWdress',
 'description': '使用平台同步的 PTerClub Cookie，通过用户账号命令单人或批量赠送猫粮。',
 'icon': 'https://pterclub.net/favicon.ico',
 'changelog': (
        'v2.0.9 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.8 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.7 单条海报图文\n'
        '- 单人和批量赠粮的最终结果使用琥珀海报，保留预计到账和逐人结果。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.0.6 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.0.5 支持仪表盘业务卡片\n'
        '- 只读当前实例的安全状态与记录，不触发外部操作，不展示凭据和聊天正文\n'
        '- 明确统计范围，保留原有配置和业务流程\n'
        '\n'
        'v2.0.4 修复缺少 lxml 导致赠粮结果解析失败\n'
        '- 登录检查和赠粮回执改用 Python 内置 HTML 解析器，不再需要 lxml 原生依赖\n'
        '- 保留现有命令、赠送数量、冷却和结果处理，不自动重发赠粮请求\n'
        '\n'
        'v2.0.3 修复配置默认值显示\n'
        '- 仅补齐旧配置中为空的文本默认值，输入框可正常显示 .pm、.pms 和数值\n'
        '- 保留关闭开关、零值和用户已保存的有效配置\n'
        '\n'
        'v2.0.2 统一富文本表格通知\n'
        '- Cookie 异常通知改为平台结构化表格\n'
        '\n'
        'v2.0.1 修复 Telethon 消息会话 ID\n'
        '- 富文本发送与普通文本回退统一使用 message.chat_id\n'
        '\n'
        'v1.0.9 适配新版异步存储接口\n'
        '- 兼容新版平台异步 KV 与原有同步 KV\n'
        '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
        '\n'
        'v1.0.8 修复数值配置显示\n'
        '- 将滑块字段改为精确数值输入，确保当前值始终可见\n'
        '- 保留原有默认值、范围和步长校验\n'
        '\n'
        'v1.0.7 修复旧版默认配置恢复\n'
        '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
        '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
        '\n'
        'v1.0.6 适配平台原生富文本通知\n'
        '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
        '- 原生富文本不可用时保留可读的文本降级\n'
        '\n'
        'v1.0.4 AWBotHub 规范复核\n'
        '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
        '- 通过全量元数据、语法和发布清单检查\n'
        '\n'
        'AWBotHub 兼容发布\n'
        '- 使用 Telethon 原生事件、调度和生命周期托管\n'
        '- 保留原有数据\n'
        '\n'
        'v1.0.0 初始版本\n'
        '- 支持 .pm 单人赠粮与 .pms 批量赠粮\n'
        '- Cookie 统一从平台 Cookie 同步读取，不在插件配置中保存\n'
        '- 按猫站规则校验每份 25–50,000 猫粮并显示 10% 税后到账\n'
        '- 支持登录检查、持久化冷却、安全站内跳转和赠送结果解析'
    ),
 'scope': 'user',
 'cookie_domains': ['pterclub.net', '*.pterclub.net'],
 'resources': {'timeout_seconds': 1800,
               'max_concurrency': 2,
               'max_background_tasks': 16,
               'failure_threshold': 5,
               'recovery_seconds': 60},
 'requirements': ['httpx>=0.27', 'beautifulsoup4>=4.12', "Pillow>=10.0"],
 'config_schema': {'message_style': {'type': 'select', 'default': 'poster', 'label': '消息样式',
                                     'enum': ['poster', 'receipt'],
                                     'options': [{'value': 'poster', 'label': '典藏海报'}, {'value': 'receipt', 'label': '简洁票据'}],
                                     'section': '限频与清理', 'order': 19,
                                     'help': '长名单仅显示前几名和总数。'},
                   'enabled': {'type': 'boolean',
                               'default': True,
                               'label': '启用赠粮命令',
                               'section': '功能开关',
                               'cols': 6,
                               'order': 1},
                   'notify_cookie_error': {'type': 'boolean',
                                           'default': True,
                                           'label': 'Cookie 异常时通知',
                                           'section': '功能开关',
                                           'cols': 6,
                                           'order': 2},
                   'single_command': {'type': 'string',
                                      'default': '.pm',
                                      'label': '单人赠粮命令',
                                      'help': '格式：.pm 用户名 数量 留言（留言可包含空格）。',
                                      'section': '命令',
                                      'cols': 6,
                                      'order': 10},
                   'batch_command': {'type': 'string',
                                     'default': '.pms',
                                     'label': '批量赠粮命令',
                                     'help': '格式：.pms 用户1 用户2 ... 数量 留言；批量留言请不要包含空格。',
                                     'section': '命令',
                                     'cols': 6,
                                     'order': 11},
                   'cooldown_seconds': {'type': 'number',
                                        'default': 10,
                                        'label': '赠送冷却（秒）',
                                        'min': 0,
                                        'max': 600,
                                        'step': 5,
                                        'help': '批量赠送也按此间隔执行。',
                                        'section': '限频与清理',
                                        'cols': 6,
                                        'order': 20},
                   'result_delete': {'type': 'number',
                                     'default': 90,
                                     'label': '结果自动删除（秒）',
                                     'min': 10,
                                     'max': 600,
                                     'step': 10,
                                     'section': '限频与清理',
                                     'cols': 6,
                                     'order': 21},
                   'test_cookie': {'type': 'action',
                                   'label': '检查平台 Cookie',
                                   'action': 'test_cookie',
                                   'section': '检查',
                                   'cols': 6,
                                   'order': 30},
                   'command_help': {'type': 'info',
                                    'default': '单人：.pm 用户名 1000 留言内容\n'
                                               '批量：.pms 用户1 用户2 1000 留言\n'
                                               '每份最低 25、最高 50,000；接收者到账 90%。',
                                    'label': '命令说明',
                                    'section': '检查',
                                    'cols': 12,
                                    'order': 31}},
 'tags': ['PterClub赠魔', '魔力转赠', 'Cookie登录']}

__plugin__["min_platform_version"] = '2.0.5.3'
async def setup(ctx):
    _ensure_config_defaults(ctx)
    await _native_setup(ctx)


async def teardown(ctx):
    await _native_teardown(ctx)

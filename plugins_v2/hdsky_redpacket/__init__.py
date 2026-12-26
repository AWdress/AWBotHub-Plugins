"""AWBotHub native plugin entry."""
from __future__ import annotations

from .core import setup as _native_setup, teardown as _native_teardown

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': '拼手气红包(HDSKY)',
 'id': 'hdsky_redpacket',
 'version': '2.0.8',
 'plugin_api_version': 2,
 'author': 'AWdress',
 'scope': 'user',
 'description': '监控天空(HDSKY)群拼手气红包，自动点击「抢红包」按钮。可选 /red 占位发言应对「限最近发言人」。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_redpacket.png',
 'changelog': (
        'v2.0.8 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.7 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.6 修复监听群组名称残留\n'
        '- 清空会话配置或没有可用客户端时清除旧的已识别名称\n'
        '- 仅修正辅助名称显示，不改变定时、监听或转发的生效范围与权限\n'
        '\n'
        'v2.0.5 优化红包监听预筛选\n'
        '- 占位命令与红包消息先检查开关、群组、标记和按钮\n'
        '- 保留官方机器人核验、业务间隔与去重\n'
        '\n'
        'v2.0.4 支持仪表盘业务卡片\n'
        '- 只读当前实例的安全状态与记录，不触发外部操作，不展示凭据和聊天正文\n'
        '- 明确统计范围，保留原有配置和业务流程\n'
        '\n'
        'v2.0.3 修复多行通知显示\n'
        '- 抢包结果按状态、详情拆分为独立表格行\n'
        '- 避免完整正文挤入单个单元格导致裁切或显示不全\n'
        '\n'
        'v2.0.2 统一富文本表格通知\n'
        '- 红包结果改为平台结构化表格\n'
        '\n'
        'v2.0.1 修复 Telethon 机器人识别与消息 ID\n'
        '- 使用 User.bot 识别官方机器人并统一采用事件 chat_id\n'
        '\n'
        'v1.0.14 适配新版异步存储接口\n'
        '- 兼容新版平台异步 KV 与原有同步 KV\n'
        '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
        '\n'
        'v1.0.13 修复数值配置显示\n'
        '- 将滑块字段改为精确数值输入，确保当前值始终可见\n'
        '- 保留原有默认值、范围和步长校验\n'
        '\n'
        'v1.0.12 修复旧版默认配置恢复\n'
        '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
        '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
        '\n'
        'v1.0.11 适配平台原生富文本通知\n'
        '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
        '- 原生富文本不可用时保留可读的文本降级\n'
        '\n'
        'v1.0.9 AWBotHub 规范复核\n'
        '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
        '- 通过全量元数据、语法和发布清单检查\n'
        '\n'
        'AWBotHub 兼容发布\n'
        '- 使用 Telethon 原生事件、调度和生命周期托管\n'
        '- 保留原有数据\n'
        '\n'
        'v1.0.5 优化配置界面布局\n'
        '- 开关字段统一置顶，采用推荐的栅格布局\n'
        '- 参数字段添加 order 排序，提升扫描性\n'
        '- 符合 AWBotHub 插件开发规范\n'
        'v1.0.4 更新插件 Logo\n'
        '- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示'
    ),
 'config_schema': {'resolved_chat_names': {'type': 'info', 'label': '已识别群组名称', 'order': 9, 'section': '参数配置'},
                   'button_enabled': {'type': 'boolean',
                                      'default': False,
                                      'label': '启用拼手气红包',
                                      'cols': 3,
                                      'order': 1,
                                      'section': '功能开关'},
                   'button_pre_send': {'type': 'boolean',
                                       'default': False,
                                       'label': '发言占位（/red前）',
                                       'cols': 3,
                                       'order': 2,
                                       'section': '功能开关',
                                       'show_if': {'button_enabled': True},
                                       'help': '检测到 /red 时发送并立即删除占位消息，用于“限最近发言人”红包。'},
                   'notify_owner': {'type': 'boolean',
                                    'default': True,
                                    'label': '抢包结果通知我',
                                    'cols': 3,
                                    'order': 3,
                                    'section': '功能开关'},
                   'button_groups': {'type': 'chat',
                                     'default': [],
                                     'label': '监听群组ID',
                                     'order': 10,
                                     'section': '参数配置',
                                     'show_if': {'button_enabled': True},
                                     'help': '逗号分隔的群组ID，留空=所有群。',
                                     'chat_types': ['group', 'channel'],
                                     'session': True},
                   'button_delay': {'type': 'number',
                                    'default': 0,
                                    'label': '点击延迟(秒)',
                                    'min': 0,
                                    'max': 60,
                                    'step': 1,
                                    'order': 11,
                                    'section': '参数配置',
                                    'show_if': {'button_enabled': True}},
                   'button_pre_send_text': {'type': 'string',
                                            'default': '.',
                                            'label': '占位消息内容',
                                            'order': 12,
                                            'section': '参数配置',
                                            'show_if': {'button_enabled': True}}},
 'tags': ['天空红包', '自动领取', '动态密码']}


async def setup(ctx):
    await _native_setup(ctx)


async def teardown(ctx):
    await _native_teardown(ctx)

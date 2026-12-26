"""AWBotHub 原生通用抽奖插件。"""
from __future__ import annotations

from .core import setup as _native_setup, teardown as _native_teardown

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': '通用抽奖',
 'id': 'common_lottery',
 'version': '2.0.7',
 'plugin_api_version': 2,
 'author': 'AWdress',
 'description': '自动参与 @Lottery8Bot 及色花堂关键词抽奖：识别可信公告、解析完整口令、随机等待并按需加群。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/common_lottery.jpg',
 'changelog': (
        'v2.0.7 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.6 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.5 支持仪表盘业务卡片\n'
        '- 只读当前实例的安全状态与记录，不触发外部操作，不展示凭据和聊天正文\n'
        '- 明确统计范围，保留原有配置和业务流程\n'
        '\n'
        'v2.0.4 支持色花堂关键词抽奖\n'
        '- 识别 @http_code_402_bot、@sehuatang 及官方频道公告，向指定群发送完整关键词\n'
        '- 不将领奖联系人及宣传频道误当作加群要求，等待结束后复核活动状态\n'
        '- 新格式发送前持久防重，编辑、群频道副本及重启不重复参与，异常不自动补发\n'
        '\n'
        'v2.0.3 增强抽奖条件与运行诊断\n'
        '- 私有邀请链接可识别已加入状态，不再误判后跳过抽奖\n'
        '- 兼容 Telethon 异常类名并补充启动状态、范围过滤日志\n'
        '\n'
        'v2.0.2 统一富文本表格通知\n'
        '- 加群、参与和失败通知改为结构化表格\n'
        '\n'
        'v2.0.1 修复 Telethon 机器人识别\n'
        '- 使用 User.bot 字段识别抽奖机器人，恢复自动参与功能\n'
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
        'v1.0.7 优化配置界面布局\n'
        '- 开关字段统一置顶，采用推荐的栅格布局\n'
        '- 参数字段添加 order 排序，提升扫描性\n'
        '- 符合 AWBotHub 插件开发规范\n'
        'v1.0.6 更新插件 Logo\n'
        '- 使用通用抽奖专属图片作为插件卡片与市场图标'
    ),
 'scope': 'user',
 'config_schema': {'auto_join': {'type': 'boolean',
                                 'default': False,
                                 'label': '自动加入要求的群/频道',
                                 'cols': 3,
                                 'order': 1,
                                 'section': '功能开关',
                                 'help': '关闭后跳过要求加群的抽奖。'},
                   'notify_owner': {'type': 'boolean',
                                    'default': True,
                                    'label': '参与结果通知我',
                                    'cols': 3,
                                    'order': 2,
                                    'section': '功能开关'},
                   'groups': {'type': 'chat',
                              'default': [],
                              'label': '监听群组',
                              'multi': True,
                              'chat_types': ['group', 'channel'],
                              'order': 10,
                              'section': '参与范围',
                              'help': '留空监听全部。色花堂可仅选参与群，官方公告仍会触发口令参与。'},
                   'wait_min': {'type': 'number',
                                'default': 25,
                                'label': '参与前最短等待(秒)',
                                'min': 0,
                                'max': 300,
                                'step': 5,
                                'order': 20,
                                'section': '等待策略'},
                   'wait_max': {'type': 'number',
                                'default': 65,
                                'label': '参与前最长等待(秒)',
                                'min': 5,
                                'max': 600,
                                'step': 5,
                                'order': 21,
                                'section': '等待策略'}},
 'tags': ['通用抽奖', 'Lottery8Bot', '色花堂', '关键词抽奖', '群组管理']}

async def setup(ctx):
    await _native_setup(ctx)


async def teardown(ctx):
    await _native_teardown(ctx)

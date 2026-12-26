"""zhuque_lottery AWBotHub 原生插件入口。"""
from __future__ import annotations

from .core import setup as _core_setup, teardown as _core_teardown
try:
    from .core import DEFAULTS as _defaults
except ImportError:
    _defaults = {}

__plugin__ = {
    'min_platform_version': '2.0.5.3',
 'name': '朱雀',
 'id': 'zhuque_lottery',
 'version': '2.1.4',
 'requirements': ['httpx>=0.27', 'numpy>=1.24', 'pandas>=2.0', "Pillow>=10.0"],
 'author': 'AWdress',
 'scope': 'user',
 'description': '朱雀PT站自动化：个人查询、大劫反击、红包雨、大转盘、转账、鳄鱼丼投注、魔法卡定时、道具卡回收、倍投计算。自带 Vue 配置界面 + 战绩/记录管理。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/zhuque_lottery.png',
 'changelog': (
        'v2.1.4 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.1.3 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.1.2 单条海报图文\n'
        '- 查询、回收和转盘最终结果统一海报，中途进度继续原地更新。\n'
        '- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n'
        '- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n'
        '- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n'
        '\n'
        'v2.1.1 人形命令优先响应\n'
        '- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n'
        '- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n'
        '- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n'
        '\n'
        'v2.1.0 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v2.0.10 命令与监听前置查询优化\n'
        '- 个人查询、转盘、倍投和道具卡命令不再加载无用身份与回复链\n'
        '- 各站点监听先检查开关、群组和已知来源，合法候选保留身份与回复链核验\n'
        '\n'
        'v2.0.9 平台扩展接口适配\n'
        '- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n'
        '- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n'
        '\n'
        'v2.0.8 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v2.0.7 适配正式存储与调度接口\n'
        '- 运行数据改用平台异步 storage 接口，定时任务改用正式 schedule_interval\n'
        '- 原生富文本排行榜不再包含会被平台过滤的用户链接\n'
        '\n'
        'v2.0.6 补齐敏感字段显示按钮\n'
        '- Cookie 与 X-Csrf-Token 默认隐藏并提供独立眼睛按钮\n'
        '- X-Csrf-Token 补充敏感字段声明，点击显示时受控读取真实值\n'
        '\n'
        'v2.0.5 修复多行通知显示\n'
        '- 转账结果按状态、详情拆分为独立表格行\n'
        '- 避免完整正文挤入单个单元格导致裁切或显示不全\n'
        '\n'
        'v2.0.4 统一富文本表格通知\n'
        '- 道具、魔法卡、红包雨和转账通知改为结构化表格\n'
        '\n'
        'v2.0.3 修复 YDX 回复链结算\n'
        '- 使用 Telethon 预载的 get_reply_message 结果读取下注回执\n'
        '- 移除导致 YDX 结算始终找不到回复的 Pyrogram 字段残留\n'
        '\n'
        'v2.0.2 修复 TelegramClient 账号信息兼容\n'
        '- YDX 结算不再直接访问 TelegramClient.me，缺失时异步获取当前账号\n'
        '\n'
        'v2.0.1 修复 Telethon 原生事件与异步存储\n'
        '- 修复旧版 filters、旧消息字段和回调接口导致的启用及事件失败\n'
        '- 修复朱雀转账、红包雨、YDX 和管理接口的数据读写\n'
        '\n'
        'v2.0.0 原生 AWBotHub 迁移\n'
        '- 使用 Telethon 原生事件、调度、存储与生命周期接口\n'
        '- 保留原有功能、配置项和运行数据\n'
        '- 移除旧版兼容运行层\n'
        '\n'
        'v1.0.17 适配新版异步存储接口\n'
        '- 兼容新版平台异步 KV 与原有同步 KV\n'
        '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
        '\n'
        'v1.0.16 适配新版 Vue 配置校验\n'
        '- Vue 页面业务字段按新规范由自定义配置页保存\n'
        '- schema 仅保留密码等敏感字段，避免数组或对象被旧类型声明拒绝\n'
        '\n'
        'v1.0.15 修复旧版默认配置恢复\n'
        '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
        '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
        '\n'
        'v1.0.14 适配平台原生富文本通知\n'
        '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
        '- 原生富文本不可用时保留可读的文本降级\n'
        '\n'
        'v1.0.12 AWBotHub 规范复核\n'
        '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
        '- 通过全量元数据、语法和发布清单检查\n'
        '\n'
        'AWBotHub 兼容发布\n'
        '- 使用 Telethon 原生事件、调度和生命周期托管\n'
        '- 保留原有数据\n'
        '\n'
        'v1.0.8 接入平台结构化通知表格\n'
        '- 灵石转账排行榜改用 ctx.notify_table()\n'
        '- Telegram Bot 与 Premium 账号显示原生边框斑马纹表格\n'
        '- 普通账号、企业微信和 Bark 由平台自动回退分组文本\n'
        '\n'
        'v1.0.7 修复抽奖次数校验\n'
        '- 修复转盘抽奖未校验次数为正整数，非法次数现在会提示并拦截\n'
        '\n'
        'v1.0.6 更新插件 Logo\n'
        '- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示'
    ),
 'config_schema': {'cookie': {'title': 'cookie',
                              'section': '插件配置',
                              'order': 1,
                              'type': 'password',
                              'secret': True,
                              'default': ''},
                   'xcsrf': {'title': 'X-Csrf-Token',
                             'section': '插件配置',
                             'order': 2,
                             'type': 'password',
                             'secret': True,
                             'default': ''}},
 'tags': ['朱雀抽奖', '魔力抽取', '转盘任务'],
 'render_mode': 'vue',
 'plugin_api_version': 2}

_active_context = None

async def setup(ctx):
    global _active_context
    await _core_setup(ctx)

async def teardown(ctx):
    global _active_context
    await _core_teardown(ctx)

__plugin__["name"] = '朱雀'


__plugin__["min_platform_version"] = '2.0.5.3'

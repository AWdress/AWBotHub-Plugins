"""human_lottery AWBotHub 原生插件入口。"""
from __future__ import annotations

from .core import setup as _core_setup, teardown as _core_teardown
try:
    from .core import DEFAULTS as _defaults
except ImportError:
    _defaults = {}

__plugin__ = {'name': '幸运抽奖',
 'id': 'human_lottery',
 'version': '2.1.0',
 'requirements': ["Pillow>=10.0"],
 'author': 'AWdress',
 'scope': 'user',
 'description': '用用户账号在群里像真人一样发起抽奖：群友发送关键词参与，到时随机开奖，支持状态、提前开奖、取消和历史记录。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/lucky_lottery.svg',
 'changelog': "v2.0.6 抽奖命令本地快速筛选\n- 无关命令不再查询群组与发送者，只有有效创建活动才加载所需身份\n- 状态、开奖、取消和参数提示去除无用实体查询，保留原权限与业务间隔\n\n"
              'v2.0.5 支持仪表盘业务卡片\n- 只读当前实例的安全状态与记录，不触发外部操作，不展示凭据和聊天正文\n- 明确统计范围，保留原有配置和业务流程\n\nv2.0.4 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv2.0.3 修复 Telegram 用户资料链接\n- 公开用户名优先使用通用 t.me 链接，无用户名时使用 openmessage 数字 ID 深链\n- 没有公开用户名的参与者也能直接打开资料\n\n'
              'v2.0.2 统一富文本表格通知\n- 开奖结果通知改为平台结构化表格\n\n'
              'v2.0.1 修复创建抽奖参数提示清理\n'
              '- 参数不足或过多时，错误提示按参与回复清理时间自动删除\n'
              '\n'
              'v2.0.0 原生 AWBotHub 迁移\n'
              '- 使用 Telethon 原生事件、调度、存储与生命周期接口\n'
              '- 保留原有功能、配置项和运行数据\n'
              '- 移除旧版兼容运行层\n'
              '\n'
              'v1.1.10 适配新版异步存储接口\n'
              '- 兼容新版平台异步 KV 与原有同步 KV\n'
              '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
              '\n'
              'v1.1.9 适配新版 Vue 配置校验\n'
              '- Vue 页面业务字段按新规范由自定义配置页保存\n'
              '- schema 仅保留密码等敏感字段，避免数组或对象被旧类型声明拒绝\n'
              '\n'
              'v1.1.8 修复旧版默认配置恢复\n'
              '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
              '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
              '\n'
              'v1.1.7 适配平台原生富文本通知\n'
              '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
              '- 原生富文本不可用时保留可读的文本降级\n'
              '\n'
              'v1.1.5 AWBotHub 规范复核\n'
              '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
              '- 通过全量元数据、语法和发布清单检查\n'
              '\n'
              'AWBotHub 兼容发布\n'
              '- 使用 Telethon 原生事件、调度和生命周期托管\n'
              '- 保留原有数据\n'
              '\n'
              'v1.1.1 简化创建格式\n'
              '- 删除重复的“每人奖励”参数，奖品即为每位中奖者获得的奖励\n'
              '- 自动发奖金额统一从奖品名称中提取\n'
              '\n'
              'v1.1.0 优化抽奖交互与清理\n'
              '- 支持按时间或人数开奖、参与提示、昵称链接、原消息链接和结束清理\n'
              '\n'
              'v1.0.2 更名并启用原创 Logo\n'
              '- 插件名称调整为「幸运抽奖」并使用原创 Logo\n'
              '\n'
              'v1.0.1 新增自动发奖\n'
              '- 开奖后回复中奖者参与消息发送奖励命令\n'
              '\n'
              'v1.0.0 初始版本\n'
              '- 支持用户账号发起、参与、开奖、取消和历史记录',
 'config_schema': {},
 'tags': ['人工抽奖', '抽奖活动', '中奖记录'],
 'render_mode': 'vue',
 'plugin_api_version': 2}

_active_context = None

async def setup(ctx):
    global _active_context
    await _core_setup(ctx)

async def teardown(ctx):
    global _active_context
    await _core_teardown(ctx)

__plugin__["name"] = '幸运抽奖'

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.7 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")
__plugin__["changelog"] = "v2.0.8 抽奖富文本展示\n- 公告、开奖结果与状态支持原生富文本，保留自定义模板与链接地址\n- 分段公告支持回复参与并统一清理；发奖指令保持纯文本，超时不自动重发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = "v2.0.9 单条海报图文\n- 公告、状态、开奖结果和取消通知统一海报；保留模板、引用参与与中奖名单。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.1.0 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

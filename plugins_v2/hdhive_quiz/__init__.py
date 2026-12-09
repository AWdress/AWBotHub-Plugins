"""AWBotHub native plugin entry."""
from __future__ import annotations

from .core import setup as _native_setup, teardown as _native_teardown

__plugin__ = {'name': '影巢答题红包',
 'id': 'hdhive_quiz',
 'version': '2.1.0',
 'plugin_api_version': 2,
 'author': 'AWdress',
 'scope': 'user',
 'description': '自动回答影巢机器人发的答题红包：从社区题库查答案回复，题库没有时可选大模型兜底作答。发包bot/群组可配。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/hdhive_lottery.jpg',
 'changelog': 'v2.0.7 优化答题消息预筛选\n- 群组、题目标记和已知发送者先本地筛选\n- 候选消息仍核验机器人身份与配置范围\n\nv2.0.6 支持仪表盘业务卡片\n- 只读当前实例的安全状态与记录，不触发外部操作，不展示凭据和聊天正文\n- 明确统计范围，保留原有配置和业务流程\n\nv2.0.5 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv2.0.4 清理插件自带 AI 依赖\n- 题库外答案继续只调用 AWBotHub 平台统一 AI 接口\n- 移除未使用的 OpenAI 依赖和遗留密钥配置\n\n'
              'v2.0.3 修复多行通知显示\n- 答题结果按状态、详情拆分为独立表格行\n- 避免完整正文挤入单个单元格导致裁切或显示不全\n\n'
              'v2.0.2 统一富文本表格通知\n- 答题结果改为平台结构化表格\n\n'
              'v2.0.1 修复 Telethon 会话实体与媒体文本解析\n'
              '- 管理接口改用 get_entity，兼容无 caption 的消息\n'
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
              'v1.0.9 适配平台后台任务治理\n'
              '- 启动时题库同步改由 ctx.create_task 托管\n'
              '- 插件停用或重载时由平台统一取消未完成的同步任务\n'
              '\n'
              'v1.0.8 修复 Vue 配置与管理接口\n'
              '- 保存配置改用 host.saveConfig，修复 undefined.post 错误\n'
              '- 状态、题库同步、答题记录和群组名称改用 host.callApi\n'
              '- 配置页关闭时清理状态轮询定时器\n'
              '\n'
              'v1.0.6 前端移除自带 API 配置字段\n'
              '- 移除大模型兜底的 llm_api_key/llm_base_url/llm_model 配置界面\n'
              '- 移除测试大模型功能\n'
              '\n'
              'v1.0.5 改为仅使用平台统一 AI\n'
              '- 移除插件自带配置回退逻辑，仅调用平台统一 AI\n'
              '- 不再需要配置 llm_api_key/llm_base_url/llm_model\n'
              '\n'
              'v1.0.4 接入平台统一 AI 能力\n'
              '- 大模型兜底优先使用平台统一 AI（管理员在「系统设置→AI 服务」配置）\n'
              '- 平台 AI 不可用时自动回退到插件自带的 OpenAI 配置\n'
              '\n'
              'v1.0.3 修复后台任务泄漏\n'
              '- 修复初始同步任务未登记、卸载时未取消，现统一登记并在 teardown 取消\n'
              '\n'
              'v1.0.2 更新插件 Logo\n'
              '- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示',
 'requirements': [],
 'resources': {'timeout_seconds': 600,
               'max_concurrency': 4,
               'max_background_tasks': 8,
               'failure_threshold': 5,
               'recovery_seconds': 60},
 'config_schema': {},
 'tags': ['海胆答题', '题库管理', 'AI出题'],
 'render_mode': 'vue'}
async def setup(ctx):
    await _native_setup(ctx)


async def teardown(ctx):
    await _native_teardown(ctx)

__plugin__["name"] = '影巢答题红包'

__plugin__["changelog"] = "v2.0.8 修复答题群组名单\n- 已识别群组仅显示当前填写范围，移除无关或旧名称\n- 名单兼容中英文逗号、空白和数组；非空无效群组配置不再误放行\n\n" + __plugin__["changelog"]

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.9 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.1.0 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

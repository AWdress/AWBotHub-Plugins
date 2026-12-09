"""red_packet_send AWBotHub 原生插件入口。"""
from __future__ import annotations

from .core import setup as _core_setup, teardown as _core_teardown

__plugin__ = {'name': '发红包',
 'id': 'red_packet_send',
 'version': '2.1.0',
 'author': 'AWdress',
 'scope': 'user',
 'requirements': ['Pillow>=10.0'],
 'description': '用你的账号在群里发拼手气红包，支持验证码图片或可复制的文字口令，可选每领取一份后更换口令、旧码立即失效。按拼手气随机分配魔力，自带 Vue 配置页和红包监控。',
 'icon': 'https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_redpacket.png',
 'changelog': "v2.0.5 平台扩展接口适配\n- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n\n"
              'v2.0.4 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv2.0.3 文字口令与一次性验证码\n'
              '- 新增文字口令开关，不用图片，点击或长按完整口令复制后参与\n'
              '- 一次性开关支持图片和文字模式，每领取一份更换口令，旧码立即失效\n'
              '- 防止旧码重复生成和并发重复领取，新口令发布失败则结束本轮红包\n'
              '- 两个开关默认关闭，保存后从下一轮红包生效\n\n'
              'v2.0.2 修复 Telegram 用户资料链接\n'
              '- 公开用户名优先使用通用 t.me 链接，无用户名时使用 openmessage 数字 ID 深链\n'
              '- 红包结束消息显式启用 Markdown 解析，确保链接生成可点击实体\n'
              '- 没有公开用户名的用户也能直接打开资料\n\n'
              'v2.0.1 清理发送者字段迁移残留\n'
              '- 活动创建、参与和手动结束统一读取 Telethon sender\n'
              '- 移除 Pyrogram from_user 兼容分支\n'
              '\n'
              'v2.0.0 原生 AWBotHub 迁移\n'
              '- 使用 Telethon 原生事件、调度、存储与生命周期接口\n'
              '- 保留原有功能、配置项和运行数据\n'
              '- 移除旧版兼容运行层\n'
              '\n'
              'v1.0.22 适配新版异步存储接口\n'
              '- 兼容新版平台异步 KV 与原有同步 KV\n'
              '- 启用时预载数据，按顺序托管写入并在停用时等待完成\n'
              '\n'
              'v1.0.21 适配新版 Vue 配置校验\n'
              '- Vue 页面业务字段按新规范由自定义配置页保存\n'
              '- schema 仅保留密码等敏感字段，避免数组或对象被旧类型声明拒绝\n'
              '\n'
              'v1.0.20 修复旧版默认配置恢复\n'
              '- 插件启用时恢复被旧版表单错误保存为空的默认值\n'
              '- 保留已有非空配置、关闭状态、零值和空列表，不覆盖用户有效设置\n'
              '\n'
              'v1.0.19 适配平台原生富文本通知\n'
              '- 将 notify_table 和 send_rich 交由 AWBotHub 平台原生服务处理\n'
              '- 原生富文本不可用时保留可读的文本降级\n'
              '\n'
              'v1.0.17 AWBotHub 规范复核\n'
              '- 修复平台实体、生命周期、配置安全和依赖兼容问题\n'
              '- 通过全量元数据、语法和发布清单检查\n'
              '\n'
              'AWBotHub 兼容发布\n'
              '- 使用 Telethon 原生事件、调度和生命周期托管\n'
              '- 保留原有数据\n'
              '\n'
              'v1.0.13 重复参与反馈\n'
              '- 用户再次发送当前有效参与口令时，回复重复参与无效提示\n'
              '- 提示 8 秒后自动删除，普通聊天不会被误判为重复参与\n'
              '\n'
              'v1.0.12 显示群组名称\n'
              '- 红包监控和历史记录显示群组名称并保留 UID\n'
              '- 创建、超时和结算日志显示群组名称\n'
              '\n'
              'v1.0.11 修复红包金额\n'
              '- 统一用整数魔力分配，避免按分切再取整导致小份额打成 0 或扣发不符\n'
              '- 总额不足以每个红包至少 1 魔力时拒绝创建',
 'config_schema': {},
 'tags': ['红包发送', '定时发包', '活动管理'],
 'render_mode': 'vue',
 'plugin_api_version': 2}

async def setup(ctx):
    await _core_setup(ctx)

async def teardown(ctx):
    await _core_teardown(ctx)

__plugin__["name"] = '发红包'

__plugin__["changelog"] = 'v2.0.6 接入平台 UI 工具箱\n- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n\n' + __plugin__["changelog"]

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.7 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")
__plugin__["changelog"] = "v2.0.8 红包富文本展示\n- 文字口令公告、状态与领取明细默认使用原生富文本，普通账号由平台降级\n- 保留图片验证码与纯文本打款；分段回执统一清理，发送结果不明不重发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = "v2.0.9 单条海报图文\n- 文字口令和验证码均使用海报，验证码不可用时停止发布，不公开完整口令。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.1.0 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

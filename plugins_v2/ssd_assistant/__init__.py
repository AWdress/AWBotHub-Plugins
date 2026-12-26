"""SSD 助手独立插件入口，不依赖多站点转账插件。"""
from .core import DEFAULTS, setup, teardown


__plugin__ = {
    "id": "ssd_assistant",
    "name": "SSD助手",
    "version": '0.1.1',
    "author": "AWdress",
    "scope": "user",
    "instance_mode": "account",
    "plugin_api_version": 2,
    "render_mode": "vue",
    "default_enabled": False,
    "description": "自动参与 SSD 官方口令抽奖，独立控制本人转账的单次或五分钟确认；持久去重，支持消息编辑，不发起转账。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/ssd_assistant/icon.png?v=0.0.2",
    "changelog": "v0.0.4 平台扩展接口适配\n- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n\n"
              "v0.0.3 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv0.0.2\n- 更换为 SpringSunday 图标，更新图标缓存地址\n- 修复开关与平台全局样式冲突，开启/关闭文字不再挤入开关或换行\n\nv0.0.1\n- 新增 SSD 官方口令抽奖自动参与，按抽奖 ID 持久去重\n- 从多站点转账迁入 SSD 自动确认，排行榜仅负责成功记账\n- 单次/五分钟确认、中文分组配置与操作记录；两功能默认关闭\n- 校验官方 Bot、本人原请求和金额，发送/点击结果不明时不自动重试",
    "tags": ["SSD", "SpringSunday", "抽奖", "转账确认"],
    "requirements": [],
    "config_schema": {},
    "resources": {"timeout_seconds": 120, "max_concurrency": 8, "max_background_tasks": 0},
}

__plugin__["changelog"] = ('v0.0.6 修复 SSD 转账自动确认\n'
    '- 兼容以 💸 开头的官方待确认窗口，不再误判为成功回执\n'
    '- 兼容新版 Telethon 内联按钮、装饰确认文字，保留单次与五分钟模式\n'
    '- 等价编辑不再误跳过；金额、回复或按钮数据变化仍停止点击\n'
    '- 排除昵称对状态识别的干扰，保留终态、本人请求核对与持久防重\n\n'
    'v0.0.5 接入平台 UI 工具箱\n- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n\n') + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.0.7 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.0.8 适配 SSD 新版抽奖与转账确认\n- 识别进行中抽奖、行内口令和底部活动 ID，兼容旧版，人数更新不重复发送\n- 兼容引用区金额的不同空格排版，保留本人请求、实际金额及按钮复核\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.0.9 修复原生富文本抽奖和转账确认无反应\n- 读取 Telegram 富文本段落、引用、口令和按钮，兼容普通键盘和内嵌按钮\n- 复核本人请求、转出金额和回调，按钮无响应不重复点击，加载时显示开关状态\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.1.0 改进抽奖和转账识别，新增只读检查\n- 官方消息缺少正文或只收到部分内容时重新读取，兼容不可见分隔符及显式同群回复\n- 执行记录显示各群最近收件时间和跳过原因，可只读检查最近官方消息\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v0.1.1 补全 Telegram 富文本片段\n- 普通重读仍为片段时请求完整卡片，核验来源、回复和按钮后再操作\n- 最近检查显示实际执行结果，分开统计无文字媒体、富文本片段和补全数\n\n' + __plugin__["changelog"]

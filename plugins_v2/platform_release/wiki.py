"""Bundled manual and local, source-linked excerpt search, with no network I/O.

Nothing here uses an AI service or executes instructions/code from the wiki.
Only Markdown shipped in this plugin's fixed wiki_docs directory is read.
"""
from __future__ import annotations

import asyncio
import hashlib
import html
import json
import math
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


WIKI = "https://github.com/AWdress/AWBotHub/wiki"
PAGE_ROOT = WIKI + "/"
DOCS_DIR = Path(__file__).with_name("wiki_docs")
# Official Wiki slugs are URLs, not necessarily market-safe package filenames.
# Keep this alias fixed rather than accepting arbitrary manifest file paths.
_PAGE_FILES = {"系统授权": "System-License.md"}
MAX_PAGES = 64
MAX_PAGE_BYTES = 96 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
MAX_REPLY_UNITS = 700
_QUESTION = re.compile(r"[?？]|怎么|怎样|如何|咋|为啥|为什么|能否|能不能|是否|有没有|会不会|要不要|在哪|是什么|有什么|哪个|多少|不能|没有通知|支持|求助|请问|哪里|区别|干什么|不懂|不回|没反应|没响应|不响应|没跑|没执行|没运行|不跑|不执行|不生效|失败|错误|报错|无效|收不到|打不开|timeout|invalid|error|\bis required\b|\brequired for\b", re.I)
_TOPICS = ("awbothub", "awbotnest", "cookie", "cookiecloud", "telegram", "bot", "docker", "compose", "arm", "ai", "api", "cron", "cloakbrowser", "geoip", "oom",
           "插件", "企微", "企业微信", "机器人", "账号", "定时", "备份", "日志", "管理员", "浏览器", "代理", "通知", "验证码", "模型", "密钥",
           "授权", "激活码", "分身", "功能页", "仪表盘", "主题", "侧栏", "界面偏好")

# Standalone help topics are intentional requests too. Keep these aliases
# separate from the signed Wiki snapshot: no article or answer is invented.
# Only a complete short request can match; a topic mentioned in a sentence
# ("今天研究了一下代理") must not turn ordinary group chat into commands.
_SHORT_FAQ_ALIASES = {
    "overview": ("awbothub", "平台介绍", "平台入门", "新手教程", "入门教程"),
    "concepts": ("人形", "用户机器人", "账号类型", "账号与机器人", "用户号和机器人"),
    "install": ("安装", "部署", "安装教程", "部署教程", "安装步骤", "部署步骤", "首次部署", "首次安装"),
    "arm": ("架构支持", "支持架构", "nas", "群晖", "威联通", "处理器架构"),
    "network-mode": ("容器网络", "docker网络", "host网络", "bridge网络"),
    "admin": ("初始账号", "初始密码", "初始用户名", "默认用户名", "网页账号"),
    "password": ("忘记管理员密码", "找回密码", "找回管理员密码", "重置网页密码"),
    "tg-creds": ("telegramapi", "tgapi", "apiid", "apihash", "申请apiid", "申请apihash"),
    "tg-login": ("telegram登录", "登录用户号", "添加telegram账号", "添加tg账号", "人形账号登录"),
    "tg-qr": ("tg二维码", "telegram二维码", "登录二维码", "扫码登陆", "二维码登陆"),
    "tg-reconnect": ("掉线重连", "自动重连", "自动上线", "telegram断线", "tg断线", "人形掉线"),
    "otp": ("登录验证码", "tg验证码", "两步验证", "二步验证", "2fa密码", "二次密码"),
    "proxy": ("代理", "代理设置", "代理配置", "http代理", "socks代理", "全局代理"),
    "bot": ("bot", "机器人通知", "bot设置", "bot配置", "机器人配置", "机器人设置"),
    "routes": ("通知", "推送", "消息通知", "通知渠道", "通知设置", "推送设置", "通知分流"),
    "wecom": ("企微", "企业微信配置", "企业微信通知", "微信通知", "企业微信接入"),
    "wecom-callback": ("企微文件", "企微指令", "企业微信文件", "微信回调", "回调地址"),
    "bark": ("bark通知", "ios推送", "苹果推送"),
    "webhook": ("webhook入站", "webhook出站", "webhook配置"),
    "plugin-install": ("插件", "插件设置", "插件使用", "插件启用", "插件停用", "启动插件", "停用插件"),
    "plugin-update": ("更新插件版本", "插件版本更新", "插件刷新", "重新加载插件"),
    "plugin-upload": ("添加仓库", "插件源", "插件仓库地址", "本地插件", "导入插件", "安装zip"),
    "plugin-activity": ("插件活动", "插件活动统计", "操作数", "成功数", "插件零操作"),
    "plugin-discovery": ("仓库自动发现", "插件仓库自动发现", "仓库命名", "contrib仓库"),
    "logs-live": ("日志实时状态", "运行日志不更新", "日志断线", "日志暂停", "实时日志"),
    "dev-browser-sdk": ("浏览器SDK参数", "CloakBrowser启动参数", "viewport参数", "no_viewport", "release_channel", "浏览器资源释放"),
    "cron": ("定时", "定时任务", "任务时间", "定时设置", "定时规则", "cron表达式", "定时表达式"),
    "dependencies": ("依赖", "安装依赖", "依赖失败", "依赖问题", "依赖包", "缺少依赖"),
    "cookie-sync": ("cookies", "cookie配置", "cookie设置", "同步浏览器", "浏览器cookie", "浏览器同步"),
    "remote-cookie": ("远程cookiecloud配置", "远程cookie配置", "cookiecloud接入"),
    "browser": ("浏览器", "浏览器配置", "浏览器设置", "浏览器内核", "仿真浏览器"),
    "cloak-key": ("cloakbrowserkey", "cloakbrowser密钥", "浏览器密钥"),
    "browser-update": ("更新内核", "升级内核", "更新cloakbrowser", "浏览器升级", "内核升级"),
    "browser-channels": ("浏览器版本", "内核版本", "stable", "preview", "预览内核", "稳定内核"),
    "ai-setup": ("ai", "人工智能", "模型服务", "服务商配置", "接入模型", "大模型配置"),
    "ai-model": ("模型", "模型设置", "模型配置", "默认ai", "备用ai", "模型选择", "选择模型"),
    "ai-permission": ("ai授权", "ai能力", "ai调用权限", "模型权限", "插件ai权限"),
    "ai-protocol": ("接口协议", "接口格式", "chatcompletions", "responses", "messages协议"),
    "ai-stats": ("ai统计", "模型统计", "token用量", "token费用", "模型费用", "调用统计"),
    "config-backup": ("导入配置包", "导出配置包", "配置导入", "配置导出"),
    "full-backup": ("备份", "迁移", "还原", "恢复数据", "服务器迁移", "数据备份", "系统备份"),
    "update": ("更新", "升级", "平台升级", "系统更新", "系统升级", "版本更新"),
    "log-cleanup": ("清空日志", "删除日志", "日志保留", "日志太多"),
    "memory": ("内存问题", "内存不足", "爆内存", "容器重启", "异常重启"),
    "memory-reclaim": ("释放内存", "回收内存", "内存释放"),
    "api": ("api", "开放接口", "接口鉴权", "api认证", "api文档"),
    "api-switch": ("api开关", "禁用api", "重置apikey", "更换apikey"),
    "api-logs": ("读取api日志", "查询api日志", "获取插件日志"),
    "dev-start": ("开发插件教程", "插件开发教程", "插件开发入门", "插件模板", "插件示例"),
    "dev-config": ("schema", "vue配置页", "schema配置页", "插件表单", "配置页开发"),
    "dev-schedule": ("插件定时开发", "注册cron", "插件调度", "定时任务注册"),
    "dev-wecom-files": ("企微回传文件", "企微发送文件开发", "reply_file", "on_wecom_message"),
    "dev-storage-sql": ("插件存储", "插件数据存储", "插件数据目录", "ctx.storage", "插件持久化"),
    "dev-actions": ("插件动作", "助手插件按钮", "action接口", "agent_exposed"),
    "dev-ui-toolbox": ("ui工具箱", "插件工具箱", "ui组件", "ui组件库", "界面组件库", "前端sdk", "ui-sdk"),
    "assistant-start": ("助手入门", "系统助手配置", "系统助手启用", "系统助手设置"),
    "assistant-attachments": ("系统助手附件", "助手任务停止", "助手停止", "停止助手任务"),
    "assistant-images": ("系统助手图片", "助手图片限制", "助手文件限制", "助手图片大小"),
    "assistant-voice": ("系统助手语音", "助手语音转写", "助手语音识别"),
    "assistant-tg-pair": ("系统助手配对", "telegram助手配对", "tg配对", "bot配对", "助手白名单"),
    "assistant-tg-mode": ("退出系统助手", "退出助手模式", "助手模式退出", "新建助手会话"),
    "assistant-wecom-pair": ("企业微信系统助手", "系统助手企微配对", "企微助手接入"),
    "assistant-wecom-confirm": ("微信助手按钮", "微工作台按钮", "企微助手交互"),
    "assistant-confirm": ("系统助手权限", "系统助手确认", "助手操作权限", "助手确认按钮"),
    "assistant-memory": ("系统助手记忆", "助手长期记忆", "助手记忆设置"),
    "assistant-skills": ("系统助手技能", "系统助手添加技能", "技能管理"),
    "assistant-reservations": ("系统助手预约", "系统助手定时", "助手定时预约"),
    "assistant-notifications": ("系统助手通知", "助手结果通知", "助手预约结果"),
    "assistant-source": ("系统助手改源码", "系统助手补丁", "助手修改插件"),
    "assistant-docker-source": ("系统助手修改核心", "系统助手docker补丁"),
    "assistant-issue": ("系统助手issue", "助手github反馈", "助手issue权限"),
    "assistant-web": ("系统助手联网", "助手联网搜索", "助手网页读取"),
    "assistant-mcp": ("mcp", "mcp接入", "系统助手mcp", "助手外部工具"),
    "assistant-sandbox": ("沙箱", "系统助手沙箱", "沙箱设置"),
    "assistant-queue": ("系统助手排队", "助手执行限制", "助手token上限"),
    "assistant-appearance": ("系统助手外观", "系统助手人物", "悬浮助手", "悬浮人物"),
    "assistant-history": ("系统助手历史", "助手会话记录", "助手聊天记录"),
    "assistant-subagents": ("子助手", "子代理", "系统助手子代理", "助手多任务"),
    "quick-open": ("快捷搜索", "快速搜索", "搜索入口", "快捷入口", "全局搜索"),
    "dashboard-layout": ("仪表盘", "仪表板", "首页卡片", "首页排版", "仪表盘布局", "卡片排序"),
    "appearance-local": ("外观设置", "外观同步", "主题同步", "背景同步", "偏好同步"),
    "installation-stats": ("安装量", "安装数量", "匿名上报", "匿名统计设置"),
    "service-health": ("健康接口", "健康检测", "存活检测", "就绪检测", "服务健康"),
    "plugin-organization": ("插件分类", "插件收藏", "插件常用", "插件列表", "插件紧凑模式"),
    "plugin-clones": ("插件多开", "插件克隆", "分身", "插件分身管理"),
    "plugin-pages": ("独立页面", "功能页面", "侧栏入口", "插件侧栏", "插件功能入口"),
    "plugin-dashboard": ("仪表盘插件", "插件首页卡片", "插件仪表盘入口"),
    "theme-glass": ("主题", "背景", "透明", "玻璃效果", "透明模式", "背景图片", "自定义主题"),
    "license-setup": ("授权", "授权码", "激活码", "激活", "授权入口", "授权设置"),
    "license-scope": ("授权范围", "免费范围", "未授权范围", "免费功能", "市场只有几个插件"),
    "license-network": ("授权有效期", "授权联网", "授权离线", "授权失效", "授权续验"),
    "license-transfer": ("解绑授权", "授权解除绑定", "授权换绑", "授权换服务器"),
    "license-sync": ("授权同步", "授权插件同步", "插件同步失败"),
    "ui-refresh": ("界面更新", "刷新页面", "页面刷新", "刷新提示", "网页更新提示"),
}


def _short_request_core(text, *, strip_suffix=False):
    """Strip only bounded request wrappers, never arbitrary sentence content."""
    if not isinstance(text, str) or not text.strip() or len(text) > 180 or "\n" in text:
        return None
    value = unicodedata.normalize("NFKC", text).lower().strip()
    if value.startswith(("/", "@", ".")) or re.search(r"https?://|[<>]", value):
        return None
    value = re.sub(r"\s+", "", value).strip("?？!！。.,，:： ")
    value = re.sub(r"^(?:(?:请|麻烦)?(?:问(?:一下|下)|请教(?:一下|下)?|求教|求助|求(?:个|一下|一份)?|"
                   r"给(?:我)?(?:发)?(?:个|一份|一下|下)?|发(?:我)?(?:个|一份|一下|下)?|想(?:了解|知道|看)|"
                   r"有没有|哪里有|哪儿有)|请问|请|麻烦)", "", value, count=1)
    if strip_suffix:
        value = re.sub(r"(?:在哪里|在哪(?:里|儿)?|入口|链接|地址|教程|使用方法|操作步骤|怎么(?:用|弄|配|设置|配置)|"
                       r"如何(?:用|配置|设置)|是什么|有吗|呢|吗|啊|呀)$", "", value, count=1)
    value = re.sub(r"^awbothub(?:的)?(?=.)", "", value, count=1)
    return re.sub(r"[\W_]+", "", value) or None

# Topic + intent pairs recognize ordinary group questions, not a growing list
# of exact sentences. Specific symptoms outrank generic product-name aliases.
# Answers still come only from the verified, bundled FAQ entries.
_NATURAL_FAQS = tuple((key, re.compile(topic, re.I), re.compile(intent, re.I), score)
                     for key, topic, intent, score in (
    ("cookie-sync", r"(?<![a-z0-9_])cookie(?:cloud)?(?![a-z0-9_])",
     r"同步(?:不|没)|同步.{0,8}(?:不上|不了|失败)", 220),
    ("cookie-missing", r"(?<![a-z0-9_])cookie(?:cloud)?(?![a-z0-9_])",
     r"失效|过期|读不到|没登录|未登录|不生效", 225),
    ("bot", r"(?<![a-z0-9_])bot(?![a-z0-9_])|机器人",
     r"收不到|没收到|(?:不|没)(?:再)?(?:发|推送|回)|发不出|发不了|没反应|不工作", 210),
    ("wecom-callback", r"企业微信|企微|微工作台",
     r"回调|(?:收|发|接收|发送).{0,8}(?:图片|文件|指令)|(?:图片|文件).{0,8}(?:收|发)", 225),
    ("save", r"配置|设置|保存",
     r"(?:存|保存)(?:不|没)|保存.{0,12}(?:没了|丢|原样|恢复)|(?:配置|设置).{0,8}(?:丢|没了|不生效)", 220),
    ("schedule", r"定时|任务|时间.{0,3}到|到点",
     r"不跑|没跑|没运行|没执行|不执行|没触发|不触发|没签到|不签到|没反应|不生效", 225),
    ("browser-queue", r"cloakbrowser|chromium|浏览器",
     r"排队|等.{0,8}名额|被占用|单会话", 225),
    ("page-down", r"网页|页面|界面|面板|端口|反代",
     r"进不去|打不开|开不了|连不上|访问不了|连接失败|不通|\b50[0234]\b", 220),
    ("password", r"管理员|网页|登录|密码",
     r"忘.{0,8}密码|密码.{0,8}忘|重置.{0,8}密码", 220),
    ("routes", r"通知|推送|渠道",
     r"绑定|关联|路由|目的地|指定|选.{0,6}渠道|发到哪|发给谁", 210),
    ("proxy", r"代理|(?<![a-z0-9_])socks5(?![a-z0-9_])",
     r"配|设置|填|弄|接入|连不上|不通|用不了", 205),
    ("full-backup", r"备份|迁移|搬家|还原|恢复",
     r"备份.{0,8}(?:数据|系统|平台)|数据.{0,8}备份|迁移.{0,12}(?:服务器|机器|设备)|(?:如何|怎么|办法|想|求).{0,8}(?:备份|迁移|还原|恢复)", 190),
    ("install", r"安装|部署|平台|系统|awbothub|awbotnest|docker|compose",
     r"(?:求|要|发).{0,8}(?:安装|部署).{0,8}(?:教程|步骤|文档|方法)|(?:怎么|如何|咋|怎样).{0,8}(?:安装|部署|装)|(?:安装|部署).{0,8}(?:教程|步骤)", 185),
    ("update", r"平台|系统|awbothub|awbotnest|docker|compose", r"更新|升级", 185),
    ("plugin-update", r"插件", r"更新|升级|重载", 210),
    ("plugin-activity", r"插件活动|操作数|成功数|插件.{0,6}统计", r"零|为0|是0|没有|不增加|统计|怎么|为什么", 242),
    ("plugin-discovery", r"仓库", r"自动发现|命名|没被发现|contrib", 242),
    ("logs-live", r"日志", r"旧记录|不更新|实时|断线|暂停|重复通知", 242),
    ("dev-browser-sdk", r"cloakbrowser|浏览器|viewport|no_viewport|release_channel", r"启动参数|sdk|viewport|no_viewport|release_channel|资源释放", 243),
    ("plugin-clones", r"插件|分身", r"分身|多份|多个实例|独立配置", 235),
    ("plugin-pages", r"插件|功能页", r"功能页|独立页|侧栏|侧边栏|功能入口", 235),
    ("plugin-dashboard", r"插件", r"仪表盘|仪表板|卡片", 236),
    ("dashboard-layout", r"首页|仪表盘|仪表板|布局", r"手机|电脑|布局|共用|独立|同步|拖动", 215),
    ("theme-glass", r"透明|玻璃|主题", r"主题|玻璃|模糊|遮罩|透明度|怎么设置|定制", 230),
    ("dev-ui-toolbox", r"插件|(?<![a-z0-9_])ui(?![a-z0-9_])", r"ui.{0,4}工具箱|组件库|桥接|工具箱.{0,6}(?:接入|使用|支持)", 235),
    ("command-latency", r"人形|命令|telegram|\.ai|\.zf|\.生图", r"慢|延迟|响应|秒回|耗时", 230),
    ("license-network", r"系统授权|激活码|未授权|(?:平台|系统).{0,6}授权|(?<![a-z0-9_])pro(?![a-z0-9_])",
     r"联网|离线|断网|过期|失效|凭证|租约|续验|有效期|长期", 236),
    ("license-transfer", r"系统授权|激活码|(?:平台|系统).{0,6}授权|(?<![a-z0-9_])pro(?![a-z0-9_])",
     r"换.{0,6}(?:服务器|设备|机器|绑定)|迁移|重建|接管|重复绑定|绑定.{0,4}(?:其他|别的|另一)|解绑|解除", 237),
    ("license-sync", r"授权|激活码", r"同步|下载|重试同步|已授权.{0,8}(?:插件|市场)", 238),
    ("license-scope", r"授权|激活码|内置插件", r"未授权|内置|免费|插件范围|能用哪些|五个", 230),
    ("license-setup", r"系统授权|激活码|(?:平台|系统).{0,6}授权", r"怎么|如何|在哪|填写|输入|入口|激活|绑定", 205),
    ("plugin-install", r"插件", r"装好|装完|装上|安装|启用|配置|设置|下一步", 180),
    ("arm", r"(?<![a-z0-9_])(?:nas|arm(?:64)?|aarch64|amd64|x86_64)(?![a-z0-9_])|树莓派",
     r"装|运行|支持|架构", 205),
    ("cron", r"定时|运行|执行|签到|cron",
     r"每天.{0,10}(?:[零一二三四五六七八九十0-9].{0,2}(?:点|时)|早上|晚上)|每周|时间怎么设|执行周期", 200),
    ("api", r"(?<![a-z0-9_])api(?![a-z0-9_])|开放接口",
     r"鉴权|认证|请求头|密钥|文档", 205),
    ("api-boundaries", r"(?<![a-z0-9_])api(?![a-z0-9_])|开放接口",
     r"发.{0,6}文件|企微.{0,6}文件|助手.{0,8}配对", 230),
    ("appearance-local", r"主题|背景|界面偏好|插件分组",
     r"(?:换|更换|清除|清空).{0,8}(?:浏览器|域名|数据)|(?:没了|丢了|丢失|不见|不保存)", 240),
    ("ai-setup", r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型|服务商",
     r"模型列表.{0,12}(?:没有|找不到|不全)|(?:添加|接入|配).{0,8}(?:ai|服务商)|ai.{0,8}(?:添加|接入|配)", 200),
    ("browser-update", r"cloakbrowser|chromium|浏览器", r"更新|升级|下载|安装", 231),
    ("browser-channels", r"cloakbrowser|chromium|浏览器",
     r"(?<![a-z0-9_])(?:stable|preview|arm(?:64)?|amd64|x64|windows|linux)(?![a-z0-9_])|架构|内核通道", 230),
    ("cookie-sources", r"cookie|cookiecloud", r"来源|多个|多份|优先级|合并|去重", 230),
    ("remote-cookie-error", r"cookiecloud|远程.{0,4}cookie", r"地址|请求失败|连接失败|同步失败|没反应|解密|密码|uuid", 231),
    ("ai-protocol", r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型|服务商", r"协议|responses|兼容接口|anthropic|gemini", 230),
    ("ai-stats", r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型|token", r"统计|用量|费用|调用记录", 230),
    ("wecom", r"企业微信|企微", r"配置|设置|接入|连不上|不通|通知", 180),
    ("tg-qr", r"telegram|(?<![a-z0-9_])tg(?![a-z0-9_])|人形|登录|登陆",
     r"扫码|二维码", 232),
    ("tg-reconnect", r"telegram|(?<![a-z0-9_])tg(?![a-z0-9_])|人形|用户账号|账号",
     r"掉线|断线|离线|断开|重新连接|自动上线|重连", 232),
    ("otp", r"验证码|两步验证|二步验证|(?<![a-z0-9_])2fa(?![a-z0-9_])",
     r"收不到|没收到|过期|超时|失效|重发|不来|没来|密码|忘记", 233),
    ("config-backup", r"配置包|配置备份|导入配置|导出配置",
     r"恢复|还原|导入|导出|下载|备份|迁移|包含|全部", 232),
    ("dependencies", r"依赖|(?<![a-z0-9_])pip(?![a-z0-9_])|plugin_deps|modulenotfounderror|featurenotfound",
     r"装|慢|失败|错误|缺少|找不到|lxml|no module|tree builder", 232),
    ("ai-permission", r"插件.{0,12}(?:ai|模型)|(?:ai|模型).{0,12}(?:能力|权限)",
     r"未获准|勾选|权限|不能|无法|拒绝|没开|未开", 234),
    ("ai-error", r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型|服务商|生图",
     r"401|403|404|429|限流|认证失败|鉴权失败|余额|模型不存在|model.{0,8}not.found|jsondecodeerror", 233),
    ("ai-latency", r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型",
     r"超时|太慢|很慢|卡住|一直等待|timeout", 229),
    ("service-health", r"healthz|readyz|存活|就绪|健康检查|健康检测",
     r"503|检查|检测|接口|访问|请求|返回|什么意思", 234),
    ("ui-refresh", r"界面有更新|刷新使用|页面断网|网页更新提示|结果待确认|网页草稿",
     r"刷新|更新|断网|提交|保留|确认|草稿", 235),
    ("dev-storage-sql", r"ctx\.storage|插件.{0,8}(?:数据库|存储|sqlite|sql|持久化)",
     r"执行|使用|存|放|路径|目录|数据|sql", 234),
    ("dev-config", r"插件.{0,8}(?:配置页|表单)|(?<![a-z0-9_])(?:schema|vue)(?![a-z0-9_])",
     r"开发|怎么写|如何写|选|接入|表单|schema|vue|保存", 220),
    ("dev-schedule", r"插件|schedule_cron|schedule_interval",
     r"注册.{0,6}(?:任务|定时)|cron.{0,8}(?:没任务|没有任务|没运行)|time\.sleep", 235),
))

# The platform assistant is a distinct feature, not the Telegram/NextFind or
# developer-assistant plugins. Route its questions before generic Bot/AI help.
_ASSISTANT_TOPIC = re.compile(r"系统助手|助手模式|(?:^|[，。！？、：；])\s*(?:这个|那个)?助手|(?:企微|企业微信|微工作台)助手", re.I)
_OTHER_ASSISTANT_TOPIC = re.compile(r"(?:telegram|nextfind|开发者|憨憨|(?<![a-z0-9_])(?:ai|tg|nf))\s*助手", re.I)


def _other_assistant(text):
    return "系统助手" not in text and bool(_OTHER_ASSISTANT_TOPIC.search(text))


_ASSISTANT_FAQS = tuple((key, re.compile(intent, re.I)) for key, intent in (
    ("api-boundaries", r"开放\s*api|api.{0,8}key.{0,8}(?:配对|鉴权|登录|会话|接口)|(?:配对|鉴权|登录|会话|接口).{0,8}api.{0,8}key"),
    ("assistant-subagents", r"子助手|子代理|多代理|子任务|并行.{0,4}(?:任务|调查)|分工"),
    ("assistant-history", r"历史|清空.{0,4}(?:会话|对话)|删除.{0,4}(?:会话|对话)|新建.{0,4}(?:会话|对话)|会话列表"),
    ("assistant-appearance", r"人物|角色|气泡|悬浮|通知中心|未读通知|拖动位置"),
    ("assistant-voice", r"语音|转写|录音|音频|\bogg\b|\bamr\b"),
    ("assistant-sandbox", r"沙箱|broker|runner"),
    ("assistant-mcp", r"(?<![a-z0-9_])mcp(?![a-z0-9_])|外部工具|stdio"),
    ("assistant-issue", r"(?<![a-z0-9_])issue(?![a-z0-9_])|提交.{0,8}(?:github|问题|反馈)"),
    ("assistant-docker-source", r"编译|可信.{0,4}清单|(?:docker|容器).{0,10}(?:核心|源码|代码)|(?:核心|源码|代码).{0,10}(?:docker|容器)"),
    ("assistant-source", r"源码|代码|补丁"),
    ("assistant-notifications", r"预约.{0,8}通知|(?:暂停|删除).{0,4}预约|预约.{0,4}(?:暂停|删除)|结果.{0,4}通知|重启.{0,6}任务"),
    ("assistant-attachments", r"当前任务尚未结束|停止|关闭.{0,4}窗口|关掉.{0,4}窗口|附件.{0,8}(?:不能|没反应|失败)|(?:不能|无法).{0,6}发附件"),
    ("assistant-wecom-confirm", r"微工作台|普通微信|交互卡片|(?:企微|企业微信).{0,8}(?:确认|按钮)"),
    ("assistant-memory", r"记忆|偏好|记住|不记得"),
    ("assistant-skills", r"技能"),
    ("assistant-reservations", r"预约|定时|(?<![a-z0-9_])cron(?![a-z0-9_])|每天|每周|明天.{0,6}(?:点|时)"),
    ("assistant-queue", r"排队|超时|名额|一直等待|次数|轮数|token.{0,8}(?:限制|上限|额度)|(?:限制|上限|额度).{0,8}token"),
    ("assistant-images", r"图片|截图|识图|视觉|文本附件|附件.{0,8}(?:限制|大小|格式)"),
    ("dev-actions", r"插件.{0,8}(?:按钮|动作)|(?:按钮|动作).{0,8}插件|ctx\.action|agent_exposed"),
    ("assistant-tg-mode", r"退出|新会话|助手模式"),
    ("assistant-wecom-pair", r"(?:企微|企业微信).{0,24}(?:配对|接入|回调|通知|响应|反应|聊天|白名单)|(?:配对|接入|回调).{0,16}(?:企微|企业微信)"),
    ("assistant-tg-pair", r"配对|(?<![a-z0-9_])(?:bot|tg)(?![a-z0-9_])|telegram|群里|群聊|私聊|白名单"),
    ("assistant-confirm", r"确认|拒绝|权限|只读|改.{0,6}(?:配置|设置|代理)|密钥|密码|cookie|token|api.{0,8}key|shell|任意.{0,4}(?:文件|执行)|运行.{0,6}(?:命令|python)"),
    ("assistant-web", r"联网|网页|搜索资料|浏览器"),
    ("assistant-start", r"模型|启用|开启|查询|工具|配置|设置|怎么用|入口|安装"),
))
_SPOKEN_QUESTION = re.compile(
    r"哪儿|上哪|何处|请教|求教|求.{0,8}(?:教程|步骤|方法|文档)|"
    r"^(?:安装|部署|备份|迁移)(?:教程|步骤|用法)\s*[?？]*$|"
    r"(?:有|哪位).{0,8}(?:大佬|大神|人).{0,6}(?:知道|会|懂)|"
    r"(?:想|不会|不太会|不懂).{0,18}(?:设置|配置|配|安装|部署|备份|迁移|运行)|"
    r"(?:不会|不太会).{0,8}(?:弄|用).{0,6}(?:代理|插件|配置)|干啥|下一步|"
    r"同步不上|同步不了|进不去|访问不了|访问失败|保存不了|存不住|发不出|发不了|不发消息|连不上|掉线|断线|离线|没签到|不签到|没登录|未登录|读不到|没生效|"
    r"无法|异常|卡住|卡死|断开|闪退|超时|白屏|空白页|缺少依赖|no module|tree builder|验证码.{0,8}(?:没来|不来)|密码.{0,8}忘记|"
    r"保存.{0,12}(?:没了|丢|原样|恢复)|找不到|忘.{0,8}密码|排队|网页.{0,8}50[0234]|"
    r"模型列表.{0,12}(?:没有|不全)|(?:命令|人形).{0,8}(?:响应慢|延迟|卡顿)|"
    r"(?:吗|么|不)[啊呀呢]?\s*[?？!！。]*$", re.I)
_RESOLVED = re.compile(
    r"(?:解决了|搞定了|成功了|恢复正常了?|修好了|同步好了|安装好了|更新好了|配置好了|保存成功|正常运行了?|已经好了|现在好了|没问题了)"
    r"(?:[啊呀呢哈\s!！。，,]|谢谢|感谢.{0,12})*$")
_EXPERIENCE_CHAT = re.compile(r"(?:有人|谁|大家).{0,8}(?:用过|试过|听说过)|(?:这个|哪个)模型.{0,8}(?:好用|便宜)|"
                              r"(?:主题|卡片|界面|海报|票据).{0,8}(?:好看|难看|漂亮|美观|喜欢)")


def _question_intent(text):
    # A resolution announcement is not a new request for help. A later problem
    # ("同步好了，但插件还是没登录") does not match this end-of-message guard.
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        return False
    if _RESOLVED.search(text):
        return False
    if _EXPERIENCE_CHAT.search(text) and not re.search(r"配置|设置|安装|部署|报错|失败|怎么|如何", text):
        return False
    return bool(_QUESTION.search(text) or _SPOKEN_QUESTION.search(text))


def _documentation_topic(text):
    """Recognize explicit document requests, not mentions in ordinary chat."""
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        return None
    value = _normal(text).strip().strip("?？!！。.,，:： ")
    if value.startswith(("/", "@")):
        return None  # Addressing/commands belong to the existing event router.
    value = re.sub(r"\s+", "", value)
    match = re.fullmatch(
        r"(?:(?:请|麻烦)?(?:给(?:我)?(?:发)?(?:一份|一个|个|一下|下)?|发(?:一份|一个|个|一下|下)?|"
        r"求(?:一份|一个|个|一下|下)?|找(?:一下|下)?|看(?:一下|下)?|有没有|哪里有|哪儿有|有)|请问|问下|请|麻烦)?"
        r"(?:awbothub(?:的)?)?"
        r"(?P<topic>插件开发文档|开发者文档|开发文档|插件开发指南|开发指南|插件开发规范|开发规范|"
        r"开发手册|插件开发手册|使用文档|平台文档|官方文档|帮助文档|使用手册|用户手册|操作手册|"
        r"使用指南|入门指南|说明书|wiki文档|文档|手册|wiki|官网|官方网站|官网首页|帮助)"
        r"(?:在哪(?:里|儿)?|在哪里|地址|链接|入口|有吗|吗|呢|怎么(?:找|看)|发(?:我)?(?:看看|一下|下)?)?",
        value,
    )
    if not match:
        return None
    return "development" if "开发" in match["topic"] else "user"


def _needs_setting_detail(text):
    return bool(re.search(r"(?:找不到|不知道|不清楚).{0,6}(?:设置|配置).{0,4}(?:入口|在哪|页面)", text))


def _units(text):
    return len(text.encode("utf-16-le")) // 2


def _cut(text, limit):
    result, count = [], 0
    for char in text:
        width = 2 if ord(char) > 0xFFFF else 1
        if count + width > limit:
            break
        result.append(char)
        count += width
    return "".join(result)


def _normal(text):
    return unicodedata.normalize("NFKC", text).lower()


def _slug(link):
    """Resolve a wiki link without ever allowing another repository or host."""
    value = html.unescape(str(link)).strip().strip("<>")
    if not value or value.startswith(("#", "//")):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    if parsed.scheme or parsed.netloc:
        if parsed.scheme != "https" or parsed.netloc.lower() != "github.com":
            return None
        path = parsed.path
    elif value.startswith("/"):
        path = parsed.path
    else:
        path = parsed.path
        if path.startswith("./"):
            path = path[2:]
        if "/" in path:
            return None
    # Read old bundled links as aliases, but always render the current, real
    # manual URL. No other repository, arbitrary path or host is trusted.
    prefixes = ("/AWdress/AWBotHub/wiki/", "/AWdress/AWBotHub/blob/main/docs/guide/",
                "/AWdress/AWBotHub/tree/main/docs/guide/", "/AWdress/AWBotNest/wiki/")
    matched = next((prefix for prefix in prefixes if path.lower().startswith(prefix.lower())), None)
    if matched is not None:
        path = path[len(matched):]
    elif path.startswith("/"):
        return None
    slug = unquote(path)
    if slug.endswith(".md"):
        slug = slug[:-3]
    slug = slug.replace(" ", "-")
    if not re.fullmatch(r"[A-Za-z0-9\u0080-\uffff][A-Za-z0-9_\-\u0080-\uffff]{0,159}", slug):
        return None
    if any(unicodedata.category(c).startswith("C") for c in slug):
        return None
    if slug.lower().endswith((".png", ".jpg", ".svg", ".gif", ".webp")):
        return None
    return slug


def _links(markdown):
    return {slug for value in re.findall(r"(?<!!)\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", markdown)
            if (slug := _slug(value))}


def _readable_tables(markdown):
    """Flatten Markdown tables to original header/value pairs, outside code."""
    lines = markdown.splitlines()
    result, cursor, in_code = [], 0, False

    def cells(line):
        return [value.strip().replace(r"\|", "|") for value in re.split(r"(?<!\\)\|", line.strip().strip("|"))]

    while cursor < len(lines):
        line = lines[cursor]
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and "|" in line and cursor + 1 < len(lines):
            headers = cells(line)
            separator = cells(lines[cursor + 1])
            if len(headers) >= 2 and len(separator) == len(headers) and all(re.fullmatch(r":?-{3,}:?", value) for value in separator):
                rows, end = [], cursor + 2
                while end < len(lines) and "|" in lines[end]:
                    values = cells(lines[end])
                    if len(values) != len(headers):
                        break
                    rows.append("• " + "；".join(header + "：" + value for header, value in zip(headers, values)))
                    end += 1
                if rows:
                    result.extend(rows)
                    cursor = end
                    continue
        result.append(line)
        cursor += 1
    return "\n".join(result)


def _plain(markdown):
    output, in_code = [], False
    for line in _readable_tables(markdown).splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
            output.append("")
            continue
        if not in_code:
            line = re.sub(r"!\[([^\]]*)\]\([^)]*\)", "", line)
            line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
            line = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: m[1] or m[2], line)
            line = re.sub(r"`([^`]+)`", r"\1", line)
            line = re.sub(r"^\s*#{1,6}\s+", "", line)
            line = re.sub(r"^\s*[-*+]\s+", "• ", line)
        output.append(line)
    text = "\n".join(output)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


_FILLERS = ("请问", "想问", "一下", "怎么", "如何", "为什么", "为何", "什么", "是否", "能不能", "可不可以",
            "怎么办", "帮我", "平台", "awbothub", "awbotnest", "没有", "不了", "可以", "这个", "那个", "请", "吗", "呢", "啊", "的", "了")
_ALIASES = (("企微", "企业微信"), ("tg", "telegram"), ("忘记密码", "管理员 密码"),
            ("定时没运行", "插件 定时"), ("docker安装", "docker 安装 部署"),
            ("ai设置", "ai 配置 模型"), ("cookie同步", "cookie 同步 cookiecloud"))


def _query_tokens(question):
    normalized = _normal(question)
    for source, target in _ALIASES:
        if source in normalized:
            normalized += " " + target
    for word in _FILLERS:
        normalized = normalized.replace(word, " ")
    tokens = set(re.findall(r"[a-z0-9]+(?:[_-][a-z0-9]+)*", normalized))
    for word in re.findall(r"[\u3400-\u9fff]+", normalized):
        if len(word) == 1:
            continue
        if len(word) <= 6:
            tokens.add(word)
        tokens.update(word[i:i + 2] for i in range(len(word) - 1))
    return {token for token in tokens if len(token) >= 2}, normalized.strip()


def _sections(pages):
    result = []
    for slug, doc in sorted(pages.items()):
        text = doc["text"]
        title = next((line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("# ")), slug)
        parents, body, heading, in_code = {}, [], title, False

        def emit():
            plain = _plain("\n".join(body))
            if not plain:
                return
            # Paragraph windows keep a large table/code section from dominating answers.
            paragraphs = re.split(r"\n\s*\n", plain)
            chunk = ""
            for paragraph in paragraphs:
                if chunk and len(chunk) + len(paragraph) > 1800:
                    result.append({"slug": slug, "title": title, "heading": heading, "text": chunk})
                    chunk = ""
                while len(paragraph) > 1800:
                    if chunk:
                        result.append({"slug": slug, "title": title, "heading": heading, "text": chunk})
                        chunk = ""
                    result.append({"slug": slug, "title": title, "heading": heading, "text": paragraph[:1800]})
                    paragraph = paragraph[1800:]
                if paragraph:
                    chunk += ("\n\n" if chunk else "") + paragraph
            if chunk:
                result.append({"slug": slug, "title": title, "heading": heading, "text": chunk})

        for line in text.splitlines():
            if line.lstrip().startswith("```"):
                in_code = not in_code
            match = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line) if not in_code else None
            if match:
                emit()
                body = []
                level = len(match[1])
                parents = {key: value for key, value in parents.items() if key < level}
                parents[level] = match[2]
                heading = " / ".join(value for key, value in sorted(parents.items()) if key > 1) or title
            else:
                body.append(line)
        emit()
        # Keep a concise parent procedure too: an installation answer must not
        # stop at "open a terminal" merely because the next instruction is H3.
        for match in re.finditer(r"^##\s+(.+)\n([\s\S]*?)(?=^##\s|\Z)", text, re.M):
            if not re.search(r"^###\s", match[2], re.M):
                continue
            plain = _plain(match[2])
            if plain:
                result.append({"slug": slug, "title": title, "heading": match[1].strip(),
                               "text": plain[:1800], "overview": True})
    return result


class WikiLibrary:
    def __init__(self, ctx, reader=None):
        self.ctx = ctx
        # Kept for existing callers only; never invoked, even on a cache miss.
        self.reader = reader
        self.state = None
        self.lock = asyncio.Lock()
        self.index = []
        self.faqs = []
        self.last_refresh_error = False
        self.status_text = "尚未载入内置手册"
        self.load_attempted = False

    async def load(self):
        if self.load_attempted:
            return
        await self.refresh(force=True)

    def _reindex(self):
        self.index = _sections({slug: self.state["documents"][slug] for slug in self.state["pages"]})

    @staticmethod
    def _read_faqs(documents, version):
        path = Path(__file__).with_name("wiki_faq.json")
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024:
            raise ValueError("内置问答文件无效")
        with path.open("rb") as stream:
            data = stream.read(128 * 1024 + 1)
        if len(data) > 128 * 1024:
            raise ValueError("内置问答超过大小限制")
        source = json.loads(data)
        if not isinstance(source, dict) or source.get("schema") != 1 or source.get("platform_version") != version:
            raise ValueError("内置问答版本无效")
        entries = source.get("entries")
        if not isinstance(entries, list) or not 1 <= len(entries) <= 120:
            raise ValueError("内置问答数量无效")
        seen = set()
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or entry["id"] in seen:
                raise ValueError("内置问答标识无效")
            seen.add(entry["id"])
            if entry.get("page") not in documents or not isinstance(entry.get("question"), str) or len(entry["question"]) > 100:
                raise ValueError("内置问答来源或标题无效")
            for key, low, high, max_chars in (("aliases", 1, 30, 120), ("points", 2, 4, 240), ("evidence", 1, 8, 240)):
                values = entry.get(key)
                if not isinstance(values, list) or not low <= len(values) <= high or any(not isinstance(v, str) or not v.strip() or len(v) > max_chars for v in values):
                    raise ValueError("内置问答字段无效")
            section = entry.get("section")
            if not isinstance(section, str):
                raise ValueError("内置问答章节无效")
            page = documents[entry["page"]]["text"]
            heading = re.search(r"^(#{1,6})\s+" + re.escape(section) + r"\s*$", page, re.M)
            if heading is None:
                raise ValueError("内置问答章节不存在：" + entry["id"])
            rest = page[heading.end():]
            end = next((match.start() for match in re.finditer(r"^(#{1,6})\s+", rest, re.M) if len(match[1]) <= len(heading[1])), len(rest))
            original = _normal(_plain(rest[:end]))
            if any(_normal(evidence) not in original for evidence in entry["evidence"]):
                raise ValueError("内置问答原文依据未匹配：" + entry["id"])
        return entries

    @staticmethod
    def _read_builtin():
        root = DOCS_DIR.resolve(strict=True)

        def read_file(name, limit):
            original = root / name
            target = original.resolve(strict=True)
            if original.is_symlink() or target.parent != root or not target.is_file():
                raise ValueError("内置手册文件位置无效")
            if target.stat().st_size > limit:
                raise ValueError("内置手册文件超过大小限制")
            with target.open("rb") as stream:
                data = stream.read(limit + 1)
            if not data or len(data) > limit:
                raise ValueError("内置手册为空或超过大小限制")
            return data

        source = json.loads(read_file("source.json", 32 * 1024))
        if not isinstance(source, dict) or type(source.get("schema")) is not int or source["schema"] != 1 or source.get("source") != WIKI:
            raise ValueError("内置手册来源清单无效")
        if source.get("hash_normalization") != "utf8-lf-no-bom":
            raise ValueError("内置手册校验规范无效")
        version = source.get("platform_version")
        snapshot = source.get("snapshot_date")
        if not isinstance(version, str) or not re.fullmatch(r"v\d+(?:\.\d+){1,5}", version):
            raise ValueError("内置手册适用版本无效")
        if not isinstance(snapshot, str) or date.fromisoformat(snapshot).isoformat() != snapshot:
            raise ValueError("内置手册快照日期无效")
        entries = source.get("pages")
        if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_PAGES:
            raise ValueError("内置手册篇数无效")
        documents, total = {}, 0
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("内置手册篇目无效")
            slug = entry.get("slug")
            if not isinstance(slug, str) or _slug(slug) != slug or slug in documents:
                raise ValueError("内置手册文件名无效")
            filename = _PAGE_FILES.get(slug, slug + ".md")
            if entry.get("file") != filename:
                raise ValueError("内置手册文件名无效")
            checksum = entry.get("sha256")
            if not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
                raise ValueError("内置手册校验值无效")
            data = read_file(filename, MAX_PAGE_BYTES)
            total += len(data)
            if total > MAX_TOTAL_BYTES:
                raise ValueError("内置手册总量超过安全限制")
            text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != checksum:
                raise ValueError("内置手册完整性校验未通过")
            if not text.startswith("# ") or text.splitlines()[0][2:].strip() != entry.get("title"):
                raise ValueError("内置手册标题与来源清单不一致")
            documents[slug] = {"text": text}
        if "Home" not in documents:
            raise ValueError("内置手册缺少首页")
        state = {"schema": 1, "documents": documents, "pages": sorted(documents),
                 "platform_version": version, "snapshot_date": snapshot}
        state["faq"] = WikiLibrary._read_faqs(documents, version)
        return state, _sections(documents)

    async def refresh(self, force=False):
        async with self.lock:
            if self.load_attempted and not force:
                return {"ok": not self.last_refresh_error, "message": self.status_text}
            self.load_attempted = True
            try:
                candidate, index = await asyncio.to_thread(self._read_builtin)
                self.state, self.index = candidate, index
                self.faqs = candidate["faq"]
                self.last_refresh_error = False
                self.status_text = "内置手册 %s · %s 篇 · 快照 %s（离线检索）" % (
                    candidate["platform_version"], len(candidate["pages"]), candidate["snapshot_date"])
                return {"ok": True, "message": self.status_text}
            except Exception as exc:
                self.last_refresh_error = True
                if self.state:
                    self.status_text = "内置手册重新读取失败（%s），继续使用已加载的 %s 手册" % (type(exc).__name__, self.state["platform_version"])
                else:
                    self.status_text = "内置手册读取失败（%s），请重新安装插件；未请求网络文档" % type(exc).__name__
                return {"ok": False, "message": self.status_text}

    def search(self, question):
        """Return relevant verbatim sections, or an empty list for no evidence."""
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            return []
        tokens, _ = _query_tokens(question)
        if not tokens or not self.index:
            return []
        # Normalize each cached section once per question, not once per token.
        # A pasted log should never turn hundreds of token normalizations into
        # an event-loop stall; overly broad requests need a more focused question.
        if len(tokens) > 96:
            return []
        indexed = [(item, _normal(item["title"]), _normal(item["heading"]), _normal(item["text"]))
                   for item in self.index]
        counts = {token: sum(token in (title + " " + heading + " " + body)
                             for _, title, heading, body in indexed) for token in tokens}
        scored = []
        question_normal = _normal(question)
        is_problem = bool(re.search(r"失败|出错|报错|错误|无法|不到|没|不运行|不生效|异常|为什么|为何", question_normal))
        wants_steps = not is_problem and bool(re.search(r"安装|同步|配置|设置|部署|备份", question_normal))
        for item, title, heading, body in indexed:
            matches = [token for token in tokens if token in title or token in heading or token in body]
            if not matches:
                continue
            score = 0.0
            for token in matches:
                weight = 1 + math.log((len(self.index) + 1) / (counts[token] + 1))
                score += weight * ((2.5 if token in title else 0) + (4 if token in heading else 0)
                                   + min(2, body.count(token)))
            meaningful = [token for token in matches if re.search(r"[a-z0-9]", token)
                          or token in title or token in heading or counts[token] < len(self.index) * 0.45]
            if not meaningful:
                continue
            coverage = len(matches) / max(1, len(tokens))
            required_codes = {token for token in tokens if re.fullmatch(r"\d{3,}", token)}
            if required_codes and not required_codes.issubset(matches):
                continue
            if len(tokens) >= 5 and not any(re.search(r"[a-z0-9]", token) for token in tokens) and coverage < 0.4:
                continue
            if len(matches) == 1 and len(tokens) >= 5 and coverage < 0.25:
                continue
            if score < 5:
                continue
            score *= 0.55 + coverage
            # A section's topic matters more than accidental mention in a giant table.
            if any(token in heading for token in meaningful):
                score *= 1.2
            if wants_steps:
                if re.search(r"为什么|不到|失败|排查|错误|注意什么|常见问题", heading):
                    score *= 0.25
                if item["heading"] == item["title"]:
                    score *= 0.6
                if item.get("overview"):
                    score *= 1.25
                    if "推荐" in heading and not re.search(r"远程|已有|手动|compose", question_normal):
                        score *= 1.7
                if re.search(r"安装", question_normal) and re.search(r"安装前|更新|前准备", heading):
                    score *= 0.4
                if re.search(r"设置|配置", question_normal) and "插件" not in question_normal and "插件" in heading:
                    score *= 0.6
            scored.append((score, item))
        scored.sort(key=lambda row: (-row[0], row[1]["slug"], row[1]["heading"]))
        return [{**item, "score": round(score, 3)} for score, item in scored[:3]]

    @staticmethod
    def _compact(text):
        return re.sub(r"[\W_]+", "", _normal(text))

    def _best_faq(self, question):
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            return None
        text = _normal(question)
        compact = self._compact(text)
        request_cores = {_short_request_core(question), _short_request_core(question, strip_suffix=True)} - {None}
        # Fillers may separate topic and action in ordinary Chinese questions.
        spoken = re.sub(r"为什么|怎么|怎样|如何|为啥|请问|一直|突然|已经|还是|我的|这个|那个|咋|啊|呢|呀", "", compact)
        found = []
        entries = {entry["id"]: entry for entry in self.faqs}
        other_assistant = _other_assistant(text)
        if not other_assistant and _ASSISTANT_TOPIC.search(text):
            for key, intent in _ASSISTANT_FAQS:
                if key in entries and intent.search(text):
                    found.append((240, False, entries[key]))
                    break
        for key, topic, intent, score in _NATURAL_FAQS:
            if key not in entries or not topic.search(text) or not intent.search(text):
                continue
            if key in {"install", "update"} and "插件" in text:
                continue
            if key == "bot" and re.search(r"企业微信|企微|微工作台", text):
                continue
            if key == "api" and re.search(r"(?<![a-z0-9_])ai(?![a-z0-9_])|模型", text):
                continue
            if key == "full-backup" and re.search(r"配置包|导入配置|导出配置|配置备份", text):
                continue
            if key == "plugin-install" and re.search(
                    r"cookie|(?<![a-z0-9_])ai(?![a-z0-9_])|企微|企业微信|代理|依赖|pip|cron|开发|源码|schema|vue|ctx\.", text):
                continue
            found.append((score, False, entries[key]))
        for entry in self.faqs:
            if other_assistant and entry["page"] == "System-Assistant":
                # Existing explicit pairing aliases ("TG助手配对") describe
                # the system assistant, not the Telegram-assistant plugin.
                # Do not let that exception capture general plugin questions.
                if entry["id"] != "assistant-tg-pair" or not any(
                        self._compact(alias) in request_cores
                        for alias in entry["aliases"] + list(_SHORT_FAQ_ALIASES.get(entry["id"], ()))):
                    continue
            # A plugin's lifecycle is not an instruction to redeploy the platform.
            if "插件" in compact and entry["id"] in {"install", "update"}:
                continue
            for alias in entry["aliases"] + list(_SHORT_FAQ_ALIASES.get(entry["id"], ())) + [entry["question"]]:
                needle = self._compact(alias)
                # Polite wrappers do not make a supported help keyword stop
                # being explicit. Extra aliases never match by substring.
                short_alias = alias in _SHORT_FAQ_ALIASES.get(entry["id"], ())
                exact = needle in request_cores if short_alias else compact == needle or needle in request_cores
                if short_alias and not exact:
                    continue
                if re.fullmatch(r"[a-z0-9_]+", alias, re.I):
                    present = bool(re.search(r"(?<![a-z0-9_])" + re.escape(_normal(alias)) + r"(?![a-z0-9_])", text))
                else:
                    present = len(needle) >= 3 and (needle in compact or needle in spoken)
                if exact or present:
                    found.append((250 + len(needle) if exact else 100 + min(40, len(needle)), exact, entry))
        if not found:
            return None
        found.sort(key=lambda item: (-item[0], item[2]["id"]))
        score, exact, entry = found[0]
        return {"entry": entry, "score": score, "exact": exact}

    def should_answer(self, text):
        """Recognize supported short topics/questions, without answering group chat."""
        if not isinstance(text, str) or not text.strip() or len(text) > 2000 or not self.index:
            return False
        if _documentation_topic(text):
            return True
        match = self._best_faq(text)
        if match and match["exact"]:
            return True  # e.g. "CookieCloud", "ARM", "企微回调".
        question = _question_intent(text)
        if not question:
            return False
        if _needs_setting_detail(text):
            return True
        if match:
            return True
        normalized = _normal(text)
        if not any(re.search(r"(?<![a-z0-9_])" + re.escape(topic) + r"(?![a-z0-9_])", normalized)
                   if re.fullmatch(r"[a-z0-9]+", topic) else topic in normalized for topic in _TOPICS):
            return False
        results = self._answer_sections(text)
        return bool(results and results[0]["score"] >= 25)

    def _answer_sections(self, question):
        results = self.search(question)
        if not results:
            return []
        if _other_assistant(question):
            results = [item for item in results if item["slug"] != "System-Assistant"]
        if re.search(r"图片|文件|打印", question) and not re.search(r"企微|企业微信|微工作台|微信", question):
            results = [item for item in results if "企业微信" not in item["heading"]]
        # "这个插件支持图片吗" is not evidence that the question concerns the
        # WeCom callback merely because that page mentions plugins and pictures.
        if "插件" in question and not re.search(
                r"cookie|telegram|(?<![a-z0-9_])(?:bot|ai|api)(?![a-z0-9_])|企微|企业微信|通知|代理|模型|浏览器|备份", question, re.I):
            results = [item for item in results if item["slug"] in {"Plugins", "Plugin-Development"}
                       or (item["slug"] == "Troubleshooting" and "插件" in item["heading"])]
        return results

    def _render_short(self, title, points, page, *, excerpt=False):
        url = PAGE_ROOT + quote(page, safe="")
        prefix = "<b>" + html.escape(_cut(title, 70)) + "</b>\n"
        version = html.escape(self.state["platform_version"])
        footer = '\n\n<i>内置手册 ' + version + '</i> · <a href="' + url + '">手册原文</a>'
        if self.last_refresh_error:
            footer += "\n<i>重读失败，使用已加载手册。</i>"
        output = []
        for point in points[:4]:
            rendered = "• " + html.escape(point)
            if _units(prefix + "\n".join(output + [rendered]) + footer) <= MAX_REPLY_UNITS:
                output.append(rendered)
                continue
            budget = MAX_REPLY_UNITS - _units(prefix + "\n".join(output) + footer) - 5
            if budget >= 25:
                # Escape one character at a time to keep entities and Unicode whole.
                fragment, units = [], 0
                for char in point:
                    escaped = html.escape(char)
                    if units + _units(escaped) > budget:
                        break
                    fragment.append(escaped)
                    units += _units(escaped)
                output.append("• " + "".join(fragment).rstrip() + "…")
            break
        return prefix + "\n".join(output) + footer

    def _documentation_answer(self, topic):
        # Fixed official links only. Full API specifications are linked, not
        # fetched or misrepresented as part of the bundled Wiki knowledge.
        if topic == "development":
            root = "https://github.com/AWdress/AWBotHub/blob/main/docs/"
            rows = (
                (("开发入门", PAGE_ROOT + "Plugin-Development"),
                 ("插件开发规范", root + "PLUGIN_GUIDE.md")),
                (("UI 工具箱", root + "PLUGIN_GUIDE.md#界面工具箱"),
                 ("命令响应", root + "PLUGIN_GUIDE.md#人形命令响应优化"),
                 ("开放 API", root + "API.md")),
            )
            title = "AWBotHub 开发文档"
            note = "开发入门已内置；完整规范和接口请打开对应链接。"
        else:
            rows = ((("官网", "https://www.awhub.cn/"),
                     ("Wiki 使用手册", "https://www.awhub.cn/#/wiki/start"),
                     ("首次部署教程", "https://www.awhub.cn/#/wiki/installation")),)
            title = "AWBotHub 使用文档"
            note = "首次部署先看安装教程；功能配置与常见问题查阅 Wiki。\n也可以直接在群里提出具体问题。"
        links = [" · ".join('<a href="' + html.escape(url, quote=True) + '">'
                            + html.escape(label) + "</a>" for label, url in row)
                 for row in rows]
        return ("<b>" + title + "</b>\n" + "\n".join(links) + "\n\n" + note
                + "\n\n<i>内置手册 " + html.escape(self.state["platform_version"]) + "</i>")

    async def answer(self, question):
        await self.refresh()
        if not self.index:
            return '<b>内置手册暂不可用</b>\n请重新载入手册或重新安装插件。\n<a href="' + WIKI + '">打开官方手册</a>'
        documentation = _documentation_topic(question)
        if documentation:
            return self._documentation_answer(documentation)
        if _question_intent(question) and _needs_setting_detail(question) and not self._best_faq(question):
            return "你想设置哪一项？例如 Bot 通知、企微回调、Cookie、AI 或插件。\n说一下具体功能，我再给你操作步骤。"
        matched = self._best_faq(question)
        if matched:
            entry = matched["entry"]
            return self._render_short(entry["question"], entry["points"], entry["page"])
        results = self._answer_sections(question)
        if not results or results[0]["score"] < 25:
            return '<b>手册里暂未找到明确答案</b>\n请补充功能名称或完整报错，我不会猜测。\n<i>内置手册 ' + html.escape(self.state["platform_version"]) + '</i> · <a href="' + WIKI + '">查看官方手册</a>'
        item = results[0]
        tokens, _ = _query_tokens(question)
        sentences = [part.strip(" •\t") for part in re.split(r"\n+|(?<=[。！？])", item["text"]) if part.strip(" •\t")]
        ranked = sorted(enumerate(sentences), key=lambda pair: (-sum(token in _normal(pair[1]) for token in tokens), pair[0]))
        selected = sorted(ranked[:3], key=lambda pair: pair[0])
        points = [_cut(value, 140) + ("…" if _units(value) > 140 else "") for _, value in selected]
        return self._render_short(item["heading"], points, item["slug"], excerpt=True)

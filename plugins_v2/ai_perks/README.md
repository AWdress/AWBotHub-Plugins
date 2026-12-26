# AI 福利快讯

当前版本 **1.0.0**

用平台 AI 从官方公开公告中提取临时额度重置、限时加量、限免折扣和故障补偿，通过平台 Telegram Bot 发送中文快讯。无需登录个人 AI 账号。

## 使用

1. 在平台配置文本 AI，允许本插件使用。选择可向目标群组或频道发消息的 Telegram Bot。开启置顶时，群组需授予置顶权限，频道需授予发布及编辑权限。
2. 在「发布」中每行填写一个负数群组或频道 ID，也可填公开的 @用户名。选择产品、活动类型，保存并启用。
3. 等待首轮检查或点击「立即检查并发布」。每个来源首次成功读取时只记下已有内容。以后手动检查也会向配置的目标发布新活动。
4. 「查看来源和发布记录」显示来源状态、待识别数、近期公告和投递异常。仪表盘只读取本地记录。

## 来源与频率

| 监控范围 | 公开来源 | 默认间隔 |
|---|---|---|
| ChatGPT、Codex | [OpenAI 新闻](https://openai.com/news/rss.xml)、[服务状态](https://status.openai.com/history.rss)、[Codex 更新](https://learn.chatgpt.com/docs/changelog/rss.xml) | 15 分钟，Codex 更新 30 分钟 |
| Claude、Claude Code | [服务状态](https://status.claude.com/history.rss)、[Anthropic 新闻](https://www.anthropic.com/news)、[帮助中心活动文章索引](https://support.claude.com/sitemap.xml) | 15 分钟、30 分钟、3 小时 |
| Gemini | [Google 官方博客](https://blog.google/products-and-platforms/products/gemini/rss/) | 15 分钟 |
| Grok | [服务状态](https://status.x.ai/feed.xml)、[更新日志](https://docs.grok.com/developers/release-notes) | 15 分钟、30 分钟 |
| Cursor | [更新日志](https://cursor.com/changelog/rss.xml) | 15 分钟 |
| GitHub Copilot | [GitHub 更新日志](https://blog.github.com/changelog/feed/)、[服务状态](https://www.githubstatus.com/history.rss) 中的 Copilot 条目 | 15 分钟 |
| DeepSeek | [官方文档最新公告](https://api-docs.deepseek.com/) | 30 分钟 |

常规间隔可以设置为 5 到 180 分钟。大索引和更新页保留各自的最短间隔。定时任务每分钟检查本地到期时间，外部请求沿用平台代理。提供缓存标记的来源支持条件请求，单个来源异常时延后重试。

**可选 X 动态** 默认关闭。另需开通 [X 近期搜索 API](https://docs.x.com/x-api/posts/search-posts-recent) 并填写应用 Bearer Token，[读取可能收费](https://docs.x.com/x-api/getting-started/pricing)。开启后合并查询选中产品的官方账号和部分开发者账号（包括 @thsottiaux、@bcherny），过滤转推，最短间隔 30 分钟，每轮最多 30 条。手动检查不会绕过 X 间隔。未开启时，只有 X 发布的消息可能收不到。

## 消息规则

- 仅候选公开文段及关联活动摘要交给平台 AI。校验活动证据和产品范围，附原始来源。常规个人额度刷新、普通版本更新和无补偿的故障通知不属于监控目标。官方没有事先宣布的活动无法提前预测。
- 相同来源按链接和内容指纹识别变更。跨来源结合原文证据、活动时间及 AI 归并，尽量只保留一条主消息。内容变更时编辑已记录的原消息。不同 Bot 和目标分别记录。
- 有明确时间时转换为北京时间，默认开始前 30 分钟、结束前 60 分钟回复原消息提醒，设为 0 可分别关闭。首次发布已在提醒窗口内时跳过该次重复提醒。没有确切时间时只发公告。
- 网络异常后无法判断是否送达的主消息不会自动重发，请在群内核实。置顶失败单独重试。平台 AI 未授权或解析异常时，候选保留最多 48 小时。已结束的活动不再推送。
- 公开来源可能有延迟、改版或缺失，AI 摘要和自动归并可能有误。具体权益、时区、地区及资格以官方公告为准。

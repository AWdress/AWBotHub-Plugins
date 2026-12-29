# AI 福利快讯

当前版本 **1.0.4**

用平台 AI 从官方公开公告和开发者动态 RSS 中提取临时额度重置、限时加量、限免折扣和故障补偿，通过平台 Telegram Bot 发送中文快讯。默认来源已内置，无需寻找 RSS 地址、填写 X Token 或登录个人 AI 账号。平台 AI 与 Telegram Bot 仍需配置。

## 使用

1. 在平台配置文本 AI，允许本插件使用。选择可向目标群组或频道发消息的 Telegram Bot。开启置顶时，群组需授予置顶权限，频道需授予发布及编辑权限。
2. 在「发布」中每行填写一个负数群组或频道 ID，也可填公开的 @用户名。选择产品、活动类型，保存并启用。
3. 等待首轮检查或点击「立即检查并发布」。每个来源首次成功读取时只记下已有内容。以后手动检查也会向配置的目标发布新活动。
4. 启用后日志显示来源数、目标数量和抓取调度周期。每轮实际抓取都会记录各来源结果与检查摘要；AI 识别、发布、更新、置顶及提醒有进度和结果，失败显示退避或投递待核对原因。未到期的空轮不刷日志，不输出凭据、公告正文或目标标识。「查看来源和发布记录」与仪表盘只读取本地记录。尚未配置目标时提示原因，不注册空任务；配置完成后保存并重载。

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
| ChatGPT、Codex 开发者动态 | [thsottiaux RSS](https://fxtwitter.com/thsottiaux/feed.xml)，失败时切换 [备用 RSS](https://teapawt.org/thsottiaux/rss) | 30 分钟 |
| Claude / Claude Code 开发者动态 | [bcherny RSS](https://fxtwitter.com/bcherny/feed.xml)，失败时切换 [备用 RSS](https://teapawt.org/bcherny/rss) | 30 分钟 |

常规间隔可以设置为 5 到 180 分钟，“公告与动态抓取”按选中来源中最短的有效周期注册，不再固定每分钟检查。大索引、更新页和开发者动态保留各自的最短间隔，在到期后的抓取轮读取。提供缓存标记的来源支持条件请求，单个来源异常时退避，外部请求沿用平台代理。

活动提醒、候选分析和投递重试由一个平台托管计时器按实际到期时间唤醒，没有待办时休眠；不是隐藏的一分钟循环，不抓取 RSS。每批最多分析三条候选，批间至少一分钟；失败遵守退避，不重放结果不明的投递。到期业务仍经平台授权、并发及超时检查，停用或重载会取消等待和在途任务。

**免费开发者动态（RSS）** 默认开启，仅随选中产品读取上述两个账号。来源为第三方转发，消息标注“未核验原文”并链接到对应账号的原始 X 帖子，不冒充官网核验。RSS 不需要付费 X API，但不保证完整、及时或长期可用；超过 7 天无有效动态会显示来源异常，也可能是账号暂未更新。不会发布其他账号的转推，镜像、重复或追踪链接统一为原始帖子链接。来源故障不会阻断官网公告。手动检查不会绕过 30 分钟最短间隔。

**可选 X API** 默认关闭。另需开通 [X 近期搜索 API](https://docs.x.com/x-api/posts/search-posts-recent) 并填写应用 Bearer Token，[读取可能收费](https://docs.x.com/x-api/getting-started/pricing)。开启后合并查询选中产品的官方账号和部分开发者账号（包括 @thsottiaux、@bcherny），过滤转推，最短间隔 30 分钟，每轮最多 30 条。`@thsottiaux` 同时关联 ChatGPT、Codex。它是可选补充，未配置时免费 RSS 与官网公告仍正常运行；未被这些来源覆盖的 X 独家消息可能遗漏。

## 消息规则

- 仅候选公开文段及关联活动摘要交给平台 AI。校验活动证据和产品范围，附原始来源。第三方转发是未核验资料，不把转发者个人说法当作官方承诺。常规个人额度刷新、普通版本更新和无补偿的故障通知不属于监控目标。官方没有事先宣布的活动无法提前预测。
- 相同来源按链接和内容指纹识别变更。跨来源结合原文证据、活动时间及 AI 归并，尽量只保留一条主消息。内容变更时编辑已记录的原消息。不同 Bot 和目标分别记录。
- 开发者短帖可结合该账号最近的明确重置公告判断。间接表述同时校验本条和前文证据，并附前文链接；其他账号的转推或引用不作为该作者的承诺。不同日期的新重置不会仅因措辞相同而合并。
- 从旧版升级后，已有开发者来源会一次性重查最近 48 小时的已读内容，识别原先漏掉的短帖。首次启用仍只建立基线。已有活动和投递记录继续用于去重，来源故障按原有规则退避。
- 有明确时间时转换为北京时间，默认开始前 30 分钟、结束前 60 分钟回复原消息提醒，设为 0 可分别关闭。首次发布已在提醒窗口内时跳过该次重复提醒。没有确切时间时只发公告。
- 网络异常后无法判断是否送达的主消息不会自动重发，请在群内核实。置顶失败单独重试。平台 AI 未授权或解析异常时，候选保留最多 48 小时。已结束的活动不再推送。
- 公开来源可能有延迟、改版或缺失，AI 摘要和自动归并可能有误。具体权益、时区、地区及资格以官方公告为准。

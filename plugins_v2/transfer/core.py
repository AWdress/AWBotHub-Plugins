# =============================================================================
# AWBotHub 插件：多站点转账（transfer）
#
# 监听多个 PT 站群里的「转账 bot」消息，记录每笔转入/转出，按用户累计生成排行榜。
# 站点全部可配置（一行一个），用一个通用 handler 监听所有配置的群，按 chat_id 分派。
#
# 迁移自 AWLottery 的多站点转账 + 排行榜。规范：禁止 import pyrogram/core/config/...，
# 一切走 ctx。私有辅助见 _sites.py / _records.py / _leaderboard.py（包内 from . 导入）。
#
# 迁移决策：
#   1. 不依赖平台 transfer_service/DB —— 转账记录存 ctx.kv，排行榜在 Python 里聚合。
#   2. 不用转账 hook（那是给炸弹用的）—— 本插件自己监听各站点转账 bot。
#   3. 多站点合一：原来每站点一个文件，现在配置驱动，一个 handler 统管。
#   4. 排行榜默认输出文本；装了 imgkit+wkhtmltoimage 时可选出图。
#   5. wait_time → 通知前的随机延迟（notify_delay_min/max）。
#   6. MY_TGID → ctx.owner_id；通知走 ctx.notify。
#
# 解析差异（读完原项目 transform_*.py 确认）：
#   - audiences/hddolby/azusa/zm：同一回复链形态，仅金额正则不同 → parser=reply。
#   - springsunday/mock：回复链相同，但金额取「+金额」消息 → parser=plus。
#   - hdsky：实体解析 + outgoing 缓存，形态特殊 → parser=hdsky（专用分支）。
#   - ptvicomo：站点已关停，去除（原为 parser=reply）。
#   - u2dmhy：不是监听器（是带 cookie 的 HTTP 送礼命令），与「监听转账记录排行榜」
#     无关，不迁入本插件。
# =============================================================================

import asyncio
import random
import re
import time
import unicodedata
from decimal import Decimal, InvalidOperation

from ._sites import (
    build_active_sites, detect_direction, counterparty_message,
    plus_amount_message, extract_amount_from_text, extract_plus_amount,
    user_identity, builtin_site_keys,
)
from ._records import RecordStore
from ._ssd_requests import SSDRequests
from ._ssd_rich import content as _ssd_content, keyboard as _inline_keyboard
from ._ssd_receipt import (
    parse_ssd_receipt, parse_ssd_confirmation_amount, parse_ssd_success_amount,
)
from . import _leaderboard as lb
from ._command_runtime import CommandTasks

# 站点（群组ID/转账bot/货币/解析方式）全部内置写死在 _sites.py 的 _BUILTIN_SITES，
# 用户只通过 Vue 界面（frontend/src/Config.vue）的每站点开关决定是否监听/致谢/上榜。


__plugin__ = {
    "name": "多站点转账",
    "id": "transfer",
    "version": '2.1.7',
    "requirements": ["Pillow>=10.0", "imgkit>=1.2"],
    "author": "AWdress",
    "scope": "user",
    "default_enabled": False,
    "render_mode": "vue",
    "description": "监听多个PT站群的转账bot，记录转入/转出并生成排行榜。站点群组/bot内置，用户只开关每站点功能。自带 Vue 配置界面 + 排行榜管理。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/transfer.png",
    "changelog": "v2.0.17 减少无关编辑消息的前置查询\n- 已知无关发送者在读取身份和回复链前本地退出\n- 保留未知身份、频道 ID 与不限制 Bot 的原始校验路径，不改变记账和去重\n\nv2.0.16 命令与转账监听快速筛选\n- 无关消息先按站点和原转账口令本地过滤，不再预载发送者与回复链\n- 排行榜命令直接分派，不查询业务未使用的身份与回复消息\n- 保留 SSD 固定及随机金额验证、HDSky 缓存、成功回执鉴权和记账去重\n\nv2.0.15 减少 SSD 无关回执日志\n- 与本账号无关、没有本人转账关联的群消息静默忽略，不再误报未记账警告\n- 保留本人回执关联异常提示，不改变成功判定、记账与防重复逻辑\n\nv2.0.12 拆分 SSD 自动确认功能\n- SSD 转账自动确认移至独立的 SSD 助手，本插件不再点击确认按钮\n- 保留原始请求、确认页实际金额缓存及成功回执记账、致谢和排行榜\n- 保留独立回执关联与持久去重，升级不清空历史记录\n\nv2.0.11 支持 SSD 随机金额转账\n- 支持 +下限-上限 口令的自动确认与排行榜\n- 以官方确认页和成功回执的实际转出额记账，不取上下限、税费或到账额\n- 保留独立回执关联和持久去重；实额冲突、越界或关联不明确时不记账\n\nv2.0.10 修复 SSD 独立成功回执不发榜\n- 支持删除确认提示后另发成功消息，以及五分钟免确认时的独立回执\n- 持久保存原转账关联，按群组、双方真实账号和金额核对，不靠昵称或金额猜测\n- 新回执、编辑回执和重启仍按原请求去重；无法唯一关联时明确提示\n\nv2.0.9 兼容 SSD 小额转账回执\n- SSD 官方机器人回复 +1 请求时，支持以 💸 开头的简短成功回执\n- 按 Telegram 无格式原文解析回执和转账口令，避免加粗等格式导致漏触发\n- 保留确认、预览、失败与取消排除，以及原始请求持久去重\n\nv2.0.8 修复 SSD 新版确认与提前记账\n- 兼容新版确认转账提示，只按官方机器人明确的按钮文字自动确认\n- 待确认、税费预览和取消消息不记账，仅在明确成功回执后更新排行榜\n- SSD 按原始转账请求持久去重，避免延迟编辑、多条回执和重启后重复入账\n\nv2.0.14 平台扩展接口适配\n- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n\nv2.0.13 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv2.0.6 修复 SSD 确认与 ZmPT 延迟\n- SSD 大额确认改用 Telethon 原生按钮坐标并按按钮文字选择单次或 5 分钟确认\n- 恢复 ZmPT 电力致谢与榜单发送前固定等待约 11 秒\n\nv2.0.3 修复普通 Telegram HTML 显示\n- 群内致谢、文字排行榜和图片说明显式启用 HTML 解析\n- 不再显示 <b>、<blockquote>、<i> 等原始标签\n\nv1.0.30 美化 Premium 富文本排行榜\n- 表格启用 Telegram 原生边框与斑马纹\n- 排名、用户、次数和累计金额按内容统一对齐\n- 前三名用户与名次加粗突出，累计金额右对齐显示\n\nv1.0.29 修复 Premium 富文本发送参数\n- 移除 Kurigram 2.2.24 不支持的 reply_to_message_id 参数\n- 富文本排行榜改为独立消息发送，确保原生表格正常显示\n- 文本回退仍保持回复原消息的行为\n\nv1.0.28 接入平台原生 Rich Message\n- 使用 ctx.user.send_rich() 发送 Premium 富文本表格\n- 发送前通过 supports_native_rich() 检查当前用户账号能力\n- 排行榜命令成功发送富文本后自动删除原命令消息\n- 普通账号或发送失败时继续回退排版文本榜\n\nv1.0.27 修复富文本表格被静默降级\n- 不再把 Rich Message HTML 误发到普通消息接口\n- 当前 Kurigram 未提供用户账号 Rich Message 接口时直接回退正常文本榜\n- 配置页补充 Premium 与平台能力要求\n\nv1.0.26 新增 Premium 富文本表格\n- 排行榜输出新增 Kurigram HTML 富文本表格模式\n- 自动致谢榜与排行榜命令均支持表格输出\n- 表格发送失败时自动回退文本榜\n- 配置页明确标注仅 Telegram Premium 会员可用\n\nv1.0.25 修复文本排行榜不发送\n- 群内致谢与打赏榜/赏赐榜改为独立开关，单独开启排行榜也会正常发送\n- 文本模式可仅发送排行榜，不再依赖群内致谢开关\n- 图片模式与图片失败回退文本同样支持仅排行榜输出\n\nv1.0.24 修复 hdsky 转账解析\n- 修复无条件取发送者导致对手方识别错误，改为仅在缺对手方时回退取发送者\n\nv1.0.23 更新插件 Logo\n- 增加与插件功能匹配的酷炫专属图标，并同步插件卡片与市场展示\n\nv1.0.22 修复用户名前导空白占位\n- 排行榜、通知、致谢和日志展示用户名时先移除首尾空白，再执行长度截断\n- 全空白用户名统一显示为未知用户\n\nv1.0.21 移除 Telegram 原生表格\n- 原生表格只能通过 Bot API 发送，无法使用监听账号在站点群输出，因此移除该选项及相关发送逻辑\n- 已保存原生表格选项的旧配置自动回退为文本排行榜\n\nv1.0.20 优化超长用户名显示\n- 日志、通知、致谢和各类排行榜中的超长用户名统一截断并以 ... 省略\n- 完整用户名仍保留在内部记录中，不影响用户聚合\n\nv1.0.19 优化原生表格不可用时的回退\n- 修复分配 Bot 不在目标群时反复请求并刷出 chat not found 警告\n- 首次失败明确提示 Bot 入群要求，后续直接回退文本\n\nv1.0.18 新增 Telegram 原生表格输出\n- 排行榜输出形式新增 Bot API Rich Message 原生表格\n- 原生表格使用边框和斑马纹，支持群内致谢榜及排行榜命令\n- Bot 不在目标群、无权限或服务端不支持时自动回退文本\n\nv1.0.17 完善多站点转账与排行榜\n- 修复站点转账识别、排行榜渲染与管理面板兼容问题",
}

__plugin__["changelog"] = 'v2.1.0 接入平台 UI 工具箱\n- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n\n' + __plugin__["changelog"]

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.1.1 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = "v2.1.2 修复 SSD 成功回执关联\n- 兼容新版内联确认按钮，可靠缓存确认消息与实际金额，预览不记账\n- 区分论坛话题根引用与真实转账回复，按同话题和已核实双方严格关联\n- 细分缺失缓存、引用不匹配、身份金额冲突和多候选原因，不猜测同额历史转账\n- 保留本人请求校验、持久防重和成功后通知排行榜；本插件不点击确认按钮\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v2.1.3 单条海报图文\n- 致谢、自动榜单和榜单查询统一单条海报，保留独立开关、回复对象与自动清理。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = "v2.1.4 恢复原排行榜样式\n- 恢复原有排行榜图片、Premium 富文本表格和文本输出，沿用已保存的输出形式\n- 移除误加入的典藏海报／简洁票据样式，不改变其他插件的展示\n- 保留 SSD 成功回执关联、记账防重、原有致谢及自动清理行为\n\n" + __plugin__["changelog"]

__plugin__["changelog"] = 'v2.1.5 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v2.1.6 适配 SSD 新版转账回执\n- 兼容引用区金额、富文本转账完成回执和带删除按钮的 +1 短回执\n- 抽奖和确认预览不计入榜单，成功回执按原请求去重，保留原排行榜样式\n\n' + __plugin__["changelog"]

__plugin__["changelog"] = 'v2.1.7 修复 SSD 原生富文本回执不入榜\n- 读取独立富文本正文和用户链接，识别 +1 短回执、直接回复和独立成功消息\n- 确认卡只缓存不记账，成功后按原请求去重，加载时显示 SSD 监听和榜单开关\n\n' + __plugin__["changelog"]

# vue 模式无 config_schema：配置默认值集中此处备查（后端各处 ctx.config.get(k, 默认) 已带默认，
# 前端 Config.vue 用同一套默认初始化表单）。站点默认标签见 _sites._BUILTIN_SITES 的 default_on。
DEFAULTS = {
    "site_audiences": ["on", "notify", "lb_in", "lb_out"],
    "site_hddolby": ["on", "notify", "lb_in", "lb_out"],
    "site_azusa": ["on", "notify", "lb_in", "lb_out"],
    "site_zm": ["on", "notify", "lb_in", "lb_out"],
    "site_springsunday": ["on", "notify", "lb_in", "lb_out"],
    "site_hdsky": ["on", "notify", "lb_in", "lb_out"],
    "site_hhanclub": ["on", "notify", "lb_in", "lb_out"],
    "site_mocktest": [],
    "rank_output": "image", "rank_size": 10, "rank_command": "转账排行",
    "notify_delay_min": 0, "notify_delay_max": 0,
    "owner_notify": False,
}


async def setup(ctx):
    command_tasks = CommandTasks(ctx)
    cfg = ctx.config
    store = RecordStore(ctx)
    await store.initialize()
    ctx.add_cleanup(store.close)
    from ._surfaces import register, number
    async def dashboard_overview():
        from ._sites import builtin_site_keys
        rows = []
        for key, label, currency, _ in builtin_site_keys():
            agg = store._load_agg(key)
            incoming = agg.get("in", {}) if isinstance(agg, dict) else {}
            outgoing = agg.get("out", {}) if isinstance(agg, dict) else {}
            incoming = incoming.values() if isinstance(incoming, dict) else []
            outgoing = outgoing.values() if isinstance(outgoing, dict) else []
            amount_in = number(sum(number(row.get("total")) for row in incoming if isinstance(row, dict)))
            amount_out = number(sum(number(row.get("total")) for row in outgoing if isinstance(row, dict)))
            rows.append({"label": label, "value": f"转入 {amount_in:g} / 转出 {amount_out:g} {currency}"})
        return {"rows": rows, "message": "各站币种分别计算，仅展示当前实例已确认入账统计，不合并金额。"}
    register(ctx, dashboard_overview, title="多站点转账", page=True)
    ssd_requests = SSDRequests(ctx)
    await ssd_requests.initialize()

    # hdsky 专用：缓存自己发出的回复消息（"+金额"），key=chat_id → 被回复消息id
    hdsky_pay_cache: dict[int, int] = {}
    # hdsky 专用：缓存「别人回复我的 +金额」的发送者（含真实 uid），供转入方向取对手方 uid。
    # 每条 (金额, uid, name, 单调时间戳)，广播到达时按金额匹配最近一条。
    hdsky_get_senders: list[tuple[float, int, str, float]] = []

    def _sites():
        """根据每站点开关构建 {chat_id: [SiteConfig]}（群组/bot 内置写死）。"""
        return build_active_sites(ctx.config)

    def _rank_size() -> int:
        try:
            return int(ctx.config.get("rank_size", 10) or 10)
        except (ValueError, TypeError):
            return 10

    async def _remember_ssd(command, chat_id, confirmation_id=None, actual_amount=None):
        snapshot = _ssd_request_snapshot(command, chat_id, confirmation_id, actual_amount)
        if snapshot is not None:
            return await ssd_requests.remember(snapshot)
        return None

    async def _prepare(event):
        """Adapt a Telethon event to the synchronous transfer parsers."""
        message = event.message
        try:
            message._v2_sender = await event.get_sender()
        except Exception:
            message._v2_sender = None
        reply = None
        try:
            if getattr(event, "is_reply", False) or getattr(message, "reply_to_msg_id", None):
                reply = await event.get_reply_message()
        except Exception:
            reply = None
        if reply is not None:
            try:
                reply._v2_sender = await reply.get_sender()
            except Exception:
                reply._v2_sender = None
            try:
                nested = await reply.get_reply_message()
            except Exception:
                nested = None
            if nested is not None:
                try:
                    nested._v2_sender = await nested.get_sender()
                except Exception:
                    nested._v2_sender = None
                reply._v2_reply = nested
            message._v2_reply = reply
        return message

    sites = _sites()
    ssd = next((site for group in sites.values() for site in group if site.site_name == "springsunday"), None)
    ctx.log.info("多站点转账已启用，群数=%s，SSD 监听=%s，转入榜=%s，转出榜=%s",
                 len(sites), bool(ssd), bool(ssd and ssd.leaderboard), bool(ssd and ssd.payleaderboard))

    # ── handler 1：缓存自己发出的 SSD 请求与 HDSky 回复 ──────────────────────
    @ctx.on_message(incoming=False, outgoing=True)
    async def cache_outgoing_reply(event):
        try:
            sites = _sites().get(event.chat_id)
            if not sites:
                return
            message = event.message
            if (any(s.site_name == "springsunday" for s in sites)
                    and _ssd_request_spec(_transfer_text(message)) is not None):
                message = await _prepare(event)
                await _remember_ssd(message, event.chat_id)
            if not any(s.parser == "hdsky" for s in sites):
                return
            rid = getattr(message, "reply_to_msg_id", None)
            if rid:
                hdsky_pay_cache[event.chat_id] = rid
        except Exception as e:
            ctx.log.warning("缓存转出请求失败: %s", e)

    # ── handler 1b：缓存 SSD/HDSky 中「别人回复我的 +金额」请求 ────────────────
    @ctx.on_message(incoming=True)
    async def cache_incoming_plus(event):
        try:
            sites = _sites().get(event.chat_id)
            if not sites:
                return
            message = event.message
            ssd_request = (any(s.site_name == "springsunday" for s in sites)
                           and _ssd_request_spec(_transfer_text(message)) is not None)
            mm = (re.match(r"^\+?\s*(\d+(?:\.\d+)?)\s*$", (message.text or "").strip())
                  if any(s.parser == "hdsky" for s in sites) else None)
            if not ssd_request and mm is None:
                return
            message = await _prepare(event)
            if ssd_request:
                await _remember_ssd(message, event.chat_id)
            if not mm:
                return
            rtm = getattr(message, "_v2_reply", None)
            # 必须是「回复我」的 +金额（对方要转给我）
            if not (rtm and getattr(rtm, "_v2_sender", None)
                    and getattr(rtm._v2_sender, "is_self", False)):
                return
            fu = getattr(message, "_v2_sender", None)
            if not fu or getattr(fu, "is_self", False):
                return
            uid, name = user_identity_from_user(fu)
            now = time.monotonic()
            hdsky_get_senders[:] = [x for x in hdsky_get_senders if now - x[3] <= 120]
            hdsky_get_senders.append((round(float(mm.group(1)), 4), uid, name, now))
        except Exception as e:
            ctx.log.warning("缓存转入请求失败: %s", e)

    # ── handler 2：通用转账监听（所有配置群的 bot 消息）──────────────────────────
    @ctx.on_message(incoming=True)
    async def on_transfer_bot(event):
        client = event.client
        try:
            sites = _sites().get(event.chat_id)
            if not sites:
                return
            sender_id = getattr(event, "sender_id", None)
            # Telegram marks channel IDs as negative values, whereas the legacy
            # site matcher compares the resolved entity's raw ID. Keep that and
            # unknown IDs / unrestricted sites on the original lookup path.
            if (type(sender_id) is int and sender_id > 0
                    and all(s.bot_id != 0 and s.bot_id != sender_id for s in sites)):
                return
            message = await _prepare(event)
            fu = getattr(message, "_v2_sender", None)
            if not fu:
                return
            # 找到匹配的站点配置（按发送者 id；bot_id=0 不校验）。
            # 注意：不额外要求 is_bot —— 原项目 azusa/zm 的转账通知账号按 id 直接匹配、
            # 并未要求是 bot（其它站点用 create_bot_filter 才带 is_bot）。TG 用户 id 唯一，
            # 仅按 id 匹配既能命中所有站点，又不会误配，还修好了 azusa/zm 不触发的问题。
            site = None
            for s in sites:
                if s.bot_id == 0 or fu.id == s.bot_id:
                    site = s
                    break
            if site is None:
                return

            if site.site_name == "springsunday":
                text = _ssd_content(message).text
                if getattr(message, "fwd_from", None) or text.lstrip().startswith("🎁"):
                    return  # 同一机器人也发布抽奖，奖品和口令不能当作转账回执。
                command = getattr(message, "_v2_reply", None)
                pending = _ssd_confirmation_pending(message)
                actual_amount = (parse_ssd_confirmation_amount(message) if pending
                                 else parse_ssd_success_amount(message))
                snapshot = await _remember_ssd(
                    command, event.chat_id, message.id if pending else None, actual_amount,
                )
                if pending:
                    return
                if snapshot is not None:
                    if (actual_amount is None and not _plus_transfer_succeeded(
                            message, site, request_amount=snapshot["amount"])):
                        if not text.strip() or text.lstrip().startswith("💸"):
                            ctx.log.warning("SSD 本人相关回执未识别为成功，未记账（消息 %s，富文本=%s）",
                                            message.id, bool(getattr(message, "rich_message", None)))
                        return
                    if snapshot["amount"] is None:
                        ctx.log.warning("SSD 随机转账未取得实际金额，未记账（消息 %s）", message.id)
                        return
                    if await ssd_requests.bind(snapshot, message.id, amount=snapshot["amount"]) is None:
                        ctx.log.warning("SSD 回执关联未保存，未记账（消息 %s）", message.id)
                        return
                    source_key = (f"{site.site_name}:{snapshot['own_id']}:"
                                  f"{event.chat_id}:{snapshot['command_id']}")
                    target = counterparty_message(message, snapshot["direction"]) or message
                    await _record_and_notify(
                        ctx, store, client, message, target, site, snapshot["direction"],
                        snapshot["user_id"], snapshot["user_name"], float(snapshot["amount"]),
                        _rank_size, source_key=source_key,
                    )
                else:
                    await _handle_ssd_detached(
                        ctx, store, ssd_requests, client, message, site, _rank_size,
                    )
                return

            if site.parser == "hdsky":
                await _handle_hdsky(ctx, store, client, message, site,
                                    hdsky_pay_cache, hdsky_get_senders, _rank_size)
                return

            await _handle_generic(ctx, store, client, message, site, _rank_size)
        except Exception as e:
            ctx.log.error("处理转账消息出错: %s", e)

    # 同时处理编辑回执与删除确认后另发的新回执；SSD 按原始请求去重。
    ctx.on_edited_message()(on_transfer_bot)

    # ── handler 3：排行榜命令（自己发出的 .<命令词>）────────────────────────────
    @ctx.on_message(
        pattern=lambda text: bool(re.match(r"^[./]\s*" + re.escape((ctx.config.get("rank_command") or "转账排行").strip()) + r"(?=\s|$)", (text or "").strip())),
        incoming=False, outgoing=True, interactive=True, priority=100,
    )
    async def rank_command(event):
        message = event.message
        try:
            text = (message.text or "").strip()
            cmd_word = (ctx.config.get("rank_command") or "转账排行").strip()
            if not text.startswith(".") and not text.startswith("/"):
                return
            body = text[1:].strip()
            parts = body.split()
            if not parts or parts[0] != cmd_word:
                return
            if not command_tasks.claim(event, "command:rank"):
                return
            args = parts[1:]
            own_media = bool(getattr(message, "media", None) or getattr(message, "photo", None) or getattr(message, "document", None))
            status = await message.reply("处理中…") if own_media else (await message.edit("处理中…") or message)
            await command_tasks.submit(
                "command:rank", lambda: _do_rank_command(ctx, store, status, args, _rank_size),
                name="transfer-rank-command", on_failure=status.edit,
            )
        except Exception as e:
            ctx.log.error("处理排行榜命令出错: %s", type(e).__name__)

    # ── 前端(Config.vue)用的后端接口 ──
    @ctx.on_api("/sites", methods=["GET"])
    async def _api_sites(req):
        """列出全部内置站点（名称/货币/是否已有数据），供排行榜面板选择。"""
        try:
            has_data = set(store.sites_with_data())
        except Exception:  # noqa: BLE001
            has_data = set()
        out = []
        for key, _disp, bonus, _default_on in builtin_site_keys():
            out.append({"name": key, "bonus": bonus, "has_data": key in has_data})
        # 兜底：有数据但不在内置列表里的站点也列出
        for name in has_data:
            if not any(s["name"] == name for s in out):
                out.append({"name": name, "bonus": "", "has_data": True})
        return {"sites": out}

    @ctx.on_api("/leaderboard", methods=["GET"])
    async def _api_leaderboard(req):
        q = getattr(req, "query", {}) or {}
        site = q.get("site") or ""
        direction = q.get("dir") or "in"
        if direction not in ("in", "out"):
            direction = "in"
        try:
            limit = int(q.get("limit") or 10)
        except (ValueError, TypeError):
            limit = 10
        if not site:
            return {"items": []}
        return {"items": store.leaderboard(site, direction, limit)}

    @ctx.on_api("/recent", methods=["GET"])
    async def _api_recent(req):
        import json as _json
        raw = await ctx.storage.get("recent", None)
        if isinstance(raw, str):
            try:
                raw = _json.loads(raw)
            except Exception:  # noqa: BLE001
                raw = []
        items = raw if isinstance(raw, list) else []
        return {"items": list(reversed(items))[:100]}  # 最近在前

    @ctx.on_api("/reset", methods=["POST"])
    async def _api_reset(req):
        data = req.json or {}
        site = data.get("site")
        if not site:
            return {"ok": False, "message": "缺少 site"}
        try:
            store.reset_site(site)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": str(e)}
        return {"ok": True}


async def teardown(ctx):
    ctx.log.info("多站点转账插件已停用")


# 转账失败/确认类提示词：命中则不是一笔成功转账，跳过。
# 对齐原项目 cmct_pay_keyword（排除 转账金额过大/余额不足/转账失败）+ ssd「请确认你的转账」。
# 对 reply 解析的站点，其金额正则本身要求「成功/转账成功」等字样，天然不会命中失败消息；
# 但 plus 解析（springsunday/mock）金额取自「+金额」消息、不校验 bot 文本，
# 若不排除，bot 回复的「请确认你的转账 / 转账失败」会被误记成一笔转账。
_TRANSFER_SKIP_KEYWORDS = (
    "转账金额过大", "余额不足", "转账失败", "请确认你的转账", "确认你的转账",
    "请确认憨豆转赠", "请输入正确数量", "限额", "失败", "不足", "错误",
    "请确认转账", "转账金额较大", "预计税费", "预计到账", "等待确认", "待确认",
    "取消转账", "转账已取消", "已取消转账", "未成功", "未完成", "尚未",
)


def _transfer_text(message) -> str:
    """读取 Telegram 原文，避免 Telethon 的 text 格式化结果干扰状态与金额匹配。"""
    for field in ("raw_text", "message", "text", "caption"):
        value = getattr(message, field, None)
        if isinstance(value, str) and value:
            return value
    return ""


def _ssd_confirmation_pending(message) -> bool:
    keyboard = _inline_keyboard(message)
    if (_ssd_button_position(keyboard, "once") is not None
            or _ssd_button_position(keyboard, "5min") is not None):
        return True
    # A complete success receipt may contain these words in a linked nickname.
    # Live confirmation buttons always take precedence over receipt text.
    if parse_ssd_success_amount(message) is not None:
        return False
    text = _ssd_content(message).text
    return any(marker in text for marker in (
        "请确认转账", "请确认你的转账", "确认你的转账", "转账金额过大", "转账金额较大",
    ))


def _plus_transfer_succeeded(message, site=None, *, request_amount=None) -> bool:
    """+金额仅是请求；必须有机器人明确的最终转账成功回执才记账。"""
    is_ssd = getattr(site, "site_name", None) == "springsunday"
    text = _ssd_content(message).text if is_ssd else _transfer_text(message)
    if _ssd_confirmation_pending(message) or any(k in text for k in _TRANSFER_SKIP_KEYWORDS):
        return False
    # SSD 的 +1 回执只有“💸 yue / 💸 ++ / 💸 真抠”等短句。
    # 仅为该站精确金额 1 放行开头的成功标志；官方发送者及本人回复链由调用方校验。
    if (is_ssd
            and text.lstrip().startswith("💸") and len(text.strip().splitlines()) == 1
            and not any(marker in text for marker in ("转出金额", "税费", "到账", "取消", "确认", "转账完成"))):
        command = getattr(message, "_v2_reply", None)
        amount = extract_plus_amount(_transfer_text(command))
        if amount is None and request_amount is not None:
            if command is None or _ssd_request_spec(_transfer_text(command)) is not None:
                amount = request_amount
        if re.fullmatch(r"0*1(?:\.0+)?", amount or ""):
            return True
    # 不以单独“成功”或昵称中的字样判断；不认识的状态保守跳过。
    return bool(re.search(
        r"(?:^|[\r\n。！!])\s*(?:[^\w\u3400-\u9fff]\s*)*"
        r"(?:本次)?(?:(?:转[账帐]|转赠|赠送)(?:已)?(?:成功|完成)|"
        r"(?:您|你)?(?:已)?成功(?:转[账帐]|转出|转入|转赠|赠送|到账))"
        r"(?=$|[\s：:，,。！!（(\d])",
        text,
    ))


def _plus_transfer_source_key(message, site, direction: str) -> str | None:
    """按原始请求而非回执/金额去重；缺少可核实来源时不猜测。"""
    command = plus_amount_message(message, direction)
    own_message = command if direction == "out" else getattr(command, "_v2_reply", None)
    own_sender = getattr(own_message, "_v2_sender", None)
    if not own_sender or not getattr(own_sender, "is_self", False):
        return None
    try:
        own_id = int(getattr(own_sender, "id", 0) or 0)
        chat_id = int(getattr(message, "chat_id", 0) or 0)
        source_id = int(getattr(command, "id", 0) or 0)
    except (TypeError, ValueError):
        return None
    if own_id <= 0 or chat_id == 0 or source_id <= 0:
        return None
    return f"{site.site_name}:{own_id}:{chat_id}:{source_id}"


def _ssd_amount(value) -> str | None:
    try:
        amount = Decimal(str(value).replace(",", ""))
        if amount.is_finite() and amount > 0:
            text = format(amount, "f")
            return text.rstrip("0").rstrip(".") if "." in text else text
    except (InvalidOperation, ValueError, TypeError):
        pass
    return None


def _ssd_request_spec(text) -> dict | None:
    """SSD 支持固定额与 +下界-上界，其他站点仍沿用原单值解析。"""
    if not isinstance(text, str):
        return None
    fixed = _ssd_amount(extract_plus_amount(text))
    if fixed is not None:
        return {"amount": fixed, "amount_min": fixed, "amount_max": fixed}
    match = re.fullmatch(r"\+\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)", text.strip())
    if match is None:
        return None
    lower, upper = (_ssd_amount(value) for value in match.groups())
    if lower is None or upper is None or Decimal(lower) > Decimal(upper):
        return None
    return {"amount": lower if lower == upper else None,
            "amount_min": lower, "amount_max": upper}


def _ssd_topic_id(message):
    """Telegram's forum root, not an arbitrary quoted message ID."""
    reply = getattr(message, "reply_to", None)
    if (getattr(reply, "forum_topic", None) is not True
            or getattr(reply, "reply_to_peer_id", None) is not None):
        return None
    topic = getattr(reply, "reply_to_top_id", None)
    if topic is None:
        topic = getattr(reply, "reply_to_msg_id", None)
    message_id = getattr(message, "id", None)
    return (topic if type(topic) is int and type(message_id) is int
            and 0 < topic < message_id else None)


def _ssd_is_topic_root_reply(message):
    topic = _ssd_topic_id(message)
    return topic is not None and topic == getattr(message, "reply_to_msg_id", None)


def _ssd_request_snapshot(command, chat_id, confirmation_id=None, actual_amount=None) -> dict | None:
    """只缓存可核实的本人转账请求，不保存 Telegram 会话或凭据。"""
    request = _ssd_request_spec(_transfer_text(command))
    original = getattr(command, "_v2_reply", None)
    sender = getattr(command, "_v2_sender", None)
    recipient = getattr(original, "_v2_sender", None)
    if request is None or sender is None or recipient is None:
        return None
    if actual_amount is not None:
        actual = _ssd_amount(actual_amount)
        if (actual is None or not Decimal(request["amount_min"]) <= Decimal(actual)
                <= Decimal(request["amount_max"])):
            return None
        request["amount"] = actual
    sender_self = bool(getattr(sender, "is_self", False))
    recipient_self = bool(getattr(recipient, "is_self", False))
    if sender_self == recipient_self:
        return None
    sender_id = _safe_int(getattr(sender, "id", None), 0)
    recipient_id = _safe_int(getattr(recipient, "id", None), 0)
    command_id = _safe_int(getattr(command, "id", None), 0)
    chat_id = _safe_int(chat_id, 0)
    if min(sender_id, recipient_id, command_id) <= 0 or not chat_id:
        return None
    if getattr(getattr(command, "reply_to", None), "reply_to_peer_id", None) is not None:
        return None
    for source in (command, original):
        source_chat = getattr(source, "chat_id", None)
        if source_chat is not None and _safe_int(source_chat, 0) != chat_id:
            return None
    direction = "out" if sender_self else "in"
    counterparty = original if sender_self else command
    user_id, user_name = user_identity(counterparty)
    created_at = time.time()
    date = getattr(command, "date", None)
    if date is not None:
        try:
            created_at = date.timestamp()
        except (AttributeError, ValueError, OverflowError, OSError):
            return None
    return {
        "chat_id": chat_id, "command_id": command_id,
        "topic_id": _ssd_topic_id(command),
        "own_id": sender_id if sender_self else recipient_id,
        "sender_id": sender_id, "recipient_id": recipient_id,
        **request, "direction": direction,
        "user_id": user_id, "user_name": user_name,
        "target_id": _safe_int(getattr(counterparty, "id", None), 0),
        "confirmation_ids": [confirmation_id] if confirmation_id else [],
        "created_at": created_at,
    }


async def _ssd_party_id(client, party) -> int | None:
    if party.get("id"):
        return _safe_int(party["id"], 0) or None
    username = party.get("username")
    if not username:
        return None
    try:
        entity = await asyncio.wait_for(client.get_entity("@" + username), timeout=10)
    except Exception:
        return None
    # 公开用户链接须向 Telegram 核实为用户，不以显示昵称或频道 ID 推断身份。
    if (not hasattr(entity, "first_name") or getattr(entity, "broadcast", False)
            or getattr(entity, "megagroup", False)):
        return None
    return _safe_int(getattr(entity, "id", None), 0) or None


async def _handle_ssd_detached(ctx, store, requests, client, message, site, rank_size_fn):
    """恢复删确认后另发的成功回执；必须精确关联原请求才允许入账。"""
    if _ssd_confirmation_pending(message):
        return
    if getattr(getattr(message, "reply_to", None), "reply_to_peer_id", None) is not None:
        return
    reply_id = getattr(message, "reply_to_msg_id", None)
    receipt = parse_ssd_receipt(message)
    actual_amount = parse_ssd_success_amount(message)
    if receipt is None and not reply_id:
        # 群内广播不一定与本人有关，缺少身份和回复关联时静默忽略。
        return
    me = getattr(client, "me", None)
    if me is None:
        try:
            me = await client.get_me()
        except Exception:
            me = None
    own_id = _safe_int(getattr(me, "id", None), 0)
    if own_id <= 0:
        ctx.log.warning("SSD 无法核实当前账号，未恢复独立回执（消息 %s）", message.id)
        return
    identity = {"amount": actual_amount} if actual_amount is not None else {}
    if receipt is not None:
        sender_id, recipient_id = await asyncio.gather(
            _ssd_party_id(client, receipt["sender"]),
            _ssd_party_id(client, receipt["recipient"]),
        )
        if not sender_id or not recipient_id or own_id not in (sender_id, recipient_id):
            return
        identity = {"sender_id": sender_id, "recipient_id": recipient_id,
                    "amount": receipt["amount"]}
    snapshot, reason, candidates = requests.resolve_details(
        message.chat_id, own_id, message.id, reply_id=reply_id, **identity,
    )
    if (snapshot is None and reason == "reply_missing" and receipt is not None
            and _ssd_is_topic_root_reply(message)):
        # Forum-root references route a message to its topic, not to a transfer.
        # Require full verified identities, actual amount and the same known
        # topic; legacy snapshots without topic evidence cannot establish this.
        snapshot, reason, candidates = requests.resolve_details(
            message.chat_id, own_id, message.id, topic_id=_ssd_topic_id(message), **identity,
        )
    if snapshot is None:
        # 仅对已核实涉及本人、或确实引用本人缓存请求的回执告警。
        # 此查询忽略金额，仅用于识别本人关联异常；绝不作为入账依据。
        own_request = requests.resolve(
            message.chat_id, own_id, message.id, reply_id=reply_id,
        ) if receipt is None else None
        if receipt is not None or (own_request is not None and (
                actual_amount is not None or _plus_transfer_succeeded(
                    message, site, request_amount=own_request["amount"]))):
            detail = {
                "reply_missing": "回执引用的原请求或确认消息未缓存",
                "request_missing": "未找到同双方同金额的有效原请求缓存",
                "ambiguous": "存在多笔候选请求，不能仅凭同额或先后顺序判断",
                "conflict": "回执身份或金额与已关联原请求冲突",
                "identity_required": "缺少可核实的双方身份或实际金额",
                "invalid": "关联标识或金额无效",
                "topic_unknown": "原请求缓存缺少可核实的话题信息",
            }.get(reason, "缺少唯一关联依据")
            ctx.log.warning(
                "SSD 独立成功回执无法唯一关联原转账，未记账（消息 %s，回复 %s，候选 %s）：%s",
                message.id, reply_id or "无", candidates, detail,
            )
        return
    actual_amount = actual_amount or snapshot["amount"]
    if actual_amount is None:
        ctx.log.warning("SSD 随机转账回执未提供实际金额，未记账（消息 %s）", message.id)
        return
    if receipt is not None:
        # 结构化回执已经精确验证成功状态；不要把双方昵称里的“失败”等词误当状态。
        keyboard = _inline_keyboard(message)
        if (_ssd_button_position(keyboard, "once") is not None
                or _ssd_button_position(keyboard, "5min") is not None):
            return
    elif not (parse_ssd_success_amount(message) is not None
              or _plus_transfer_succeeded(message, site, request_amount=actual_amount)):
        return
    if await requests.bind(snapshot, message.id, amount=actual_amount) is None:
        ctx.log.warning("SSD 独立回执关联未保存，未记账（消息 %s）", message.id)
        return
    source_key = f"{site.site_name}:{own_id}:{message.chat_id}:{snapshot['command_id']}"
    if store.is_source_duplicate(site.site_name, source_key):
        return
    target = None
    if snapshot.get("target_id"):
        try:
            target = await asyncio.wait_for(
                client.get_messages(message.chat_id, snapshot["target_id"]), timeout=10,
            )
        except Exception:
            pass
    ctx.log.info("SSD 已关联独立成功回执 %s → 原转账 %s", message.id, snapshot["command_id"])
    await _record_and_notify(
        ctx, store, client, message, target or message, site, snapshot["direction"],
        snapshot["user_id"], snapshot["user_name"], float(actual_amount),
        rank_size_fn, source_key=source_key,
    )


def _ssd_button_position(keyboard, mode: str) -> tuple[int, int] | None:
    """Detect a known pending button; this plugin never clicks any of them."""
    if mode not in ("once", "5min"):
        return None
    for row_index, row in enumerate(keyboard or ()):
        for col_index, button in enumerate(row or ()):
            kind = getattr(button, "type", None)
            if kind is not None:
                if type(kind).__name__ != "InlineButtonTypeCallback":
                    continue
                data = getattr(kind, "data", None)
            else:
                data = getattr(button, "data", None) or getattr(button, "callback_data", None)
            label = "".join(char for char in str(getattr(button, "text", "") or "")
                            if not char.isspace() and unicodedata.category(char) != "Cf").lower()
            if (not isinstance(data, bytes) or not 1 <= len(data) <= 64
                    or getattr(button, "url", None) or getattr(kind, "url", None)
                    or any(marker in label for marker in (
                        "取消", "返回", "拒绝", "不确认", "不确定", "暂不", "放弃", "cancel",
                        "notconfirm", "donotconfirm", "don'tconfirm", "don’tconfirm",
                    ))):
                continue
            five = any(marker in label for marker in ("5分钟", "五分钟", "5min"))
            confirm = any(marker in label for marker in ("确认", "确定", "confirm"))
            bare = re.sub(r"^[\W_]+|[\W_]+$", "", label)
            once_label = re.sub(r"[()（）]", "", bare)
            once = once_label in ("确认", "确定", "确认转账", "确定转账", "确认once",
                                  "确定once", "confirmonce", "confirmtransferonce") or any(
                marker in label for marker in ("仅此", "本次", "一次", "单次")
            )
            if confirm and ((mode == "5min" and five) or (mode == "once" and once and not five)):
                return row_index, col_index
    return None


# ZmPT 群启用了消息发送间隔；沿用旧版的固定等待，避免致谢/榜单过早发送失败。
_SITE_SEND_DELAY = {
    "zm": 11,
}

# ─── 通用站点处理（reply / plus）──────────────────────────────────────────────
async def _handle_generic(ctx, store, client, message, site, rank_size_fn):
    direction = detect_direction(message)
    if direction is None:
        return

    # 金额提取（严格对齐原项目：reply 站只从 bot 文本取，plus 站只从「+金额」取）
    bot_text = _transfer_text(message)
    # 失败/确认提示 → 不是成功转账，跳过
    if any(k in bot_text for k in _TRANSFER_SKIP_KEYWORDS):
        return
    source_key = None
    if site.parser == "plus":
        if not _plus_transfer_succeeded(message, site):
            return
        source_key = _plus_transfer_source_key(message, site, direction)
        if source_key is None:
            ctx.log.debug("[%s] 成功回执缺少可核实的原始转账请求，未记账", site.site_name)
            return
        # springsunday/mock：金额取回复链里的「+金额」消息
        plus_msg = plus_amount_message(message, direction)
        amount_str = extract_plus_amount(_transfer_text(plus_msg))
    else:  # reply：audiences/hddolby/azusa/zm，金额取自 bot 文本，不回退「+金额」
        amount_str = extract_amount_from_text(bot_text, site.amount_re)
    if amount_str is None:
        return
    try:
        amount = float(amount_str.replace(",", ""))
    except ValueError:
        return
    if amount <= 0:
        return

    cp_msg = counterparty_message(message, direction)
    user_id, user_name = user_identity(cp_msg)
    # 回复目标 = 对手方消息（原项目 transform_message）；拿不到则回复 bot 确认消息
    target = cp_msg or message

    await _record_and_notify(ctx, store, client, message, target, site, direction,
                             user_id, user_name, amount, rank_size_fn, source_key=source_key)


# ─── hdsky 专用处理（广播式转账，严格对齐原项目 self_received/self_mentioned）──
# HDSky 转账 bot 会「广播」群里的每一笔转账，是独立消息（不在回复链上，且常无 text_mention 实体）：
#   第1行：{转出方昵称} · 🥇 · 🥈 · 🥉        （昵称常是数学粗体等花体 unicode）
#   第2行：已向 {收款方} 转赠 {金额} 银元，...
# 方向判定复刻原项目：self_received（含「已向 {我} 转赠」）=转入；self_mentioned（实体指向我，
#   或粗体还原后文本以我名字开头）=转出；都不满足 = 别人转别人，忽略。
# 对手方真实 uid 广播里没有，改从「+金额」回复链取（对齐用户反馈）：
#   转出：我的「+金额」回复的那条消息 = 收款人（pay_cache→get_messages→from_user）；
#   转入：别人回复我的「+金额」发送者 = 转出方（hdsky_get_senders 按金额缓存）。
async def _handle_hdsky(ctx, store, client, message, site, pay_cache, get_senders, rank_size_fn):
    text = message.text or ""
    # 失败/确认提示（限额、余额不足、请输入正确数量等）→ 不是成功转账，跳过
    if any(k in text for k in _TRANSFER_SKIP_KEYWORDS):
        return
    amount_str = extract_amount_from_text(text, site.amount_re)
    if amount_str is None:
        return
    try:
        amount = float(amount_str)
    except ValueError:
        return
    if amount <= 0:
        return

    me = getattr(client, "me", None)
    if me is None:
        try:
            me = await client.get_me()
        except Exception:
            me = None
    full_name = ""
    if me:
        full_name = " ".join(filter(None, [getattr(me, "first_name", None),
                                           getattr(me, "last_name", None)]))
    entities = getattr(message, "entities", None) or []
    entity_self = any(getattr(e, "user", None) and getattr(e.user, "is_self", False)
                      for e in entities)
    other_entity = next((e for e in entities
                         if getattr(e, "user", None) and not getattr(e.user, "is_self", False)),
                        None)

    self_received = bool(full_name and f"已向 {full_name} 转赠" in text)
    self_mentioned = entity_self or bool(
        full_name and _strip_math_bold(text).startswith(full_name))

    if self_received:
        direction = "in"
        # 对手方 = 转出方：① 广播里的非我实体；② 别人回复我「+金额」的发送者（真实 uid）；
        #                  ③ 兜底取首行名字（uid=0）
        # 仅在无实体、需兜底时才 pop，避免采用实体时误消费「回复我+金额」缓存条目
        if other_entity:
            user_id, user_name = user_identity_from_user(other_entity.user)
        else:
            popped = _pop_get_sender(get_senders, amount)
            if popped:
                user_id, user_name = popped
            else:
                name = text.split("\n")[0].strip() or "未知用户"
                user_id, user_name = 0, name[:48]
        # 回复目标：bot 消息若在回复链上 → 回复源消息，否则回复 bot 广播消息本身
        target = getattr(message, "_v2_reply", None) or message
    elif self_mentioned:
        direction = "out"
        # 回复目标 = 我发起转账时「+金额」回复的那条（收款人）消息（缓存 id → 拉取）
        target = None
        cached = pay_cache.pop(message.chat_id, 0)
        if cached:
            try:
                target = await client.get_messages(message.chat_id, cached)
            except Exception:
                target = None
        # 对手方 = 收款方：① 回复目标消息的 from_user（真实 uid）；② 广播非我实体；
        #                  ③ 兜底「已向 X 转赠」里的 X（uid=0）
        cp_fu = getattr(target, "_v2_sender", None) if target else None
        if cp_fu and not getattr(cp_fu, "is_self", False):
            user_id, user_name = user_identity_from_user(cp_fu)
        elif other_entity:
            user_id, user_name = user_identity_from_user(other_entity.user)
        else:
            m = re.search(r"已向\s+(.+?)\s+转赠", text)
            name = (m.group(1) if m else "未知用户").strip()
            user_id, user_name = 0, name[:48]
    else:
        # 这笔转账与我无关（别人转给别人），忽略，不记账、不触发排行榜
        return

    await _record_and_notify(ctx, store, client, message, target, site, direction,
                             user_id, user_name, amount, rank_size_fn)


def _pop_get_sender(get_senders, amount):
    """从「别人回复我 +金额」缓存里，按金额取最近一条发送者 (uid, name)；无则 None。"""
    amt = round(float(amount), 4)
    now = time.monotonic()
    for i in range(len(get_senders) - 1, -1, -1):
        a, uid, name, ts = get_senders[i]
        if a == amt and now - ts <= 120:
            get_senders.pop(i)
            return uid, name
    return None


def _strip_math_bold(text: str) -> str:
    """将 Unicode 数学粗体字母(U+1D400–U+1D433)还原为普通 ASCII（复刻原项目）。"""
    out = []
    for c in text:
        cp = ord(c)
        if 0x1D400 <= cp <= 0x1D419:
            out.append(chr(cp - 0x1D400 + 0x41))   # 粗体 A-Z → A-Z
        elif 0x1D41A <= cp <= 0x1D433:
            out.append(chr(cp - 0x1D41A + 0x61))   # 粗体 a-z → a-z
        else:
            out.append(c)
    return "".join(out)


def user_identity_from_user(fu) -> tuple[int, str]:
    """从 pyrogram User 对象解析 (user_id, name)。"""
    uid = getattr(fu, "id", 0) or 0
    parts = []
    if getattr(fu, "first_name", None):
        parts.append(fu.first_name)
    if getattr(fu, "last_name", None):
        parts.append(fu.last_name)
    name = " ".join(parts).strip()
    if not name:
        uname = getattr(fu, "username", None)
        name = f"@{uname}" if uname else f"用户{uid}"
    return uid, name[:48]


# ─── 记录 + 通知 ───────────────────────────────────────────────────────────────
# 对齐原项目 core/services/transfer_service.py::_send_combined_notification：
#   - 记录 → 组合致谢；致谢/榜单回复「对手方消息」（target），而非 bot 确认消息。
#   - 图片模式：致谢正文 + <i>附注</i> 作为图片 caption；发图失败回退精修版文字榜。
#   - 文字模式/无图能力：致谢正文 + <blockquote>精修版文字榜</blockquote>。
async def _record_and_notify(ctx, store, client, message, target, site, direction,
                             user_id, user_name, amount, rank_size_fn, *, source_key=None):
    if source_key and store.is_source_duplicate(site.site_name, source_key):
        return
    # 去重（防 bot 消息 + 编辑双触发）
    if store.is_duplicate(site.site_name, direction, message.chat_id, message.id, amount):
        return

    stat = store.record(site.site_name, direction, user_id, user_name, amount,
                        source_key=source_key)
    if stat is None:
        return
    display_name = lb._short_name(user_name)
    ctx.log.info("[%s] 记录转账 dir=%s user=%s amount=%s", site.site_name,
                 direction, display_name, amount)

    # 推送给平台主人（可选）
    if ctx.config.get("owner_notify", False):
        word = "收到" if direction == "in" else "发出"
        try:
            await ctx.notify(
                {
                    "站点": site.site_name, "方向": word, "用户": display_name,
                    "本次金额": f"{amount} {site.bonus_name}",
                    "累计": f"{stat['count']} 次 / {stat['total']} {site.bonus_name}",
                },
                level="info", category="转账", account=client,
            )
        except Exception as e:
            ctx.log.debug("ctx.notify 失败: %s", e)

    # 群内致谢与排行榜是两个独立开关：任意一个开启都应进入发送流程。
    notif_on = bool(site.notification)
    if direction == "in":
        lb_on = bool(site.leaderboard)
    else:
        lb_on = bool(site.payleaderboard)
    if not notif_on and not lb_on:
        return

    # 延迟（对应原项目 wait_time）
    dmin = _safe_int(ctx.config.get("notify_delay_min", 0), 0)
    dmax = _safe_int(ctx.config.get("notify_delay_max", 0), 0)
    if dmax > 0 and dmax >= dmin:
        await asyncio.sleep(random.uniform(dmin, dmax))

    forced_delay = _SITE_SEND_DELAY.get(site.site_name, 0)
    if forced_delay > 0:
        ctx.log.debug("[%s] 按站点规则延后 %s 秒发送致谢/榜单", site.site_name, forced_delay)
        await asyncio.sleep(forced_delay)

    text = ""
    if notif_on:
        text = lb.render_user_summary(stat, site.bonus_name, direction,
                                      user_name, amount, user_id)

    entries = []
    if lb_on:
        entries = store.leaderboard(site.site_name, direction, rank_size_fn())
    # 只开排行榜但当前没有榜单数据时，不发送空消息。
    if not text and not entries:
        return

    me = getattr(client, "me", None)
    if me is None:
        try:
            me = await client.get_me()
        except Exception:
            me = None
    owner_name = getattr(me, "first_name", "") if me else ""
    chat_id = message.chat_id
    sent = None
    output_mode = str(ctx.config.get("rank_output", "text") or "text").strip().lower()
    want_image = output_mode == "image"
    want_rich_table = output_mode == "rich_table"
    try:
        if entries and want_image:
            img = lb.render_image(entries, site.site_name, site.bonus_name,
                                  direction, owner_name, ctx.data_dir)
            if img:
                caption_parts = []
                if text:
                    caption_parts.append(text)
                caption_parts.append(lb.render_extra(owner_name, direction, len(entries)).strip())
                try:
                    sent = await _send_reply(client, chat_id, target, photo=img,
                                             caption="\n".join(caption_parts))
                except Exception as photo_err:  # noqa: BLE001 - 发图失败回退文本
                    ctx.log.warning("[排行榜] 发图失败，回退文本: %r", photo_err)
                finally:
                    try:
                        import os
                        if os.path.exists(img):
                            os.unlink(img)
                    except Exception:
                        pass
            else:
                ctx.log.warning("[排行榜] 出图未生成（imgkit=%s pil=%s），回退文本",
                                lb._imgkit_available(), lb._pil_available())
        if sent is None and want_rich_table and entries:
            rich_parts = []
            if text:
                rich_parts.append(text)
            rich_parts.append(lb.render_rich_table(
                entries, site.site_name, site.bonus_name, direction, owner_name
            ))
            try:
                sent = await _send_rich_reply(ctx, chat_id, target, "\n".join(rich_parts))
            except Exception as rich_err:  # noqa: BLE001 - Premium 能力不可用时回退
                ctx.log.warning("[排行榜] Premium 富文本表格发送失败，回退文本: %r", rich_err)
        if sent is None:
            parts = []
            if text:
                parts.append(text)
            if entries:
                table = lb.render_text_fallback(entries, owner_name, direction,
                                                site.bonus_name)
                parts.append(f"<blockquote>{table}</blockquote>")
            if not parts:
                return
            sent = await _send_reply(client, chat_id, target, text="\n".join(parts))
    except Exception as e:
        ctx.log.warning("发送致谢/排行榜消息失败: %r", e)
        return

    # 15 秒后自删。不要依赖不同发送接口返回对象上的 delete() 实现；统一使用
    # 当前用户客户端按 chat_id/message_id 删除，兼容文本、图片与富文本返回值。
    if sent is not None:
        sent_id = _sent_message_id(sent)
        if sent_id:
            ctx.create_task(
                _auto_delete(ctx, client, message.chat_id, sent_id, 15),
                name=f"transfer-auto-delete:{message.chat_id}:{sent_id}",
            )
        else:
            ctx.log.warning("排行榜消息已发送，但返回值缺少消息 ID，无法自动删除")


def _sent_message_id(value) -> int:
    """Extract a Telegram message id from Telethon, Bot API, or platform wrappers.

    Telethon Rich Message requests return an ``Updates`` container instead of a
    Message, while Bot API responses use ``result.message_id``.  Normalizing
    these shapes keeps the auto-delete path working for rich-table output.
    """
    pending = [value]
    seen = set()
    while pending:
        item = pending.pop()
        if item is None or id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, dict):
            for key in ("message_id", "id"):
                try:
                    candidate = int(item.get(key) or 0)
                except (TypeError, ValueError):
                    candidate = 0
                if candidate:
                    return candidate
            pending.extend(item.get(key) for key in ("result", "message", "updates") if key in item)
            continue
        try:
            candidate = int(getattr(item, "id", 0) or 0)
        except (TypeError, ValueError):
            candidate = 0
        if candidate:
            return candidate
        nested = getattr(item, "message", None)
        if nested is not None:
            pending.append(nested)
        updates = getattr(item, "updates", None)
        if updates:
            pending.extend(updates)
    return 0


async def _send_reply(client, chat_id, target, text=None, photo=None, caption=None):
    """以 Telegram HTML 回复对手方；target 为空则直接发到群。"""
    if photo is not None:
        return await client.send_file(
            chat_id, photo, caption=caption,
            reply_to=(getattr(target, "id", None) if target is not None else None),
            parse_mode="html",
        )
    if target is not None:
        return await target.reply(text, parse_mode="html")
    return await client.send_message(chat_id, text, parse_mode="html")


async def _send_rich_reply(ctx, chat_id, target, html_text):
    """Use the platform Rich Message proxy; ordinary HTML cannot render tables."""
    user_proxy = getattr(ctx, "user", None)
    if user_proxy is None or not await user_proxy.supports_native_rich():
        raise RuntimeError("当前用户账号不支持原生 Rich Message")
    # Kurigram 2.2.24 Rich Message replies require a ReplyParameters object.
    # The plugin contract forbids importing Pyrogram types directly and the
    # platform proxy intentionally accepts no numeric reply shortcut yet, so
    # send the native table as a standalone message instead of passing the
    # unsupported reply_to_message_id keyword.
    return await user_proxy.send_rich(chat_id, html_text, format="html")


# ─── 排行榜命令 ──────────────────────────────────────────────────────────────
async def _do_rank_command(ctx, store, message, args, rank_size_fn):
    """.<命令词> [站点名] [in/out]"""
    site_filter = None
    direction = None
    for a in args:
        al = a.lower()
        if al in ("in", "转入", "打赏"):
            direction = "in"
        elif al in ("out", "转出", "赏赐"):
            direction = "out"
        else:
            site_filter = a

    sites = store.sites_with_data()
    if site_filter:
        # 大小写不敏感匹配
        sites = [s for s in sites if s.lower() == site_filter.lower()]
        if not sites:
            await message.edit(f"没有站点「{site_filter}」的转账数据。")
            return
    if not sites:
        await message.edit("暂无任何转账数据。")
        return

    directions = [direction] if direction else ["in", "out"]
    size = rank_size_fn()
    # 站点的奖励名：从当前启用站点里找；找不到用空
    site_cfgs = build_active_sites(ctx.config)
    bonus_by_site = {}
    for lst in site_cfgs.values():
        for s in lst:
            bonus_by_site.setdefault(s.site_name, s.bonus_name)

    blocks = []
    rich_blocks = []
    for site_name in sites:
        bonus = bonus_by_site.get(site_name, "")
        for d in directions:
            entries = store.leaderboard(site_name, d, size)
            if not entries:
                continue
            blocks.append(lb.render_text(entries, site_name, bonus, d))
            rich_blocks.append(lb.render_rich_table(entries, site_name, bonus, d))
    if not blocks:
        await message.edit("暂无符合条件的排行榜数据。")
        return

    out = "\n\n".join(blocks)
    output_mode = str(ctx.config.get("rank_output", "text") or "text").strip().lower()
    rich_out = "\n\n".join(rich_blocks) if output_mode == "rich_table" else ""
    if rich_out:
        try:
            await _send_rich_reply(ctx, message.chat_id, None, rich_out)
            try:
                await message.delete()
            except Exception:
                pass
            return
        except Exception as rich_err:  # noqa: BLE001 - Premium 能力不可用时回退
            ctx.log.warning("[排行榜命令] Premium 富文本表格发送失败，回退文本: %r", rich_err)
    try:
        await message.edit(out)
    except Exception:
        await message.reply(out)


def _safe_int(v, default):
    try:
        return int(v)
    except (ValueError, TypeError):
        return default


async def _auto_delete(ctx, client, chat_id: int, message_id: int, delay: int):
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id, [message_id])
        ctx.log.debug("排行榜消息已自动删除 chat_id=%s message_id=%s", chat_id, message_id)
    except Exception as error:
        ctx.log.warning("排行榜消息自动删除失败 chat_id=%s message_id=%s: %r",
                        chat_id, message_id, error)

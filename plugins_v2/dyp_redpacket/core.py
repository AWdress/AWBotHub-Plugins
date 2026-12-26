# =============================================================================
# AWBotHub 插件：癫影积分红包（dyp_redpacket）
#
# 监控「癫影小助手」在癫影积分红包固定群发的积分红包，逐个点击未抢的数字按钮，
# 落地一格即停（/已抢的、含中文的管理员按钮自动跳过）。
#
# 癫影已改为「混合红包」：一条消息 M 格、暗含 N 个雷包、其余给分（如
# 「分值: 50 · 份数: 9 · 暗含 1 个雷包 · 余位: 9/9」）。不再有整包都是陷阱的
# 纯雷包消息，故不再按文案「见雷包就整包跳过」——那样会漏掉所有红包。策略改为
# 照抢、赌不中雷：点到一格落地（抢到分 or 踩雷）就算用掉唯一机会、停手；只有
# 「手慢了/已被抢」才继续点下一格。
#
# 从原「抢红包(red_packet)」插件拆出独立维护。拼手气红包见 hdsky_redpacket，
# 口令红包见 yingchao_redpacket，三者互不影响。
#
# 注意：本插件用「用户账号」监听并点击红包（scope=user）。发包 bot 与群组按原项目写死。
# =============================================================================
from __future__ import annotations

import asyncio
import html
import random
import time as _time

from ._records import Records, to_float
from ._snatch import (
    extract_text,
    find_numbered_buttons,
    is_snatch_success,
    is_thunder_hit,
    parse_packet_meta,
    parse_registration_challenge,
    registration_target_matches,
)

__plugin__ = {
    'min_platform_version': '2.0.5.3',

    "name": "癫影积分红包",
    "id": "dyp_redpacket",
    "version": '2.1.0',
    "author": "AWdress",
    "scope": "user",
    "default_enabled": False,
    "description": "监控癫影小助手发的混合积分红包并逐格抢取；支持点名本账号的限时算式报名验证。发包bot/群组内置写死。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/dyp_redpacket.jpg",
    "changelog": (
        'v2.1.0 适配业务操作统计\n'
        '- 按实际业务提交结果上报，空检查、已完成和去重不计数，附带状态通知不重复计数。\n'
        '- 需要 AWBotHub 2.0.5.3 或更新版本。\n'
        '\n'
        'v2.0.9 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.0.6 修复红包按钮状态竞态\n'
        '- 处理红包消息被他人抢走或机器人编辑后产生的 DataInvalidError\n'
        '- 自动刷新按钮状态并继续尝试剩余格子，避免无意义的异常告警\n'
        '\n'
        'v2.0.5 补全验证日志与红包链接\n'
        '- 报名验证全部处理分支输出可见日志\n'
        '- 红包原消息链接放在富文本表格外，方便手机点击\n'
        '\n'
        'v2.0.8 减少无关命令前置查询\n'
        '- 先用原红包文案、目标配置与已知发送者筛选无关消息\n'
        '- 保留候选红包的身份核验、报名验证、去重与防洪流程\n'
        '\n'
        'v1.2.2 优化配置界面布局\n'
        '- 开关字段统一置顶，采用推荐的栅格布局\n'
        '- 参数字段添加 order 排序，提升扫描性\n'
        '- 符合 AWBotHub 插件开发规范\n'
        'v1.2.1 更新插件 Logo\n'
        '- 使用癫影专属图片作为插件卡片与市场图标'
    ),
    "config_schema": {
        "dyp_enabled": {
            "type": "boolean", "default": False, "label": "启用癫影积分红包",
            "cols": 3, "order": 1, "section": "功能开关",
            "help": "混合红包含雷包，自动领取可能踩雷。",
        },
        "notify_owner": {
            "type": "boolean", "default": True, "label": "抢到/踩雷时通知我",
            "cols": 3, "order": 2, "section": "功能开关",
        },
        "dyp_delay": {
            "type": "slider", "default": 0, "label": "点击延迟-最小(秒)",
            "min": 0, "max": 60, "step": 1, "order": 10, "section": "延迟参数",
            "show_if": {"dyp_enabled": True},
        },
        "dyp_delay_max": {
            "type": "slider", "default": 0, "label": "点击延迟-最大(秒)",
            "min": 0, "max": 60, "step": 1, "order": 11, "section": "延迟参数",
            "show_if": {"dyp_enabled": True},
            "help": "大于最小时随机等待；否则使用最小值。",
        },
    },
}


# 按钮点击去重（进程内，TTL 清理）：key = "acct:chat:msg" → 时间戳
_clicked: dict[str, float] = {}
_answered_verifications: dict[str, float] = {}
_CLICKED_TTL = 3600

# 发包机器人 / 癫影群（原项目写死，非可配）
_DYP_BOT_ID = 8704462066        # 癫影小助手（积分红包）
_DYP_GROUP_ID = -1003907877852  # 癫影积分红包固定群


def _prune_clicked() -> None:
    now = _time.time()
    for k in [k for k, ts in _clicked.items() if now - ts > _CLICKED_TTL]:
        _clicked.pop(k, None)
    for k in [k for k, ts in _answered_verifications.items() if now - ts > _CLICKED_TTL]:
        _answered_verifications.pop(k, None)


def _click_once(client, message) -> bool:
    """点击去重：返回 True 表示首次（可点击），False 表示已点过。"""
    me = getattr(client, "me", None)
    acct_id = me.id if me else id(client)
    key = f"{acct_id}:{message.chat_id}:{message.id}"
    _prune_clicked()
    if key in _clicked:
        return False
    _clicked[key] = _time.time()
    return True


def _is_stale_callback_error(exc: BaseException) -> bool:
    """判断按钮回调是否因消息状态变化而失效。

    癫影红包在有人抢走某一格后会立即编辑原消息。此时仍使用旧消息对象
    点击会触发 Telethon 的 ``DataInvalidError (Encrypted data invalid)``，
    这属于正常竞态，不应当按插件故障记录。
    """
    name = type(exc).__name__
    text = str(exc)
    return name in {"DataInvalidError", "MessageNotModifiedError"} or "Encrypted data invalid" in text


async def _refresh_message(client, chat_id, message_id, fallback):
    """尽量读取红包最新按钮状态；客户端不支持读取时返回原对象。"""
    getter = getattr(client, "get_messages", None)
    if not callable(getter):
        return fallback
    try:
        refreshed = await getter(chat_id, ids=message_id)
    except asyncio.CancelledError:
        raise
    except Exception:
        return fallback
    if isinstance(refreshed, (list, tuple)):
        refreshed = refreshed[0] if refreshed else None
    return refreshed or fallback


def _meta_brief(meta: dict) -> str:
    """把红包元信息压成一行便于日志/通知。"""
    parts = []
    if meta.get("value") is not None:
        parts.append(f"分值{meta['value']}")
    if meta.get("shares") is not None:
        parts.append(f"份数{meta['shares']}")
    if meta.get("mines") is not None:
        parts.append(f"雷{meta['mines']}")
    if meta.get("total") is not None:
        parts.append(f"余位{meta.get('left')}/{meta['total']}")
    return " · ".join(parts)


def _message_link(message, chat=None) -> str:
    """生成可在手机端直接打开的 Telegram 原消息链接。"""
    direct = str(getattr(message, "link", "") or "").strip()
    if direct.startswith(("https://", "http://")):
        return direct
    message_id = getattr(message, "id", None)
    if not message_id:
        return ""
    username = str(getattr(chat, "username", "") or "").strip().lstrip("@")
    if username:
        return f"https://t.me/{username}/{message_id}"
    chat_id = str(getattr(message, "chat_id", "") or "")
    if chat_id.startswith("-100") and chat_id[4:].isdigit():
        return f"https://t.me/c/{chat_id[4:]}/{message_id}"
    return ""


def _rich_notice(rows: list[dict[str, str]], message_link: str) -> str:
    """表格只放结果字段，原消息链接位于表格外便于手机点击。"""
    parts = [
        '<table bordered striped><caption>红包明细</caption>',
        '<tr><th align="left">项目</th><th align="left">内容</th></tr>',
    ]
    for row in rows:
        parts.append(
            '<tr><td align="left">'
            + html.escape(str(row["项目"]))
            + '</td><td align="left">'
            + html.escape(str(row["内容"]))
            + '</td></tr>'
        )
    parts.append("</table>")
    if message_link:
        parts.extend(["<br><br><b>查看红包</b><br>", html.escape(message_link)])
    return "".join(parts)


from ._activity_stats import operation as _activity_operation


async def setup(ctx):
    from ._dashboard import register_dashboard
    register_dashboard(ctx)
    records = Records(ctx.storage, ctx.log)

    # ───────── 报名验证 / 逐格点击 ─────────
    @ctx.on_message()
    async def on_dyp_packet(event):
        client, message = event.client, event.message
        cfg = ctx.config
        if not cfg.get("dyp_enabled", False):
            return
        caption = extract_text(message)
        challenge_candidate = "抽奖报名验证" in caption
        if not challenge_candidate and "红包" not in caption:
            return
        sender_id = getattr(event, "sender_id", None)
        if not sender_id:
            fu = await event.get_sender()
            sender_id = getattr(fu, "id", None)
        if sender_id != _DYP_BOT_ID:
            if challenge_candidate:
                ctx.log.warning(
                    "[癫影积分红包] 收到报名验证候选消息，但发送者不匹配：sender=%s，预期=%s，消息=%s",
                    sender_id, _DYP_BOT_ID, message.id,
                )
            return
        if event.chat_id != _DYP_GROUP_ID:
            if challenge_candidate:
                ctx.log.warning(
                    "[癫影积分红包] 收到报名验证候选消息，但群组不匹配：chat=%s，预期=%s，消息=%s",
                    event.chat_id, _DYP_GROUP_ID, message.id,
                )
            return

        challenge = parse_registration_challenge(caption)
        if challenge:
            target, answer = challenge
            ctx.log.info(
                "[癫影积分红包] 检测到报名验证：点名=%s，消息=%s",
                target, message.id,
            )
            me = getattr(client, "me", None)
            if me is None:
                try:
                    me = await client.get_me()
                except asyncio.CancelledError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    ctx.log.warning("[癫影积分红包] 读取当前账号失败，无法判断报名验证归属: %r", exc)
                    return
            if not registration_target_matches(target, me):
                ctx.log.info(
                    "[癫影积分红包] 报名验证点名他人，已忽略：点名=%s，当前账号=%s，消息=%s",
                    target,
                    getattr(me, "username", None) or getattr(me, "first_name", None) or getattr(me, "id", "未知"),
                    message.id,
                )
                return
            verify_key = f"{getattr(me, 'id', id(client))}:{event.chat_id}:{message.id}"
            _prune_clicked()
            if verify_key in _answered_verifications:
                ctx.log.info("[癫影积分红包] 本账号已回复过该报名验证，跳过重复消息=%s", message.id)
                return
            _answered_verifications[verify_key] = _time.time()
            try:
                ctx.log.info(
                    "[癫影积分红包] 报名验证已匹配本账号，正在回复：点名=%s，消息=%s",
                    target, message.id,
                )
                await message.reply(answer)
                ctx.log.info(
                    "[癫影积分红包] 已回复本账号报名验证：%s，消息=%s，答案=%s",
                    target, message.id, answer,
                )
            except asyncio.CancelledError:
                _answered_verifications.pop(verify_key, None)
                raise
            except Exception as exc:  # noqa: BLE001
                _answered_verifications.pop(verify_key, None)
                ctx.log.warning("[癫影积分红包] 回复报名验证失败 msg=%s: %r", message.id, exc)
            return
        if challenge_candidate:
            ctx.log.warning(
                "[癫影积分红包] 已收到报名验证消息，但文案或算式格式未识别，消息=%s",
                message.id,
            )
            return

        chat = await event.get_chat()
        # 该 bot 在该群只发红包，匹配「红包」即可。混合红包文案含「红包」（也含「雷包」，
        # 但已不再据此整包跳过）。
        if "红包" not in caption:
            return
        if not _click_once(client, message):
            return

        meta = parse_packet_meta(caption)
        brief = _meta_brief(meta)

        delay = to_float(cfg.get("dyp_delay", 0))
        delay_max = to_float(cfg.get("dyp_delay_max", 0))
        if delay_max > delay:
            delay = random.uniform(delay, delay_max)
        if delay > 0:
            ctx.log.info("[癫影积分红包] 点击前随机延迟 %.2f 秒", delay)
            await asyncio.sleep(delay)

        positions = find_numbered_buttons(message)
        if not positions:
            ctx.log.debug("[癫影积分红包] 无可点按钮 msg=%s", message.id)
            return
        ctx.log.info("[癫影积分红包] %s，找到 %d 个未抢按钮，逐格尝试（落地即停）",
                     brief or "红包", len(positions))

        current_message = message
        attempted: set[tuple[int, int]] = set()
        stale_retries: dict[tuple[int, int], int] = {}
        pending = list(positions)
        idx = 0
        while pending:
            row, col = pending.pop(0)
            if (row, col) in attempted:
                continue
            attempted.add((row, col))
            idx += 1
            try:
                # Telethon 使用 i/j，而非 Pyrogram 的 x/y；Message.click 本身
                # 没有 timeout 参数，超时由 asyncio 托管。
                result = await _activity_operation(ctx, lambda: asyncio.wait_for(current_message.click(i=row, j=col), timeout=10), success=lambda result: is_snatch_success(getattr(result, "text", None) or getattr(result, "message", None) or str(result)))
                rtext = getattr(result, "text", None) or getattr(result, "message", None) or ""
                rstr = rtext or str(result)
                ctx.log.info("[癫影积分红包] 第%d格(行%d列%d) 结果=%r", idx, row, col, rstr)

                if is_snatch_success(rstr):
                    await records.add_history({"type": "癫影积分红包", "group_id": event.chat_id,
                                         "meta": brief, "result": rstr, "ok": True})
                    if cfg.get("notify_owner", True):
                        await _notify(ctx, client,
                            f"癫影积分红包-已抢\n\n{getattr(chat,'title','')} ({event.chat_id})\n\n{brief}\n\n{rstr}",
                            level="success", message=message, chat=chat)
                    return

                if is_thunder_hit(rstr):
                    # 踩雷 = 用掉唯一一次机会，停手，别再点（赌输了）。
                    ctx.log.info("[癫影积分红包] 踩雷，停手 msg=%s 结果=%r", message.id, rstr)
                    await records.add_history({"type": "癫影积分红包", "group_id": event.chat_id,
                                         "meta": brief, "result": rstr, "ok": False, "mine": True})
                    if cfg.get("notify_owner", True):
                        await _notify(ctx, client,
                            f"癫影积分红包-踩雷\n\n{getattr(chat,'title','')} ({event.chat_id})\n\n{brief}\n\n{rstr}",
                            level="warning", message=message, chat=chat)
                    return

                # 其余（手慢了/已被抢/无内容）→ 该格已被他人抢走，试下一格。
                refreshed = await _refresh_message(client, event.chat_id, message.id, current_message)
                if refreshed is not current_message:
                    current_message = refreshed
                    fresh_positions = find_numbered_buttons(current_message)
                    pending.extend(
                        p for p in fresh_positions
                        if p not in attempted and p not in pending
                    )
                await asyncio.sleep(0.3)
            except Exception as e:  # noqa: BLE001
                if _is_stale_callback_error(e):
                    # 其他人刚抢走/机器人刚编辑了该格，刷新后继续抢剩余格子。
                    refreshed = await _refresh_message(client, event.chat_id, message.id, current_message)
                    if refreshed is not current_message:
                        current_message = refreshed
                        fresh_positions = find_numbered_buttons(current_message)
                        retry_count = stale_retries.get((row, col), 0)
                        if (row, col) in fresh_positions and retry_count < 1:
                            stale_retries[(row, col)] = retry_count + 1
                            attempted.discard((row, col))
                            pending.insert(0, (row, col))
                        pending.extend(
                            p for p in fresh_positions
                            if p not in attempted and p not in pending
                        )
                    ctx.log.info(
                        "[癫影积分红包] 第%d格回调已失效（红包状态已更新），刷新后继续",
                        idx,
                    )
                else:
                    ctx.log.warning("[癫影积分红包] 第%d格点击异常: %r", idx, e)
                await asyncio.sleep(0.3)
        # 全部试完，落地格全被别人抢走，自己没抢到
        ctx.log.info("[癫影积分红包] 所有格子均已被抢完，未抢到 msg=%s", message.id)
        await records.add_history({"type": "癫影积分红包", "group_id": event.chat_id,
                             "meta": brief, "result": "未抢到", "ok": False})

    ctx.log.info(
        "[癫影积分红包] 已加载：自动抢包=%s，报名验证=%s，固定机器人=%s，固定群=%s，延迟=%s~%s 秒",
        "开启" if ctx.config.get("dyp_enabled", False) else "关闭",
        "开启" if ctx.config.get("dyp_enabled", False) else "关闭",
        _DYP_BOT_ID,
        _DYP_GROUP_ID,
        ctx.config.get("dyp_delay", 0),
        ctx.config.get("dyp_delay_max", 0),
    )


async def _notify(ctx, client, text, level="info", *, message=None, chat=None):
    try:
        lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
        rows = [{"项目": "状态" if index == 0 else f"详情 {index}", "内容": line}
                for index, line in enumerate(lines)]
        rows = rows or [{"项目": "详情", "内容": "暂无内容"}]
        message_link = _message_link(message, chat) if message is not None else ""
        if message_link:
            await ctx.notify(
                _rich_notice(rows, message_link),
                level=level,
                category="癫影积分红包",
                account=client, count_activity=False,
                format="rich",
            )
        else:
            await ctx.notify(rows, level=level, category="癫影积分红包", account=client, count_activity=False)
            if message is not None:
                ctx.log.warning(
                    "[癫影积分红包] 无法生成红包消息链接：chat=%s，消息=%s",
                    getattr(message, "chat_id", None), getattr(message, "id", None),
                )
    except Exception as exc:  # noqa: BLE001
        ctx.log.warning("[癫影积分红包] 通知发送失败：%r", exc)


async def teardown(ctx):
    _clicked.clear()
    _answered_verifications.clear()

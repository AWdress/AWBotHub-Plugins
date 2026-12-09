# =============================================================================
# AWBotHub 插件：发红包（red_packet_send）
#
# 用你的「用户账号」在群里发拼手气红包：
#   1. 你发命令 `创建红包 总额 个数` 创建活动；
#   2. 随机口令默认以验证码图片公布，也可开启文字模式直接复制；
#   3. 群友发送完整口令参与；可选每领取一份就换新口令，旧码立即失效；
#   4. 按拼手气随机分配，用 `+金额` reply 给每个参与者（群转账bot实际打款）；
#   5. 抢完或超时后自动结算公布；创建者可发 `结束红包` 提前结束、`红包状态` 查看进度。
#
# 迁移自 AWLottery plugins/user/games/red_packet.py（InstantRedPacketMonitor）的
# 发包侧。文字模式方便复制，不具有验证码图片的防复制作用。
# 验证码用 PIL 纯 Python 绘制（平台 venv 已装 Pillow），见 _captcha.py。
#
# 不依赖平台 service / DB / libs.others：
#   - build_user_markdown_link → _activity.build_user_link
#   - is_user_in_send_blacklist → config 字段「屏蔽用户ID」（blacklist_ids）
# 活动状态为短时进程内内存；后台任务（超时结算、延迟删消息）登记集合，teardown 全 cancel。
# MY_TGID→ctx.owner_id，通知→ctx.notify。
#
# scope=user：靠你的账号发命令 + 收参与 + 发钱。
# =============================================================================
from __future__ import annotations

from ._activity import (
    ActivityManager, cancel_all_tasks, chat_name, is_create_command, to_int, delete_message,
)

__plugin__ = {
    "name": "发红包",
    "id": "red_packet_send",
    "version": '2.1.0',
    "requirements": ["Pillow>=10.0"],
    "author": "AWdress",
    "scope": "user",
    "default_enabled": False,
    "render_mode": "vue",
    "description": "用你的账号在群里发拼手气红包，支持验证码图片或可复制的文字口令，可选每领取一份后更换口令、旧码立即失效。按拼手气随机分配魔力，自带 Vue 配置页和红包监控。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_redpacket.png",
    "changelog": "v2.0.5 平台扩展接口适配\n- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n\n"
              "v2.0.4 iOS 风格配置页\n- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n- 保留已有配置、默认值与业务接口\n\nv1.0.13 重复参与反馈\n- 用户再次发送当前有效参与口令时，回复重复参与无效提示\n- 提示 8 秒后自动删除，普通聊天不会被误判为重复参与\n\nv1.0.12 显示群组名称\n- 红包监控和历史记录显示群组名称并保留 UID\n- 创建、超时和结算日志显示群组名称\n\nv1.0.11 修复红包金额\n- 统一用整数魔力分配，避免按分切再取整导致小份额打成 0 或扣发不符\n- 总额不足以每个红包至少 1 魔力时拒绝创建",
}

__plugin__["changelog"] = 'v2.0.6 接入平台 UI 工具箱\n- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n\n' + __plugin__["changelog"]

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.7 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")
__plugin__["changelog"] = "v2.0.8 红包富文本展示\n- 文字口令公告、状态与领取明细默认使用原生富文本，普通账号由平台降级\n- 保留图片验证码与纯文本打款；分段回执统一清理，发送结果不明不重发\n\n" + __plugin__.get("changelog", "")

# vue 模式无 config_schema：配置默认值集中此处备查（后端各处 ctx.config.get(k, 默认) 已带默认，
# 前端 Config.vue 用同一套默认初始化表单）。
DEFAULTS = {
    "message_style": "poster",
    "enabled": True, "create_word": "创建红包", "status_word": "红包状态", "end_word": "结束红包",
    "code_length": 4, "text_mode": False, "rotate_code": False,
    "max_amount": 0, "max_count": 0, "activity_timeout_minutes": 30, "end_delete_delay": 10,
    "transfer_prefix": "+", "congrats_text": "恭喜 {name} 抢到 {amount} 魔力！",
    "blacklist_ids": "",
}

# 活动管理器（setup 时创建）
_manager: ActivityManager | None = None


async def _fill_chat_titles(ctx, items: list[dict]) -> list[dict]:
    apps = list(getattr(ctx, "user_apps", None) or [])
    if not apps:
        return items
    cache = {}
    for item in items:
        chat_id = item.get("chat_id")
        if chat_id is None or item.get("chat_title"):
            continue
        if chat_id not in cache:
            try:
                chat = await apps[0].get_entity(chat_id)
                cache[chat_id] = chat_name(chat, chat_id)
            except Exception:  # noqa: BLE001
                cache[chat_id] = str(chat_id)
        item["chat_title"] = cache[chat_id]
    return items


async def setup(ctx):
    global _manager
    from ._command_runtime import CommandTasks
    import copy
    command_tasks = CommandTasks(ctx)
    _manager = ActivityManager(ctx, dict(await ctx.storage.items()))

    from ._surfaces import register, number
    async def dashboard_overview():
        active = [row for row in _manager.active.values() if isinstance(row, dict)] if _manager else []
        history = _manager.history() if _manager else []
        return {"metrics": [{"label": "进行中的红包", "value": len(active), "unit": "个"},
                            {"label": "待领取", "value": number(sum(number(row.get("remaining_count")) for row in active)), "unit": "份"},
                            {"label": "已结算记录", "value": len(history), "unit": "个"}],
                "message": "结算记录最多保留 100 个；此处不展示口令或参与者资料，也不发放红包。"}
    register(ctx, dashboard_overview, title="红包活动", page=True)

    # ───────── 创建红包：你的账号发出命令（outgoing）─────────
    @ctx.on_message(
        pattern=lambda text: bool(is_create_command(text or "", ctx.config.get("create_word", "创建红包") or "创建红包", to_int(ctx.config.get("max_amount", 0), 0), to_int(ctx.config.get("max_count", 0), 0))),
        incoming=False, outgoing=True, interactive=True, priority=100,
    )
    async def on_create(event):
        if not event.is_group or not event.raw_text:
            return
        client, message = event.client, event.message
        if not ctx.config.get("enabled", True):
            return
        create_word = ctx.config.get("create_word", "创建红包") or "创建红包"
        params = is_create_command(
            message.text,
            create_word,
            to_int(ctx.config.get("max_amount", 0), 0),
            to_int(ctx.config.get("max_count", 0), 0),
        )
        if not params:
            return
        if not command_tasks.claim(event, "command:create-redpacket"):
            return
        original = copy.copy(message)
        own_media = bool(getattr(message, "media", None) or getattr(message, "photo", None) or getattr(message, "document", None))
        status = await message.reply("处理中…") if own_media else (await message.edit("处理中…") or message)
        async def work():
            await _manager.create_redpacket(client, original, params, await event.get_sender(), await event.get_chat())
            await delete_message(status)
        await command_tasks.submit("command:create-redpacket", work, name="redpacket-create-command", on_failure=status.edit)

    # ───────── 查看状态 / 结束：你的账号发出命令（outgoing）─────────
    @ctx.on_message(
        pattern=lambda text: (text or "").strip() in (ctx.config.get("status_word", "红包状态") or "红包状态", ctx.config.get("end_word", "结束红包") or "结束红包"),
        incoming=False, outgoing=True, interactive=True, priority=100,
    )
    async def on_status_or_end(event):
        if not event.is_group or not event.raw_text:
            return
        client, message = event.client, event.message
        if not ctx.config.get("enabled", True):
            return
        text = (message.text or "").strip()
        status_word = ctx.config.get("status_word", "红包状态") or "红包状态"
        end_word = ctx.config.get("end_word", "结束红包") or "结束红包"
        if text != status_word and text != end_word:
            return
        if not command_tasks.claim(event, "command:manage-redpacket"):
            return
        original = copy.copy(message)
        own_media = bool(getattr(message, "media", None) or getattr(message, "photo", None) or getattr(message, "document", None))
        status = await message.reply("处理中…") if own_media else (await message.edit("处理中…") or message)
        async def work():
            if text == status_word:
                await _manager.get_activity_status(client, event.chat_id)
            else:
                await _manager.end_activity_by_user(client, original, await event.get_sender())
            await delete_message(status)
        await command_tasks.submit("command:manage-redpacket", work, name="redpacket-manage-command", on_failure=status.edit)

    # ───────── 群友参与：群内进来的文本消息（incoming）─────────
    @ctx.on_message(incoming=True, outgoing=False)
    async def on_participation(event):
        if not event.is_group or not event.raw_text:
            return
        client, message = event.client, event.message
        if not ctx.config.get("enabled", True):
            return
        try:
            await _manager.handle_participation(client, message, await event.get_sender())
        except Exception as e:  # noqa: BLE001
            ctx.log.error("[发红包] 处理参与失败: %r", e)

    # ───────── 前端(Config.vue)用的后端接口 ─────────
    @ctx.on_api("/activities", methods=["GET"])
    async def _api_activities(req):
        items = _manager.snapshot() if _manager else []
        return {"items": await _fill_chat_titles(ctx, items)}

    @ctx.on_api("/history", methods=["GET"])
    async def _api_history(req):
        items = _manager.history() if _manager else []
        return {"items": await _fill_chat_titles(ctx, items)}

    @ctx.on_api("/end", methods=["POST"])
    async def _api_end(req):
        data = req.json or {}
        key = data.get("key")
        if not key or not _manager:
            return {"ok": False, "message": "缺少活动标识"}
        try:
            ok = await _manager.end_by_key(str(key))
        except Exception as e:  # noqa: BLE001
            ctx.log.error("[发红包] 前端结束活动失败: %r", e)
            return {"ok": False, "message": f"结束异常：{e}"}
        return {"ok": ok, "message": "已结束" if ok else "未找到进行中的红包"}

    ctx.log.info("[发红包] 已加载")


async def teardown(ctx):
    global _manager
    cancel_all_tasks()
    if _manager is not None:
        await _manager.close()
    _manager = None

__plugin__["changelog"] = "v2.0.9 单条海报图文\n- 文字口令和验证码均使用海报，验证码不可用时停止发布，不公开完整口令。\n- 顶部紧凑摘要图片＋同条消息正文图注；长名单仅展示前几名与总数\n- 消息样式可选典藏海报／简洁票据，默认典藏海报，普通账号无需会员\n- 内置开源中文字体，保留自动清理、取消和防重复业务；网络结果不明不补发\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.1.0 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]

# =============================================================================
# AWBotHub 插件：AI 助手（ai）
#
# 用你的用户账号提供两种 AI 能力：
#   1. 人形回复：私聊直接对话；群里 @你 或回复你的消息时对话（带上下文记忆）。
#   2. /ai 解释：回复一条消息（或图片）再发 /ai，让 AI 解释/解答（单次，无记忆）。
#
# AI 能力统一通过平台 ctx.ai 调用，对话历史存 ctx.kv。
# Vue 模式：配置/对话记忆管理界面由自带 Vue 组件渲染（frontend/src/Config.vue），
# 配置默认值集中在 DEFAULTS，后端接口见 setup 里的 ctx.on_api。
# =============================================================================

import asyncio
import os
import random
import re
import tempfile
import time
from collections import deque
from io import BytesIO

from ._engine import generate, generate_image, classify_error
from ._images import extract_reference_image
from ._timing import CommandTiming
from ._command_runtime import CommandRuntime
from ._reply import (
    DEFAULT_EXPLAIN_REPLY_TEMPLATE, DEFAULT_REPLY_TEMPLATE, build_reply, send_reply,
)

__plugin__ = {
    "name": "AI 助手",
    "id": "ai",
    "version": '2.2.8',
    "min_platform_version": '2.0.4.4',
    "author": "AWdress",
    "description": "私聊/群@你时 AI 人形对话，支持主动搭话、/ai 图文解释、文字及参考图生图；复用平台 AI 配置，默认原生富文本回复，非会员自动降级，支持引用、代码块、表格、完整链接与自定义回复模板。自带 Vue 配置界面。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/ai.png",
    "changelog": (
        'v2.2.8 主动搭话按到期时间执行\n'
        '- 移除固定一分钟心跳，按随机搭话时间等待，到期业务仍受平台授权与资源治理\n'
        '- 关闭或未配置群组不启动计时器，保留发送顺序、失败防重和停用清理\n'
        '\n'
        'v2.2.7 精简配置说明\n'
        '- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n'
        '- 配置项、默认值及业务行为保持不变\n'
        '\n'
        'v2.2.6 命令优先响应与受控后台执行\n'
        '- 解释和生图采用精确优先短入口，先反馈再读取引用、下载图片及调用模型，带图命令保留原图\n'
        '- 长任务继续受平台授权重检、资源准入、超时与停用取消管理，补齐满额和失败反馈及消息去重\n'
        '- 拆分首次反馈、后台准入和模型耗时；需要支持 priority 的 AWBotHub 2.0.4.3 或更新平台\n'
        '\n'
        'v2.2.5 修复会话范围识别\n'
        '- 各配置字段仅显示当前填写的会话，不再混入其他字段或历史会话\n'
        '- 会话名单支持中英文逗号、空白和数组；非空无效名单不再误放行，保留原有权限语义\n'
        '\n'
        'v2.2.4 接入平台 UI 工具箱\n'
        '- 配置与功能页面按需复用平台控件、分页列表及加载／错误／空白状态\n'
        '- 保留原有功能与敏感配置处理，兼容平台明暗／透明主题和旧版界面\n'
        '\n'
        'v2.2.3 参考图查询优化与分段耗时诊断\n'
        '- 带图生图命令不再读取未使用的其他回复消息\n'
        '- 解释和生图记录回复、参考图、模型调用与结果发送耗时，不记录消息正文或凭据\n'
        '- 普通文字、回复文字和参考图路径保持兼容，不增加查询或重复生成\n'
        '\n'
        'v2.2.2 人形命令前置查询优化\n'
        '- 对话与主动搭话监听先本地过滤发出消息和无关命令，避免阻塞其他命令\n'
        '- 保留解释、生图及参考图所需查询，不混淆首次反馈与模型生成耗时\n'
        '\n'
        'v2.2.1 平台扩展接口适配\n'
        '- 新增当前实例的只读仪表盘统计，不联网、不启动业务任务、不展示敏感内容\n'
        '- 新增独立业务功能页，保留原配置和业务操作，支持宿主主题及实例命名空间\n'
        '\n'
        'v2.2.0 参考图生图\n'
        '- 回复图片发送生图命令，或在图片说明中填写命令，保留原图并关联生成结果\n'
        '- 复用平台生图权限、模型、代理及统计，无需额外配置接口和密钥；服务需支持图片编辑\n'
        '- 参考图限额下载、方向校正、等比缩小并移除元数据；失败不忽略参考图、不自动重复生成\n'
        '\n'
        'v2.1.1 iOS 风格配置页\n'
        '- 更新分组、控件与交互反馈，兼容平台透明主题与减少动态效果\n'
        '- 保留已有配置、默认值与业务接口\n'
        '\n'
        'v2.1.0 富文本回复与模板\n'
        '- 默认原生富文本，非会员或原生能力不可用时自动降级\n'
        '- 引用、代码块、表格、完整链接与自定义回复模板；长回答安全分段\n'
        '- 保留原有设置和平台 AI 路由，不新增搜索接口\n'
        '\n'
        'v1.3.6 修复 /ai 解释格式显示\n'
        '- 编辑解释消息时显式启用 Telegram HTML 解析\n'
        '- 问题与回答继续进行 HTML 转义，避免内容注入标签\n'
        '- HTML 编辑失败时使用不解析格式的纯文本降级\n'
        '\n'
        'v1.3.5 修复 /ai 空响应解析失败\n'
        '- 上游偶发返回空正文或非 JSON 时退避重试一次\n'
        '- 连续异常时返回接口地址、模型兼容性和上游状态提示\n'
        '\n'
        'v1.3.3 修复平台 AI 调用\n'
        '- 清理遗留的插件 API Key 校验，不再误报未配置 API Key\n'
        '- 对话、解释、主动搭话和生图均按平台统一 AI 能力判断\n'
        '- 清理前端与后端遗留的旧接口配置字段\n'
        '\n'
        'v1.3.2 修复插件解析失败\n'
        '- 修复版本日志中的未转义引号导致 __init__.py 语法错误\n'
        '- 插件更新后可正常重新加载\n'
        '\n'
        'v1.3.1 前端移除自带 API 配置字段\n'
        '- 删除接口分组，移除 api_key/base_url/model 配置界面\n'
        '- 移除生图模型字段和测试连接功能\n'
        '- 配置界面仅保留功能开关和业务参数\n'
        '\n'
        'v1.3.0 改为仅使用平台统一 AI\n'
        '- 移除插件自带 OpenAI 配置的回退逻辑，仅调用平台统一 AI\n'
        '- 不再需要配置 api_key/base_url/model，统一由平台管理\n'
        '- 代码精简，去除 openai 库直接依赖\n'
        '\n'
        'v1.2.0 接入平台统一 AI 能力\n'
        '- 优先使用平台统一配置的 AI 服务（管理员在「系统设置→AI 服务」配置一次，所有插件共享）\n'
        '- 平台 AI 不可用时自动回退到插件自带的 OpenAI 配置\n'
        '- 无需为每个插件重复填写服务地址和密钥\n'
        '\n'
        'v1.1.0 新增 AI 生图\n'
        '- 新增独立生图模型、尺寸与质量配置，支持任意 OpenAI 兼容生图模型\n'
        '- 新增 /生图、.生图、/draw、.draw 命令，生成后直接发送图片到当前会话\n'
        '- 兼容接口返回 base64、data URL 或普通图片 URL\n'
        '\n'
        'v1.0.7 修复异常捕获\n'
        '- 修复解析回复时未捕获 ValueError 导致偶发报错中断\n'
        '\n'
        'v1.0.6 更新插件 Logo\n'
        '- 使用 AI 助手专属图片作为插件卡片与市场图标\n'
        '\n'
        'v1.0.5 修复主动搭话定时任务\n'
        '- 未启用主动搭话时不再注册每分钟检查任务'
    ),
    "scope": "user",
    "requirements": ["Pillow>=10.0"],
    "default_enabled": False,
    "render_mode": "vue",
}







# vue 模式无 config_schema：配置默认值集中在此，供后端读取（前端 Config.vue 用同一套默认
# 初始化表单）。后端各处 ctx.config.get(key, 默认) 已带默认值，此处仅作文档/单点参考。
DEFAULTS = {
    "enable_rich_reply": True,
    "reply_template": DEFAULT_REPLY_TEMPLATE,
    "explain_reply_template": DEFAULT_EXPLAIN_REPLY_TEMPLATE,
    "enable_image_generation": True,
    "image_size": "1024x1024", "image_quality": "auto",
    "enable_private_chat": True, "enable_group_chat": True, "group_chat_ids": "",
    "system_prompt": (
        "# Role\n你是一个相处了很久的普通网友。\n\n"
        "# Rules\n"
        "1. 语气口语化、随性、接地气，就像在微信或QQ上聊天。\n"
        "2. 每次回复必须精简，严禁长篇大论。\n"
        "3. 绝对不能超过 20 个字。\n"
        "4. 绝对不要在回复中模仿、复述或带入用户的动作动作。\n"
        "5. 偶尔可以在句末加一个合适的 emoji（如 😂、🤷‍♂️、👀），不要过多。"
    ),
    "max_history": 10,
    "enable_proactive": False, "proactive_chat_ids": "",
    "proactive_min_minutes": 60, "proactive_max_minutes": 180,
    "enable_explain_command": True, "enable_explain_prompt": False,
    "explain_prompt": (
        "你是一个群聊消息解读助手。请根据用户【回复的消息内容】进行解释与答疑，简明清晰。\n"
        "输出结构：\n1) 这句话/这段话的主要意思\n2) 语气/态度\n3) 可能的隐含信息（没有就写'无'）\n\n"
        "需要解释的消息内容：{content}"
    ),
    "white_list_chats": "",
}

# .ai 解释用的中性系统提示（不套人设）
_EXPLAIN_SYSTEM = (
    "你是一个中立、专业的助手，负责解答问题、解释内容和编写代码。"
    "直接给出准确、清晰的答案，不要扮演任何角色。就事论事，只回答被问到的内容；"
    "写代码时给出完整可用的代码；回答完就结束，不要画蛇添足、不要主动追问或推销后续服务。"
)


# 主动搭话用的追加系统提示（叠加在人设之后）
_PROACTIVE_SYSTEM = (
    "现在你要在群里主动搭话：下面是一条群友刚发的消息，请你像群里熟人一样自然接话，"
    "开启一段轻松的闲聊。只输出一句简短、口语化的话，别太长、别客套、别像客服，"
    "不要加引号、不要复述对方原话、不要@任何人。"
)

# 主动搭话候选消息缓冲：chat_id -> deque[{msg_id,user_id,name,text,ts}]
_recent: dict[int, deque] = {}
_chat_names: dict[int, str] = {}
_runtime_ctx = None
_RECENT_MAX = 50          # 每群最多缓存多少条
_RECENT_TTL = 3600        # 只从最近 1 小时内的消息里挑，避免回复陈旧消息


def _ids_configured(raw) -> bool:
    """只有真正留空才表示不限，填写了无效内容不能扩大生效范围。"""
    if raw is None:
        return False
    if isinstance(raw, str):
        return bool(raw.strip())
    if isinstance(raw, (list, tuple, set)):
        return bool(raw)
    return True


def _whitelist_ok(chat_id: int, raw) -> bool:
    return not _ids_configured(raw) or chat_id in _parse_ids(raw)


def _parse_ids(raw) -> list[int]:
    out = []
    items = raw if isinstance(raw, (list, tuple, set)) else [raw]
    for item in items:
        for c in re.split(r"[,，\s]+", str(item if item is not None else "").strip()):
            if not c:
                continue
            try:
                value = int(c)
            except ValueError:
                continue
            if value not in out:
                out.append(value)
    return out


def _chat_name(chat, fallback) -> str:
    return (getattr(chat, "title", None) or getattr(chat, "first_name", None)
            or (f"@{chat.username}" if getattr(chat, "username", None) else None)
            or str(fallback))


async def _chat_name_items(ctx) -> list[dict]:
    cfg = dict(ctx.config or {})
    values = []
    for key in ("group_chat_ids", "proactive_chat_ids", "white_list_chats"):
        for value in _parse_ids(cfg.get(key, "")):
            if value not in values:
                values.append(value)
    apps = list(getattr(ctx, "user_apps", None) or [])
    items = []
    for value in values:
        title = _chat_names.get(value, str(value))
        for app in apps:
            try:
                title = _chat_name(await app.get_entity(value), value)
                break
            except Exception:  # noqa: BLE001
                continue
        _chat_names[value] = title
        items.append({"id": value, "title": title})
    return items


def _to_int(v, default: int) -> int:
    try:
        return int(v)
    except (ValueError, TypeError):
        return default


def _rand_gap_seconds(cfg) -> float:
    """按配置的最小/最大分钟数取一个随机间隔（秒）。"""
    lo = max(1, _to_int(cfg.get("proactive_min_minutes", 60), 60))
    hi = _to_int(cfg.get("proactive_max_minutes", 180), 180)
    if hi > lo:
        return random.uniform(lo, hi) * 60
    return lo * 60


def _hist_key(chat_id: int) -> str:
    return f"hist:{chat_id}"


def _ai_available(ctx, capability: str) -> bool:
    """按平台统一 AI 权限与模型配置判断能力是否可用。"""
    return bool(ctx.ai.is_available(capability))


def _reply_system(system: str, cfg) -> str:
    """仅补充输出格式约定，不改变人设、触发条件或平台 AI 路由。"""
    if not cfg.get("enable_rich_reply", True):
        return system
    return (
        system + "\n\n输出格式：仅在内容需要时使用 Markdown 粗体、引用、代码块或表格，"
        "不要为了排版增加篇幅，仍遵守以上长度与角色要求。不要输出 HTML 标签。"
        "引用资料时保留完整链接；没有实际资料时不要编造来源，也不要声称已联网搜索。"
    )


def _render_reply(cfg, answer: str, *, question: str = "", explain: bool = False):
    default = DEFAULT_EXPLAIN_REPLY_TEMPLATE if explain else DEFAULT_REPLY_TEMPLATE
    key = "explain_reply_template" if explain else "reply_template"
    return build_reply(answer, question=question, template=cfg.get(key) or default)


async def setup(ctx):
    global _runtime_ctx
    previous_commands = getattr(ctx, "_ai_commands", None)
    if isinstance(previous_commands, CommandRuntime) and not previous_commands.closed:
        return  # 同一个上下文重复 setup 不再注册第二组监听器。
    _runtime_ctx = ctx
    commands = CommandRuntime(ctx)
    state = dict(await ctx.storage.items())
    storage_tasks: set[asyncio.Task] = set()

    def state_set(key, value):
        state[key] = value
        task = ctx.create_task(ctx.storage.set(key, value), name=f"AI 存储:{key}")
        storage_tasks.add(task)
        task.add_done_callback(storage_tasks.discard)

    def state_delete(key):
        state.pop(key, None)
        task = ctx.create_task(ctx.storage.delete(key), name=f"AI 删除存储:{key}")
        storage_tasks.add(task)
        task.add_done_callback(storage_tasks.discard)

    async def drain_storage():
        if storage_tasks:
            await asyncio.gather(*list(storage_tasks), return_exceptions=True)

    ctx.add_cleanup(drain_storage)

    from ._surfaces import register
    async def dashboard_overview():
        histories = [value for key, value in state.items()
                     if str(key).startswith("hist:") and isinstance(value, list) and value]
        return {"metrics": [{"label": "有记忆的会话", "value": len(histories), "unit": "个"},
                            {"label": "记忆条目", "value": sum(len(value) for value in histories), "unit": "条"}],
                "rows": [{"label": "主动搭话", "value": "已开启" if ctx.config.get("enable_proactive") else "已关闭"}],
                "message": "仅统计当前实例，不展示会话内容；清空与查看请进入对话记忆页。"}
    register(ctx, dashboard_overview, title="AI 对话记忆", page=True)

    def priority_command(pattern):
        try:
            return ctx.on_message(pattern=pattern, outgoing=True, incoming=False,
                                  interactive=True, priority=100)
        except TypeError as exc:
            raise RuntimeError("AI 命令需要支持 priority 的新版 AWBotHub，请先升级平台") from exc

    async def command_status(event, text, timing, *, own_media):
        try:
            commands.ensure_open()
            if own_media:
                status = await timing.wait("status", event.client.send_message(
                    event.chat_id, text, reply_to=event.message.id, parse_mode=None))
                if status is None:
                    raise RuntimeError("首次反馈未返回消息")
            else:
                status = await timing.wait("status", event.message.edit(text))
            timing.first_feedback()  # 仅成功的编辑/发送算首次反馈，不是读取原消息。
            return status or event.message
        except asyncio.CancelledError:
            timing.outcome = "cancel"
            timing.finish()
            raise
        except Exception as exc:
            timing.error()
            timing.finish()
            ctx.log.warning("[AI] 首次反馈未确认，未启动任务或补发: %s", type(exc).__name__)
            return None

    async def command_reject(event, text, timing, *, own_media):
        timing.error()
        status = await command_status(event, text, timing, own_media=own_media)
        if status is not None:
            commands.cleanup_later(status)
        timing.finish()

    # ── 功能 0：AI 生图命令（自己发出）──
    @priority_command(r"(?is)^\s*[/\.](?:生图|draw)(?=\s|$)")
    async def ai_image(event):
        timing = CommandTiming(ctx.log, "image")
        client, message = event.client, event.message
        text = (message.text or getattr(message, "caption", None) or "").strip()
        matched = re.match(r"^[/\.](?:生图|draw)(?:\s+(.+))?$", text, re.IGNORECASE | re.DOTALL)
        if (not matched or not (getattr(event, "out", False) or getattr(message, "out", False))
                or not commands.claim(event)):
            return
        own_media = bool(getattr(message, "photo", None) or getattr(message, "document", None))
        timing.matched("own_media" if own_media else "reply" if event.is_reply else "plain")
        # 保存快照，编辑命令后不再从可变 message.text 解析输入。
        cfg = dict(ctx.config)
        reply_id = getattr(message, "reply_to_msg_id", None)
        is_reply = bool(event.is_reply)
        prompt = (matched.group(1) or "").strip()
        if not cfg.get("enable_image_generation", True):
            return await command_reject(event, "AI 生图功能未启用", timing, own_media=own_media)
        if not _ai_available(ctx, "image"):
            return await command_reject(event, "平台未配置可用的 AI 生图模型", timing, own_media=own_media)
        if not prompt:
            return await command_reject(event, "用法：/生图 画面描述。参考图：回复图片发送 /生图 修改要求，或在图片说明中填写命令", timing, own_media=own_media)
        notice = "正在根据参考图生成图片…" if own_media else "正在处理生图请求…" if is_reply else "正在生成图片…"
        status = await command_status(event, notice, timing, own_media=own_media)
        if status is None:
            return

        async def generate_result():
            # 首次反馈后才读取必要的回复；自带参考图不读取无用的回复。
            try:
                reply = (await timing.wait("reply", event.get_reply_message())
                         if not own_media and is_reply else None)
            except Exception:
                await commands.update_failure(status, "无法读取被回复的消息，本次未调用生图，请重新回复图片发送命令", timing)
                return
            commands.ensure_open()
            source = message if own_media else reply if reply and (
                getattr(reply, "photo", None) or getattr(reply, "document", None)) else None
            reference = (await timing.wait("reference", extract_reference_image(client, source))
                         if source is not None else None)
            commands.ensure_open()
            image = await timing.wait("model", generate_image(
                ctx, prompt, str(cfg.get("image_size") or "1024x1024"),
                str(cfg.get("image_quality") or "auto"), reference_image=reference,
            ))
            output = BytesIO(image)
            output.name = "ai-generated.png"
            try:
                commands.ensure_open()
                await timing.wait("send", client.send_file(
                    event.chat_id, output,
                    caption="🎨 " + prompt.encode("utf-16-le")[:1800].decode("utf-16-le", errors="ignore"),
                    reply_to=message.id if own_media else getattr(reply, "id", None) or reply_id, parse_mode=None,
                ))
                timing.first_result()
            finally:
                output.close()
            try:
                commands.ensure_open()
                await status.delete()
            except Exception:
                commands.cleanup_later(status)

        await commands.submit("command:image", generate_result, status, timing, name="ai-image-command")

    # ── 功能 1：人形回复（监听收到的私聊/群消息）──
    @ctx.on_message()
    async def human_reply(event):
        client, message = event.client, event.message
        cfg = ctx.config
        # 此处理器只为收到的消息回复。先用本地方向/文本排除自己的
        # 命令，避免在后续 .ai 等处理器前额外等待一次 get_sender RPC。
        if (getattr(event, "out", False) or getattr(message, "out", False)
                or not message.text or message.text.startswith(("/", "."))):
            return
        fu = await event.get_sender()
        if not fu or getattr(fu, "is_self", False) or getattr(fu, "bot", False):
            return
        if not _ai_available(ctx, "text"):
            return

        chat_id = event.chat_id
        chat = await event.get_chat()
        _chat_names[chat_id] = _chat_name(chat, chat_id)
        if not _whitelist_ok(chat_id, cfg.get("white_list_chats", "")):
            return

        is_private = chat_id > 0
        if is_private:
            if not cfg.get("enable_private_chat", True):
                return
            text = message.text.strip()
        else:
            if not cfg.get("enable_group_chat", True):
                return
            # 指定群组限制：留空=所有群；填了则只在这些群生效。
            # 主动搭话的群也一并放行，保证群友回复主动消息后能续聊。
            group_ids = cfg.get("group_chat_ids", "")
            if _ids_configured(group_ids):
                allowed = set(_parse_ids(group_ids))
                if cfg.get("enable_proactive", False):
                    allowed |= set(_parse_ids(cfg.get("proactive_chat_ids", "")))
                if chat_id not in allowed:
                    return
            # 群里仅 @我 或 回复我 时触发
            me = await client.get_me()
            me_id = getattr(me, "id", None)
            me_username = (getattr(me, "username", None) or "").lower()
            replied = await event.get_reply_message() if event.is_reply else None
            is_reply_to_me = bool(me_id and replied and getattr(replied, "sender_id", None) == me_id)
            text_l = (message.text or "").lower()
            mentioned = bool(me_username and f"@{me_username}" in text_l)
            if not (mentioned or is_reply_to_me):
                return
            text = message.text
            if me_username:
                text = re.sub(f"@{re.escape(me_username)}", "", text, flags=re.IGNORECASE).strip()
            if not text:
                return

        # 跳过命令
        if text.startswith("/") or text.startswith("."):
            return

        try:
            max_hist = int(cfg.get("max_history", 10) or 0)
            system_prompt = cfg.get("system_prompt") or "你是一个有用的助手。"
            # 取历史
            history = state.get(_hist_key(chat_id), []) if max_hist > 0 else []
            messages = [{"role": "system", "content": _reply_system(system_prompt, cfg)}]
            messages.extend(history)
            messages.append({"role": "user", "content": text})

            try:
                reply = await generate(ctx, messages)
            except Exception as e:  # noqa: BLE001
                ctx.log.warning("[AI] 人形回复生成失败: %r", e)
                return  # 人形回复失败静默，不打扰群
            if not reply:
                return

            await send_reply(
                client, chat_id, _render_reply(cfg, reply, question=text),
                rich=cfg.get("enable_rich_reply", True),
            )

            # 更新历史（裁剪到 max_hist 条 user/assistant）
            if max_hist > 0:
                history.append({"role": "user", "content": text})
                history.append({"role": "assistant", "content": reply})
                if len(history) > max_hist:
                    history = history[-max_hist:]
                state_set(_hist_key(chat_id), history)
        except Exception:  # noqa: BLE001
            ctx.log.exception("[AI] 人形回复处理异常")

    # ── 功能 2：/ai 解释命令（自己发出）──
    @priority_command(r"(?i)^[/\.]ai(?=\s|$)")
    async def ai_explain(event):
        timing = CommandTiming(ctx.log, "explain")
        client, message = event.client, event.message
        if (not re.match(r"^[/\.]ai(?:\s|$)", message.text or "", re.IGNORECASE)
                or not (getattr(event, "out", False) or getattr(message, "out", False))
                or not commands.claim(event)):
            return
        cfg = dict(ctx.config)
        own_media = bool(getattr(message, "photo", None) or getattr(message, "document", None))
        timing.matched("own_media" if own_media else "reply" if event.is_reply else "plain")
        # 必须在 edit() 前保存命令与引用信息；真实消息对象可能随编辑变化。
        command_text = (message.text or "").strip()
        extra_text = re.sub(r"^[/\.]ai\s*", "", command_text, flags=re.IGNORECASE).strip()
        is_reply = bool(event.is_reply)
        reply_id = getattr(message, "reply_to_msg_id", None)
        if not cfg.get("enable_explain_command", True):
            return await command_reject(event, "/ai 解释命令未启用", timing, own_media=own_media)
        if not is_reply and not own_media and not extra_text:
            return await command_reject(event, "请回复要解释的消息/图片，或在 /ai 后直接带文本", timing, own_media=own_media)
        if not is_reply and not own_media and not _ai_available(ctx, "text"):
            return await command_reject(event, "平台未配置可用的 AI 文本模型", timing, own_media=False)
        status = await command_status(event, "正在解释中...", timing, own_media=own_media)
        if status is None:
            return

        async def explain_result():
            # 所有原消息查询、下载和模型调用都在首个反馈及受控准入之后。
            reply = await timing.wait("reply", event.get_reply_message()) if is_reply and not own_media else None
            commands.ensure_open()
            source = message if own_media else reply
            target_text = (getattr(reply, "text", None) or getattr(reply, "caption", None) or "").strip() if reply else ""
            image_bytes = await timing.wait("reference", _extract_image(client, source, ctx)) if source else None
            commands.ensure_open()
            if source is not None and (getattr(source, "photo", None) or getattr(source, "document", None)) and not image_bytes:
                await commands.update_failure(status, "图片下载未完成，本次未调用模型，请重新发送命令", timing)
                return
            capability = "vision" if image_bytes else "text"
            if not _ai_available(ctx, capability):
                await commands.update_failure(status, f"平台未配置可用的 AI {'识图' if capability == 'vision' else '文本'}模型", timing)
                return
            if not target_text and not extra_text and not image_bytes:
                await commands.update_failure(status, "请回复要解释的消息/图片，或在 /ai 后直接带文本", timing)
                return
            content = target_text or extra_text or "请解释这张图片表达的内容。"
            if cfg.get("enable_explain_prompt", False):
                template = cfg.get("explain_prompt") or "{content}"
                try:
                    prompt = template.format(content=content)
                except (KeyError, IndexError, ValueError):
                    prompt = content
            else:
                prompt = content
            messages = [
                {"role": "system", "content": _reply_system(_EXPLAIN_SYSTEM, cfg)},
                {"role": "user", "content": prompt},
            ]
            response = await timing.wait("model", generate(ctx, messages, image_bytes=image_bytes))
            commands.ensure_open()
            if not response:
                await commands.update_failure(status, "AI 未返回内容（检查模型/密钥/接口）", timing)
                return
            # 分段只安排已确认成功的消息；不因某次回执不明而重复投递。
            cleanup_scheduled = set()

            def cleanup_part(part):
                timing.first_result()
                marker = id(part)
                if marker not in cleanup_scheduled:
                    cleanup_scheduled.add(marker)
                    commands.cleanup_later(part)

            sent = await timing.wait("send", send_reply(
                client, event.chat_id, _render_reply(cfg, response, question=content, explain=True),
                rich=cfg.get("enable_rich_reply", True),
                reply_to=message.id if own_media else getattr(reply, "id", None) or reply_id,
                on_sent=cleanup_part,
            ))
            if sent:
                timing.first_result()  # 兼容未调用 on_sent 的投递实现，仍早于状态消息删除。
            try:
                commands.ensure_open()
                await status.delete()
            except Exception:  # noqa: BLE001
                commands.cleanup_later(status)
            for part in sent:
                cleanup_part(part)

        await commands.submit("command:ai", explain_result, status, timing, name="ai-explain-command")

    # ── 功能 3：随机主动搭话 ──
    # 3a. 记录「主动搭话群组」里群友的近期消息，作为搭话候选。
    @ctx.on_message()
    async def record_recent(event):
        message = event.message
        if (getattr(event, "out", False) or getattr(message, "out", False)
                or not event.is_group):
            return
        # 原本就在收到消息后排除空文本和命令；提前执行，无需先查询群和发送者。
        text = (message.text or "").strip()
        if not text or text.startswith("/") or text.startswith("."):
            return
        cfg = ctx.config
        if not cfg.get("enable_proactive", False):
            return
        pids = _parse_ids(cfg.get("proactive_chat_ids", ""))
        if not pids or event.chat_id not in pids:
            return
        chat = await event.get_chat()
        _chat_names[event.chat_id] = _chat_name(chat, event.chat_id)
        fu = await event.get_sender()
        if not fu or getattr(fu, "is_self", False) or getattr(fu, "bot", False):
            return
        buf = _recent.setdefault(event.chat_id, deque(maxlen=_RECENT_MAX))
        buf.append({
            "msg_id": message.id, "user_id": fu.id,
            "name": getattr(fu, "first_name", "") or "", "text": text,
            "ts": time.time(),
        })

    # 3b. 到达随机截止时间后才进入平台受控业务，不做每分钟空检查。
    async def proactive_tick():
        cfg = ctx.config
        if not cfg.get("enable_proactive", False) or not _ai_available(ctx, "text"):
            return
        pids = _parse_ids(cfg.get("proactive_chat_ids", ""))
        if not pids:
            return
        now = time.time()
        next_ts = state.get("proactive_next_ts")
        if next_ts is None:
            # 首次：排到未来某个随机时刻，不立即发
            state_set("proactive_next_ts", now + _rand_gap_seconds(cfg))
            return
        if now < next_ts:
            return
        # 到点：先排下一次，再尝试搭话（失败也不赖着重试）
        state_set("proactive_next_ts", now + _rand_gap_seconds(cfg))

        apps = list(ctx.users or [])
        if not apps:
            return
        client = apps[0]

        random.shuffle(pids)
        for chat_id in pids:
            buf = _recent.get(chat_id)
            cands = [m for m in (buf or []) if now - m["ts"] <= _RECENT_TTL]
            if not cands:
                continue
            target = random.choice(cands)
            system_prompt = cfg.get("system_prompt") or "你是一个有用的助手。"
            messages = [
                {"role": "system", "content": _reply_system(f"{system_prompt}\n\n{_PROACTIVE_SYSTEM}", cfg)},
                {"role": "user", "content": target["text"]},
            ]
            try:
                opener = await generate(ctx, messages)
            except Exception as e:  # noqa: BLE001
                ctx.log.warning("[AI] 主动搭话生成失败: %r", e)
                return
            if not opener:
                return
            try:
                await send_reply(
                    client, chat_id, _render_reply(cfg, opener, question=target["text"]),
                    rich=cfg.get("enable_rich_reply", True), reply_to=target["msg_id"],
                )
            except Exception as e:  # noqa: BLE001
                ctx.log.warning("[AI] 主动搭话发送失败 group=%s (%s): %r",
                                _chat_names.get(chat_id, str(chat_id)), chat_id, e)
                return
            ctx.log.info("[AI] 主动搭话 group=%s (%s) 回复 msg=%s",
                         _chat_names.get(chat_id, str(chat_id)), chat_id, target["msg_id"])

            # 把这轮开场写进历史，群友回复后续聊时有上下文
            max_hist = int(cfg.get("max_history", 10) or 0)
            if max_hist > 0:
                history = state.get(_hist_key(chat_id), [])
                history.append({"role": "user", "content": target["text"]})
                history.append({"role": "assistant", "content": opener})
                if len(history) > max_hist:
                    history = history[-max_hist:]
                state_set(_hist_key(chat_id), history)

            # 用掉的候选移除，避免重复回同一条
            try:
                buf.remove(target)
            except ValueError:
                pass
            return

    # 等待在 execute 外，只有到期业务才占用授权/资源执行范围。
    # 配置保存后重载/重新启用插件，避免新旧计时器并存。
    if ctx.config.get("enable_proactive", False) and _parse_ids(ctx.config.get("proactive_chat_ids", "")):
        from ._proactive import wait_and_reply
        ctx._ai_proactive_task = ctx.create_task(wait_and_reply(
            ctx, state, lambda value: state_set("proactive_next_ts", value), proactive_tick,
            active=lambda: bool(ctx.config.get("enable_proactive", False)
                                and _parse_ids(ctx.config.get("proactive_chat_ids", ""))),
            gap=lambda: _rand_gap_seconds(ctx.config),
        ), name="ai-proactive-deadline")

    # ── 前端(Config.vue)用的后端接口 ──
    @ctx.on_api("/test", methods=["POST"])
    async def _api_test(req):
        if not _ai_available(ctx, "text"):
            return {"ok": False, "message": "平台未配置可用的 AI 文本模型"}
        try:
            reply = await generate(ctx, [{"role": "user", "content": "ping"}])
            return {"ok": True, "message": "平台 AI 连接正常" + (f"（回复：{reply[:30]}）" if reply else "")}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": classify_error(e)}

    @ctx.on_api("/histories", methods=["GET"])
    async def _api_histories(req):
        items = []
        try:
            keys = [k for k in state if str(k).startswith("hist:")]
        except Exception:  # noqa: BLE001
            keys = []
        for k in keys:
            try:
                chat_id = int(str(k)[len("hist:"):])
            except (ValueError, TypeError):
                continue
            hist = state.get(k, []) or []
            if not isinstance(hist, list) or not hist:
                continue
            last = ""
            for m in reversed(hist):
                if isinstance(m, dict) and m.get("content"):
                    last = str(m["content"])
                    break
            items.append({
                "chat_id": chat_id, "chat_title": _chat_names.get(chat_id, str(chat_id)),
                "is_private": chat_id > 0,
                "count": len(hist), "last": last[:60],
            })
        items.sort(key=lambda x: x["count"], reverse=True)
        # 下次主动搭话时刻（epoch → 本地时间字符串）
        proactive_next = ""
        nxt = state.get("proactive_next_ts")
        if nxt:
            try:
                from datetime import datetime
                proactive_next = datetime.fromtimestamp(float(nxt)).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:  # noqa: BLE001
                proactive_next = ""
        return {"items": items, "proactive_next": proactive_next}

    @ctx.on_api("/chat_names", methods=["GET"])
    async def _api_chat_names(req):
        return {"items": await _chat_name_items(ctx)}

    @ctx.on_api("/history", methods=["GET"])
    async def _api_history(req):
        raw = (req.query.get("chat_id") if hasattr(req, "query") else None) or ""
        try:
            chat_id = int(raw)
        except (ValueError, TypeError):
            return {"chat_id": raw, "messages": []}
        hist = state.get(_hist_key(chat_id), []) or []
        msgs = [{"role": m.get("role", ""), "content": m.get("content", "")}
                for m in hist if isinstance(m, dict)]
        return {"chat_id": chat_id, "messages": msgs}

    @ctx.on_api("/history/clear", methods=["POST"])
    async def _api_history_clear(req):
        data = req.json or {}
        if data.get("all"):
            try:
                keys = [k for k in state if str(k).startswith("hist:")]
            except Exception:  # noqa: BLE001
                keys = []
            for k in keys:
                try:
                    state_delete(k)
                except Exception:  # noqa: BLE001
                    pass
            return {"ok": True, "cleared": len(keys)}
        chat_id = data.get("chat_id")
        if chat_id is None:
            return {"ok": False, "message": "缺少 chat_id"}
        try:
            state_delete(_hist_key(int(chat_id)))
        except Exception:  # noqa: BLE001
            pass
        return {"ok": True}

    ctx._ai_commands = commands


async def _extract_image(client, reply, ctx):
    """下载被回复消息里的图片/文档为 bytes，失败返回 None。"""
    media = getattr(reply, "photo", None) or getattr(reply, "document", None)
    if not media:
        return None
    tmp_path = None
    downloaded = None
    try:
        suffix = ".jpg"
        doc = getattr(reply, "document", None)
        if doc and getattr(doc, "file_name", None) and "." in doc.file_name:
            suffix = "." + doc.file_name.rsplit(".", 1)[-1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as t:
            tmp_path = t.name
        downloaded = await client.download_media(reply, file=tmp_path)
        with open(downloaded or tmp_path, "rb") as f:
            return f.read()
    except Exception as e:  # noqa: BLE001
        ctx.log.debug("[AI] 下载图片失败: %s", type(e).__name__)
        return None
    finally:
        for p in (downloaded, tmp_path):
            if p and isinstance(p, str) and os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


async def _auto_del(message, delay: int):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


async def _edit_autodel(message, text: str, delay: int = 30):
    try:
        m = await message.edit(text)
    except Exception:
        m = message
    if _runtime_ctx is not None:
        _runtime_ctx.create_task(_auto_del(m, delay), name="ai-auto-delete")


async def teardown(ctx):
    global _runtime_ctx
    proactive = getattr(ctx, "_ai_proactive_task", None)
    if proactive is not None and not proactive.done():
        proactive.cancel()
        await asyncio.gather(proactive, return_exceptions=True)
    commands = getattr(ctx, "_ai_commands", None)
    if isinstance(commands, CommandRuntime):
        await commands.close()
    _runtime_ctx = None
    _recent.clear()

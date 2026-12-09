"""AWBotHub 原生随机短视频插件。"""
from __future__ import annotations

import math
from uuid import uuid4

from ._video import API_URL, VideoError, api_url, download_video, video_url
from ._command_runtime import CommandTasks

__plugin__ = {
    "id": "xjj", "name": "小姐姐视频", "version": '2.0.3',
    "author": "AWdress", "scope": "user", "plugin_api_version": 2,
    "requirements": [], "render_mode": "schema",
    "description": "发送 /xjj 或 .xjj 获取一条随机短视频。",
    "icon": "https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_media.png",
    "tags": ["随机短视频", "视频发送", "群组娱乐"],
    "config_schema": {
        "command": {
            "type": "string", "default": ".xjj", "label": "触发命令",
            "section": "命令", "order": 10,
        },
        "api_url": {
            "type": "string", "default": "http://api.yujn.cn/api/zzxjj.php", "label": "视频接口地址",
            "description": "支持视频直链、跳转地址或返回视频链接的 JSON 接口。",
            "section": "接口", "order": 20,
        },
        "video_key": {
            "type": "string", "default": "url", "label": "直链字段名",
            "description": "仅用于 JSON 接口，视频直链无需修改。",
            "section": "接口", "order": 21,
        },
        "timeout": {
            "type": "number", "default": 60, "label": "获取视频超时（秒）",
            "description": "包含跳转和下载；视频最大 100 MB。",
            "min": 5, "max": 60, "step": 5, "section": "接口", "order": 22,
        },
    },
    "resources": {"timeout_seconds": 120, "max_concurrency": 4},
    "changelog": (
        "v2.0.1 更换随机视频接口\n"
        "- 默认改用 api.yujn.cn/api/zzxjj.php，自动切换旧默认地址，不再回退旧接口\n"
        "- 支持重定向、直接视频流和 JSON 链接，流式限量下载并拒绝错误页面\n"
        "- 保留触发命令、回复位置和自定义接口，失败或取消时清理临时文件\n\n"
        "v2.0.0 原生 AWBotHub 迁移\n"
        "- 使用平台 HTTP 服务访问接口及下载视频\n"
        "- 使用 Telethon 原生视频发送\n"
        "- 移除旧版兼容运行层和直接 httpx 依赖"
    ),
}

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.2 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")

__plugin__["changelog"] = 'v2.0.3 精简配置说明\n- 清理重复介绍与冗余提示，保留填写要求、权限与风险提醒\n- 配置项、默认值及业务行为保持不变\n\n' + __plugin__["changelog"]


def _matches(text, command):
    bare = str(command or "xjj").lstrip("/.").strip().lower() or "xjj"
    parts = (text or "").split()
    return bool(parts and parts[0].lower() in (f"/{bare}", f".{bare}"))


async def _url(ctx, api, key, timeout):
    """Resolve a JSON endpoint; streaming downloads share its field parser."""
    response = await ctx.http.get(api, timeout=timeout)
    response.raise_for_status()
    return video_url(response.json(), key, api)


def _timeout(value):
    try:
        value = float(value)
        if math.isfinite(value):
            return max(5, min(value, 60))
    except (TypeError, ValueError, OverflowError):
        pass
    return 60


async def setup(ctx):
    commands = CommandTasks(ctx)
    configured = ctx.config.get("api_url")
    selected = api_url(configured)
    if selected != configured:
        update = getattr(ctx, "update_config", None)
        if callable(update):
            update({"api_url": selected})

    @ctx.on_message(pattern=lambda text: _matches(text, ctx.config.get("command", ".xjj")),
                    incoming=False, outgoing=True, interactive=True, priority=100)
    async def send_video(event):
        if not _matches(event.raw_text or "", ctx.config.get("command", ".xjj")):
            return
        if not commands.claim(event, "command:xjj"):
            return
        cfg = dict(ctx.config)
        chat_id, reply_id = event.chat_id, event.reply_to_msg_id
        status = await commands.status(event, "正在获取视频…")
        if status is None:
            return

        async def work():
            path = ctx.data_dir / f"{uuid4().hex}.mp4"
            try:
                await download_video(ctx, cfg.get("api_url"), str(cfg.get("video_key") or "url"),
                                     _timeout(cfg.get("timeout", 60)), path)
                commands.ensure_active()
                await event.client.send_file(chat_id, path, supports_streaming=True, reply_to=reply_id)
                commands.ensure_active()
                try:
                    await status.delete()
                except Exception:
                    ctx.log.debug("[小姐姐视频] 视频已发送，清理命令消息失败")
            except Exception as error:
                ctx.log.warning("[小姐姐视频] 获取或发送失败（%s）", type(error).__name__)
                # VideoError contains only the downloader's fixed, safe hints.
                reason = str(error) if isinstance(error, VideoError) else (
                    "获取视频超时，请稍后重试" if isinstance(error, TimeoutError)
                    else "获取或发送失败，请稍后重试")
                await commands.update(status, reason)
            finally:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass

        await commands.submit("command:xjj", work, status, name="xjj-command")


async def teardown(ctx):
    commands = getattr(ctx, "_media_command_tasks", None)
    if isinstance(commands, CommandTasks):
        await commands.close()
    ctx.log.info("[小姐姐视频] 已停用")

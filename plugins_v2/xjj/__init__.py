"""AWBotHub 原生随机短视频插件。"""
from __future__ import annotations

import math
from uuid import uuid4

from ._video import API_URL, VideoError, api_url, download_video, video_url

__plugin__ = {
    "id": "xjj", "name": "小姐姐视频", "version": "2.0.1",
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
            "description": "默认使用 api.yujn.cn；自动跟随视频跳转，也支持直接视频和 JSON 链接。旧默认接口会自动切换，不再作为备用。",
            "section": "接口", "order": 20,
        },
        "video_key": {
            "type": "string", "default": "url", "label": "直链字段名",
            "description": "仅 JSON 接口需要；默认 url，也会自动识别 data、video、mp4。直接视频无需修改。",
            "section": "接口", "order": 21,
        },
        "timeout": {
            "type": "number", "default": 60, "label": "获取视频超时（秒）",
            "description": "默认 60 秒，包含接口跳转及视频下载；视频最大 100 MB。",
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
    configured = ctx.config.get("api_url")
    selected = api_url(configured)
    if selected != configured:
        update = getattr(ctx, "update_config", None)
        if callable(update):
            update({"api_url": selected})

    @ctx.on_message(incoming=False, outgoing=True)
    async def send_video(event):
        if not _matches(event.raw_text or "", ctx.config.get("command", ".xjj")):
            return
        path = ctx.data_dir / f"{uuid4().hex}.mp4"
        try:
            await event.edit("正在获取视频…")
            await download_video(
                ctx, ctx.config.get("api_url"),
                str(ctx.config.get("video_key") or "url"),
                _timeout(ctx.config.get("timeout", 60)), path,
            )
            await event.client.send_file(
                event.chat_id, path, supports_streaming=True,
                reply_to=event.reply_to_msg_id,
            )
            try:
                await event.delete()
            except Exception:
                ctx.log.debug("[小姐姐视频] 视频已发送，清理命令消息失败")
        except Exception as error:
            ctx.log.warning("[小姐姐视频] 获取或发送失败（%s）", type(error).__name__)
            reason = str(error) if isinstance(error, VideoError) else (
                "获取视频超时，请稍后重试" if isinstance(error, TimeoutError)
                else "获取或发送失败，请稍后重试"
            )
            try:
                await event.edit(reason, parse_mode=None)
            except Exception:
                ctx.log.debug("[小姐姐视频] 无法更新失败提示")
        finally:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


async def teardown(ctx):
    ctx.log.info("[小姐姐视频] 已停用")

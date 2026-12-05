"""AWBotHub 原生举牌图片插件。"""
from __future__ import annotations
from io import BytesIO
import copy
import re
from urllib.parse import urlencode
from ._command_runtime import CommandTasks

__plugin__={"id":"jupai","name":"举牌","version":"2.0.1","author":"AWdress","scope":"user","plugin_api_version":2,"requirements":[],"render_mode":"schema","description":"发送 /jupai 文字（或回复消息）生成举牌图片。","icon":"https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_media.png","tags":["举牌生成","文字图片","群组互动"],"config_schema":{"command":{"type":"string","default":".jupai","label":"触发命令","section":"命令","order":10},"api_url":{"type":"string","default":"https://api.txqq.pro/api/zt.php","label":"举牌接口地址","section":"接口","order":11}},"resources":{"timeout_seconds":30,"max_concurrency":4},"changelog":"v2.0.0 原生 AWBotHub 迁移\n- 使用平台 HTTP 服务下载举牌图片\n- 使用 Telethon 原生文件发送\n- 移除旧版兼容运行层"}

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.1 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")

def _argument(text,command):
    bare=re.escape(str(command or "jupai").lstrip("/.").strip() or "jupai");match=re.match(rf"^[/\.]{{1}}{bare}(?:\s+(.+))?$",text or "",re.I|re.S)
    return None if not match else (match.group(1) or "").strip()

async def setup(ctx):
    commands=CommandTasks(ctx)
    @ctx.on_message(pattern=lambda text:_argument(text,ctx.config.get("command",".jupai")) is not None,
                    incoming=False,outgoing=True,interactive=True,priority=100)
    async def generate(event):
        arg=_argument(event.raw_text or "",ctx.config.get("command",".jupai"))
        if arg is None:return
        if not commands.claim(event,"command:jupai"):return
        if not arg and not event.is_reply:
            await commands.status(event,"请回复一条消息或输入文字\n例如: /jupai 你好");return
        original=copy.copy(getattr(event,"message",event));cfg=dict(ctx.config)
        status=await commands.status(event,"正在生成举牌图片…")
        if status is None:return
        async def work():
            source=await original.get_reply_message();text=(source.raw_text or "").strip() if source else arg
            commands.ensure_active()
            if not text:await commands.update(status,"请回复一条消息或输入文字\n例如: /jupai 你好");return
            url=str(cfg.get("api_url") or "https://api.txqq.pro/api/zt.php");separator="&" if "?" in url else "?"
            response=await ctx.http.get(url+separator+urlencode({"msg":text}),timeout=20);response.raise_for_status()
            commands.ensure_active()
            image=BytesIO(response.content);image.name="jupai.jpg"
            try:await event.client.send_file(event.chat_id,image)
            finally:image.close()
            commands.ensure_active()
            try:await status.delete()
            except Exception:ctx.log.debug("[举牌] 图片已发送，清理命令消息失败")
        await commands.submit("command:jupai",work,status,name="jupai-command")

async def teardown(ctx):
    commands=getattr(ctx,"_media_command_tasks",None)
    if isinstance(commands,CommandTasks):await commands.close()
    ctx.log.info("[举牌] 已停用")

"""AWBotHub 原生消息结构导出插件。"""
from __future__ import annotations
import asyncio
import copy
import re
import time
from datetime import datetime
from ..._command_runtime import CommandTasks

__plugin__={"id":"getmsg","name":"取消息结构","version":"2.0.0","author":"AWdress","scope":"user","plugin_api_version":2,"requirements":[],"render_mode":"schema","description":"回复消息发送 /getmsg，将 Telethon 原始结构导出为文本文件。","icon":"https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_utility.png","tags":["消息提取","结构调试","媒体信息"],"config_schema":{"delete_command":{"type":"boolean","default":True,"label":"删除命令消息","section":"功能开关","order":1},"command":{"type":"string","default":".getmsg","label":"触发命令","section":"命令","order":10}},"changelog":"v2.0.0 原生 AWBotHub 迁移\n- 使用 Telethon 原始消息结构导出\n- 文件仅写入插件数据目录并在发送后清理\n- 移除旧版兼容运行层"}

def _hit(text,command):
    bare=str(command or "getmsg").lstrip("/.").strip().lower() or "getmsg";parts=(text or "").split()
    return bool(parts and parts[0].lower() in (f"/{bare}",f".{bare}"))

async def setup(ctx):
    commands=CommandTasks(ctx)
    @ctx.on_message(pattern=lambda text:_hit(text,ctx.config.get("command",".getmsg")),incoming=False,outgoing=True,interactive=True,priority=100)
    async def export(event):
        if not _hit(event.raw_text or "",ctx.config.get("command",".getmsg")):return
        if not commands.claim(event,"command:getmsg"):return
        original=copy.copy(getattr(event,"message",event))
        has_media=bool(getattr(event,"media",None))
        status=await event.reply("处理中…") if has_media else event
        if not has_media:await status.edit("处理中…")
        async def fail(message):
            if commands.active:await status.edit(message)
        async def work():
            source=await original.get_reply_message()
            if source is None:await fail("请先回复一条要查看结构的消息");return
            slug=re.sub(r"[^\w一-鿿-]","",source.raw_text or "msg")[:12] or "msg"
            # Separate commands may export the same source within one second.
            path=ctx.data_dir/f"{slug}_{datetime.now():%Y%m%d%H%M%S}_{time.monotonic_ns()}.txt"
            try:
                path.write_text(repr(source),encoding="utf-8")
                await event.client.send_file("me",path,caption="【取消息结构】Telethon 原始结构")
                await fail("已导出消息结构到收藏夹 ✓")
                if ctx.config.get("delete_command",True):
                    async def cleanup():
                        await asyncio.sleep(3)
                        if not commands.active:return
                        try:await status.delete()
                        except Exception:pass
                    try:ctx.create_task(cleanup(),name="getmsg-cleanup")
                    except Exception as error:ctx.log.debug("[取消息结构] 自动清理未安排：%s",type(error).__name__)
            finally:
                try:path.unlink(missing_ok=True)
                except Exception:pass
        await commands.submit("command:getmsg",work,name="getmsg-command",on_failure=fail)

async def teardown(ctx):ctx.log.info("[取消息结构] 已停用")

"""AWBotHub 原生查 ID 插件。"""
from __future__ import annotations
import asyncio
import time

__plugin__ = {"id":"id","name":"查ID","version":"2.0.0","author":"AWdress","scope":"user","plugin_api_version":2,"requirements":[],"render_mode":"schema","description":"发送 /id 或 .id（可回复某条消息）查询群组ID、用户ID、用户名。","icon":"https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_utility.png","tags":["身份查询","用户信息","Telegram账号"],"config_schema":{"delete_command":{"type":"boolean","default":True,"label":"删除命令消息","section":"功能开关","order":1},"command":{"type":"string","default":".id","label":"触发命令","section":"命令","order":10},"auto_delete":{"type":"number","default":20,"label":"结果自动删除(秒)","min":0,"max":120,"step":5,"section":"自动清理","order":11}},"changelog":"v2.0.0 原生 AWBotHub 迁移\n- 移除旧版兼容运行层\n- 使用 Telethon 原生回复消息与实体接口\n- 自动删除任务纳入平台生命周期管理"}

def _commands(value):
    bare=str(value or "id").lstrip("/.").strip() or "id"
    return f"/{bare}".lower(),f".{bare}".lower()

def _format(chat_id,sender):
    user_id=getattr(sender,"id",None)
    if user_id:
        username=getattr(sender,"username",None)
        name=f"@{username}" if username else getattr(sender,"first_name",None)
        return f"**用户信息查询**\n\n群组ID: `{chat_id}`\n用户ID: `{user_id}`\n用户名: {name or '-'}\n\n点击ID数字即可复制"
    signature=getattr(sender,"author_signature",None)
    return f"**群组信息**\n\n群组ID: `{chat_id}`"+(f"\n作者签名: {signature}" if signature else "")+"\n\n点击ID数字即可复制"

async def setup(ctx):
    @ctx.on_message(incoming=False,outgoing=True)
    async def query_id(event):
        text=(event.raw_text or "").strip()
        if not text or text.split(maxsplit=1)[0].lower() not in _commands(ctx.config.get("command",".id")): return
        started=phase_started=time.perf_counter()
        phase="读取原消息"
        stages={}
        outcome="未完成"
        try:
            target=await event.get_reply_message() or event
            stages[phase]=time.perf_counter()-phase_started
            phase="读取身份";phase_started=time.perf_counter()
            sender=await target.get_sender()
            stages[phase]=time.perf_counter()-phase_started
            phase="发送结果";phase_started=time.perf_counter()
            result=await event.reply(_format(int(event.chat_id),sender))
            stages[phase]=time.perf_counter()-phase_started
            outcome="已发出"
        except asyncio.CancelledError:
            outcome="取消"
            raise
        finally:
            if phase not in stages:stages[phase]=time.perf_counter()-phase_started
            try:
                ctx.log.info(
                    "[Telegram 助手][命令耗时] 查ID 插件内至结果=%.0fms，"
                    "读取原消息=%.0fms，读取身份=%.0fms，发送结果=%.0fms，"
                    "结果=%s（不含进入插件前等待；实体查询可能命中缓存）",
                    (time.perf_counter()-started)*1000,stages.get("读取原消息",0)*1000,
                    stages.get("读取身份",0)*1000,stages.get("发送结果",0)*1000,outcome,
                )
            except Exception:pass
        delay=max(0,int(ctx.config.get("auto_delete",20) or 0))
        if delay:
            async def remove_later():
                await asyncio.sleep(delay)
                try: await result.delete()
                except Exception: pass
            ctx.create_task(remove_later(),name="id-auto-delete")
        if ctx.config.get("delete_command",True):
            try: await event.delete()
            except Exception: pass

async def teardown(ctx): ctx.log.info("[查ID] 已停用")

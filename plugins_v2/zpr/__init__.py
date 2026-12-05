"""AWBotHub 原生二次元图片插件。"""
from __future__ import annotations
import re
from uuid import uuid4
from ._command_runtime import CommandTasks

__plugin__={"id":"zpr","name":"P站图片","version":"2.0.1","author":"AWdress","scope":"user","plugin_api_version":2,"requirements":[],"render_mode":"schema","description":"发送 /zpr [关键词] [数量] [r18] 获取二次元图片；/zp 同时发送原图文件。","icon":"https://raw.githubusercontent.com/AWdress/AWBotHub-Plugins/main/plugins_v2/_assets/icons/family_media.png","tags":["二次元图片","Pixiv图片","原图下载"],"config_schema":{"allow_r18":{"type":"boolean","default":False,"label":"允许 R18","section":"功能开关","order":1},"spoiler":{"type":"boolean","default":True,"label":"图片加遮罩","section":"功能开关","order":2},"default_num":{"type":"number","default":3,"label":"默认数量","min":1,"max":10,"step":1,"section":"数量限制","order":10},"max_num":{"type":"number","default":6,"label":"最大数量","min":1,"max":20,"step":1,"section":"数量限制","order":11}},"resources":{"timeout_seconds":180,"max_concurrency":3},"changelog":"v2.0.0 原生 AWBotHub 迁移\n- 使用平台 HTTP 服务访问图片接口和下载资源\n- 使用 Telethon 原生图片、遮罩及文件发送\n- 修正插件市场功能标签并移除旧版兼容层"}

__plugin__["min_platform_version"] = "2.0.4.3"
__plugin__["changelog"] = "v2.0.1 人形命令优先响应\n- 精确筛选本人命令，优先反馈后交由平台受控后台执行耗时业务\n- 保留原有权限、参数、限流、顺序与附件；停用取消任务并防重复执行\n- 需要 AWBotHub 2.0.4.3 或更新版本，旧平台请先升级\n\n" + __plugin__.get("changelog", "")
_API="https://api.lolicon.app/setu/v2";_HEADERS={"User-Agent":"Mozilla/5.0 AWBotHub/2"}
def _command(text):
    match=re.match(r"^[/\.](zp[r]?)(?:\s|$)",text or "",re.I);return None if not match else match.group(1).lower()=="zp"
def _args(text):
    parts=(text or "").split()[1:];tag=parts[0] if parts else "";number=int(parts[1]) if len(parts)>1 and parts[1].isdigit() else None;r18=int(parts[2]) if len(parts)>2 and parts[2].isdigit() and int(parts[2])<=2 else 0;return tag,number,r18
async def _fetch(ctx,r18,num,size,tag):
    response=await ctx.http.get(_API,params={"num":num,"r18":r18,"size":size,"tag":tag},headers=_HEADERS,timeout=15);response.raise_for_status();data=response.json().get("data",[]);paths=[]
    path=None
    try:
        for index,item in enumerate(data):
            url=str(item.get("urls",{}).get(size,"")).replace("i.pixiv.re","i.pixiv.re")
            if not url:continue
            path=ctx.data_dir/f"zpr_{uuid4().hex}_{item.get('pid',index)}.jpg"
            try:await ctx.http.download(url,path);paths.append(path)
            except Exception as error:
                ctx.log.warning("[P站图片] 下载失败: %s",type(error).__name__)
                try:path.unlink(missing_ok=True)
                except OSError:pass
            path=None
        return paths
    except BaseException:
        # Include the in-flight partial file when cancellation interrupts download.
        for pending in paths+([path] if path is not None else []):
            try:pending.unlink(missing_ok=True)
            except OSError:pass
        raise
async def setup(ctx):
    commands=CommandTasks(ctx)
    @ctx.on_message(pattern=lambda text:_command(text) is not None,
                    incoming=False,outgoing=True,interactive=True,priority=100)
    async def pictures(event):
        as_file=_command(event.raw_text or "")
        if as_file is None:return
        if not commands.claim(event,"command:zpr"):return
        cfg=dict(ctx.config);chat_id,reply_id=event.chat_id,event.reply_to_msg_id
        try:
            tag,number,r18=_args(event.raw_text or "");maximum=max(1,min(int(cfg.get("max_num",6) or 6),20));num=max(1,min(number or int(cfg.get("default_num",3) or 3),maximum))
        except (TypeError,ValueError):
            await commands.status(event,"图片数量配置无效，请检查设置");return
        if not cfg.get("allow_r18",False):r18=0
        status=await commands.status(event,"正在获取图片…")
        if status is None:return
        async def work():
            paths=[]
            try:
                paths=await _fetch(ctx,r18,num,"original" if as_file else "regular",tag)
                commands.ensure_active()
                if not paths:await commands.update(status,"出错了，没有纸片人看了。");return
                for path in paths:
                    commands.ensure_active()
                    await event.client.send_file(chat_id,path,reply_to=reply_id,spoiler=bool(cfg.get("spoiler",True)))
                if as_file:
                    for path in paths:
                        commands.ensure_active()
                        await event.client.send_file(chat_id,path,reply_to=reply_id,force_document=True)
                commands.ensure_active()
                try:await status.delete()
                except Exception:ctx.log.debug("[P站图片] 图片已发送，清理命令消息失败")
            finally:
                for path in paths:
                    try:path.unlink(missing_ok=True)
                    except OSError:pass
        await commands.submit("command:zpr",work,status,name="zpr-command")
async def teardown(ctx):
    commands=getattr(ctx,"_media_command_tasks",None)
    if isinstance(commands,CommandTasks):await commands.close()
    ctx.log.info("[P站图片] 已停用")

"""Priority command lifecycle; standalone copy so the plugin installs independently."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
import inspect
import time


def failure_text(error):
    names = {cls.__name__ for cls in type(error).__mro__}
    if "LicenseRequiredError" in names:
        return "系统授权当前不可用，请检查系统授权"
    if names & {"PluginBusyError", "PluginQueueTimeout"}:
        return "当前任务较多或等待超时，请稍后重试"
    if isinstance(error, TimeoutError):
        return "处理超时，请稍后重试；未自动重发"
    if isinstance(error, RuntimeError):
        return "任务未能继续，后台名额可能已满或功能暂不可用，请稍后重试"
    return "处理失败，请检查网络或配置后重试；未自动重发"


class CommandTasks:
    def __new__(cls, ctx):
        previous = getattr(ctx, "_media_command_tasks", None)
        if isinstance(previous, cls) and getattr(previous, "_initialized", False) and previous.active:
            return previous
        instance = super().__new__(cls)
        ctx._media_command_tasks = instance
        return instance

    def __init__(self, ctx):
        if getattr(self, "_initialized", False):
            return
        try:
            parameters = inspect.signature(ctx.on_message).parameters.values()
        except (TypeError, ValueError) as error:
            raise RuntimeError("无法确认命令优先级接口，请先升级 AWBotHub 平台") from error
        if not any(p.name == "priority" or p.kind == inspect.Parameter.VAR_KEYWORD for p in parameters):
            raise RuntimeError("请先升级 AWBotHub 平台：当前版本不支持 priority 命令优先级")
        if not callable(getattr(ctx, "execute", None)) or not callable(getattr(ctx, "create_task", None)):
            raise RuntimeError("请先升级 AWBotHub 平台：缺少受控命令执行接口")
        self.ctx, self._closed, self._initialized = ctx, False, True
        self.tasks, self.seen = set(), OrderedDict()
        ctx.add_cleanup(self.close)

    @property
    def active(self):
        return not self._closed and not getattr(self.ctx, "_closed", False)

    def ensure_active(self):
        if not self.active:
            raise asyncio.CancelledError

    def claim(self, event, operation):
        if not self.active:
            return False
        now = time.monotonic()
        while self.seen and next(iter(self.seen.values())) < now - 300:
            self.seen.popitem(last=False)
        message = getattr(event, "message", event)
        key = (id(event.client), event.chat_id, getattr(message, "id", None) or id(message), operation)
        if key in self.seen:
            return False
        if len(self.seen) >= 2048:
            self.seen.popitem(last=False)
        self.seen[key] = now
        return True

    async def status(self, event, text):
        try:
            self.ensure_active()
            original = getattr(event, "message", event)
            has_media = bool(getattr(original, "media", None) or getattr(original, "photo", None)
                             or getattr(original, "document", None))
            if has_media:
                status = await event.reply(text)
                if status is None:
                    raise RuntimeError("首次状态未返回消息")
                return status
            await event.edit(text)
            return event
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.ctx.log.warning("首次状态未确认，未启动任务或补发（%s）", type(error).__name__)
            return None

    async def update(self, status, text):
        self.ensure_active()
        try:
            await status.edit(text, parse_mode=None)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.ctx.log.warning("命令状态未送达，未自动重发（%s）", type(error).__name__)

    def schedule(self, coroutine, *, name):
        try:
            self.ensure_active()
            task = self.ctx.create_task(coroutine, name=name)
        except BaseException:
            coroutine.close()
            raise
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    async def submit(self, operation, callback, status, *, name):
        async def run():
            try:
                self.ensure_active()
                return await self.ctx.execute(operation, callback)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                self.ctx.log.warning("命令后台执行未完成（%s）", type(error).__name__)
                await self.update(status, failure_text(error))

        work = run()
        try:
            self.schedule(work, name=name)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            await self.update(status, failure_text(error))
            return False
        return True

    async def close(self):
        self._closed = True
        self.seen.clear()
        current = asyncio.current_task()
        tasks = [task for task in self.tasks if task is not current and not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self.tasks.clear()

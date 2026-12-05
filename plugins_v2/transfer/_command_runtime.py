"""Bounded command admission; all long work remains owned by the platform."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
import inspect
import time


def require_priority(ctx) -> None:
    """Do not silently run priority commands against the old event API."""
    try:
        parameters = inspect.signature(ctx.on_message).parameters.values()
    except (TypeError, ValueError) as exc:
        raise RuntimeError("无法确认命令优先级接口，请先升级 AWBotHub 平台") from exc
    if not any(p.name == "priority" or p.kind == inspect.Parameter.VAR_KEYWORD for p in parameters):
        raise RuntimeError("请先升级 AWBotHub 平台：当前版本不支持 priority 命令优先级")
    if not callable(getattr(ctx, "execute", None)) or not callable(getattr(ctx, "create_task", None)):
        raise RuntimeError("请先升级 AWBotHub 平台：缺少受控命令执行接口")


def failure_text(error: Exception) -> str:
    # Never interpolate upstream errors: URLs and credentials may be present.
    names = {cls.__name__ for cls in type(error).__mro__}
    if "LicenseRequiredError" in names:
        return "授权已失效，未能继续处理，请联系管理员"
    if names & {"PluginBusyError", "PluginQueueTimeout"}:
        return "当前任务较多或等待超时，请稍后重试"
    if isinstance(error, TimeoutError):
        return "处理超时，请稍后重试"
    if isinstance(error, RuntimeError):
        return "任务未能继续，后台名额可能已满或功能暂不可用，请稍后重试"
    return "处理失败，请稍后重试"


class CommandTasks:
    def __new__(cls, ctx):
        # Share deduplication within this plugin context's lifecycle.
        owner = getattr(ctx, "_ctx", ctx)
        existing = getattr(owner, "_priority_command_tasks", None)
        if isinstance(existing, cls) and existing.active:
            return existing
        instance = super().__new__(cls)
        owner._priority_command_tasks = instance
        return instance

    def __init__(self, ctx):
        if getattr(self, "active", False):
            return
        require_priority(ctx)
        self.ctx = ctx
        self._active = True
        self.tasks = set()
        self._seen = OrderedDict()
        ctx.add_cleanup(self.close)

    @property
    def active(self):
        owner = getattr(self.ctx, "_ctx", self.ctx) if hasattr(self, "ctx") else None
        return getattr(self, "_active", False) and not getattr(owner, "_closed", False)

    def claim(self, event, operation: str) -> bool:
        """Suppress duplicate delivery in bounded memory; never query storage."""
        if not self.active:
            return False
        now = time.monotonic()
        while self._seen and now - next(iter(self._seen.values())) > 300:
            self._seen.popitem(last=False)
        message = getattr(event, "message", None)
        message_id = getattr(event, "id", None) or getattr(message, "id", None) or id(event)
        key = (id(getattr(event, "client", None)), getattr(event, "chat_id", None), message_id, operation)
        if key in self._seen:
            return False
        while len(self._seen) >= 2048:
            self._seen.popitem(last=False)
        self._seen[key] = now
        return True

    async def _failure(self, callback, error):
        if not self.active:
            return
        try:
            await callback(failure_text(error))
        except asyncio.CancelledError:
            raise
        except Exception as feedback_error:
            self.ctx.log.warning("命令失败状态未送达（%s），未自动重发", type(feedback_error).__name__)

    async def submit(self, operation, callback, *, name, on_failure) -> bool:
        if not self.active:
            return False

        async def run():
            try:
                # Rechecks authorization before admission and before the actual
                # callback, with the original Governor queue and timeout policy.
                return await self.ctx.execute(operation, callback)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                self.ctx.log.warning("命令后台执行未完成（%s）", type(error).__name__)
                await self._failure(on_failure, error)

        work = run()
        try:
            task = self.ctx.create_task(work, name=name)
        except asyncio.CancelledError:
            work.close()
            raise
        except Exception as error:
            work.close()
            await self._failure(on_failure, error)
            return False
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return True

    def close(self):
        self._active = False
        self._seen.clear()
        # The platform also tracks and awaits these tasks on context close.
        for task in tuple(self.tasks):
            if not task.done():
                task.cancel()

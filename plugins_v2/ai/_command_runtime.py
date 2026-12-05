"""Small, in-memory command admission; heavy work always uses platform governance."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
import time


def failure_text(exc):
    """Never expose arbitrary upstream exception strings or credentials in chats."""
    kind = type(exc).__name__
    if kind == "LicenseRequiredError":
        return "系统授权当前不可用，本次任务未完成，请检查系统授权"
    if kind in {"PluginBusyError", "PluginQueueTimeout"}:
        return "AI 任务较多，暂时无法处理，请稍后重试"
    if isinstance(exc, TimeoutError):
        return "AI 任务等待或处理超时，请稍后重试；未自动重发"
    # create_task has a documented synchronous capacity refusal (RuntimeError).
    if isinstance(exc, RuntimeError) and "后台任务已达到上限" in str(exc):
        return "AI 后台任务已满，请稍后重试"
    return "AI 任务未完成，请检查模型配置或网络后重试；未自动重发"


class CommandRuntime:
    def __init__(self, ctx):
        if not callable(getattr(ctx, "execute", None)):
            raise RuntimeError("AI 命令需要支持 priority 和受控后台任务的新版 AWBotHub，请先升级平台")
        self.ctx = ctx
        self.closed = False
        self.tasks = set()
        self.seen = OrderedDict()
        ctx.add_cleanup(self.close)

    def claim(self, event):
        """No IO/lock: one event-loop turn atomically claims one account/chat/message."""
        if self.closed or getattr(self.ctx, "_closed", False):
            return False
        now = time.monotonic()
        while self.seen and next(iter(self.seen.values())) < now - 300:
            self.seen.popitem(last=False)
        message = event.message
        key = (id(event.client), event.chat_id, getattr(message, "id", None) or id(message))
        if key in self.seen:
            return False
        if len(self.seen) >= 2048:
            self.seen.popitem(last=False)
        self.seen[key] = now
        return True

    def ensure_open(self):
        if self.closed or getattr(self.ctx, "_closed", False):
            raise asyncio.CancelledError

    async def update_failure(self, status, text, timing):
        self.ensure_open()
        timing.error()
        try:
            await timing.wait("status", status.edit(text, parse_mode=None))
        except asyncio.CancelledError:
            raise
        except Exception:
            # A failed/ambiguous Telegram write must not cause another send.
            pass
        else:
            self.cleanup_later(status)

    def cleanup_later(self, message, seconds=60):
        if self.closed or getattr(self.ctx, "_closed", False):
            return
        async def delete_later():
            await asyncio.sleep(seconds)
            self.ensure_open()
            try:
                await message.delete()
            except asyncio.CancelledError:
                raise
            except Exception:
                pass

        coro = delete_later()
        try:
            self.ctx.create_task(coro, name="ai-auto-delete")
        except Exception:
            coro.close()
            # A result already delivered is still successful when cleanup has no slot.
            self.ctx.log.debug("[AI] 自动清理任务暂时无法安排")

    async def submit(self, operation, callback, status, timing, *, name):
        async def run():
            try:
                self.ensure_open()
                timing.admission_started()

                async def admitted():
                    timing.admission_finished()
                    self.ensure_open()
                    return await callback()

                await self.ctx.execute(operation, admitted)
            except asyncio.CancelledError:
                timing.outcome = "cancel"
                raise
            except Exception as exc:
                self.ctx.log.warning("[AI] 命令未完成（未自动重发）: %s", type(exc).__name__)
                try:
                    await self.update_failure(status, failure_text(exc), timing)
                except asyncio.CancelledError:
                    timing.outcome = "cancel"
                    raise
            finally:
                timing.admission_finished()
                timing.finish()

        work = run()
        try:
            task = self.ctx.create_task(work, name=name)
        except asyncio.CancelledError:
            work.close()
            timing.outcome = "cancel"
            timing.finish()
            raise
        except Exception as exc:
            work.close()
            try:
                await self.update_failure(status, failure_text(exc), timing)
            finally:
                timing.finish()
            return
        self.tasks.add(task)

        def completed(done):
            self.tasks.discard(done)
            if done.cancelled():  # Also covers cancellation before the coroutine first runs.
                timing.outcome = "cancel"
                timing.finish()

        task.add_done_callback(completed)

    async def close(self):
        self.closed = True
        self.seen.clear()
        tasks = [task for task in self.tasks if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self.tasks.clear()

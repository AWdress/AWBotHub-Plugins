"""只在明确的外部写操作结束后上报；查询和 Telegram 投递不经此模块。"""
from __future__ import annotations

import asyncio
import contextvars
import functools
import inspect

_current = contextvars.ContextVar("external_business_activity", default=None)


def attempted(*, confirmed=False):
    """紧邻实际提交调用，准备、登录、验证码读取阶段不要调用。"""
    state = _current.get()
    if state is not None:
        state["attempted"] = True
        state["confirmed"] = state["confirmed"] or confirmed


def _reporter(args, kwargs, ctx):
    if ctx is None:
        ctx = kwargs.get("activity_ctx")
    if ctx is not None:
        return getattr(ctx, "record_activity", None)
    if callable(kwargs.get("activity")):
        return kwargs["activity"]
    for value in args[:1]:
        if isinstance(value, dict):
            return value.get("_activity")
        direct = getattr(value, "record_activity", None)
        if callable(direct):
            return direct
        config = getattr(value, "config", None)
        if isinstance(config, dict) and callable(config.get("_activity")):
            return config["_activity"]
        owner = getattr(value, "ctx", None) or getattr(value, "_ctx", None)
        if owner is not None:
            return getattr(owner, "record_activity", None)
    return None


def _success(result):
    if isinstance(result, dict):
        if "ok" in result:
            return result["ok"] is True
        return result.get("status") == "success"
    if isinstance(result, tuple):
        return bool(result and result[0] is True)
    return result is None or result is True


def _skip(result):
    return isinstance(result, dict) and (
        any(result.get(key) is True for key in ("already", "skipped", "duplicate"))
        or result.get("status") in ("already", "skipped"))


def tracked(function=None, *, ctx=None, success=None, skip=None):
    """每个独立操作一次；嵌套写入与回读核验合并，失败不改原有返回或异常。"""
    if function is None:
        return lambda fn: tracked(fn, ctx=ctx, success=success, skip=skip)
    evaluate, ignored = success or _success, skip or _skip

    def begin(args, kwargs):
        reporter = _reporter(args, kwargs, ctx)
        parent = _current.get()
        if parent is not None and parent["reporter"] == reporter:
            return parent, None
        state = {"reporter": reporter, "attempted": False, "confirmed": False}
        return state, _current.set(state)

    def finish(state, token, result, completed, cancelled):
        if token is None:
            return
        try:
            already_after_submit = (completed and state["confirmed"] and isinstance(result, dict)
                                    and (result.get("already") is True or result.get("status") == "already"))
            if (state["attempted"] and not cancelled
                    and not (completed and ignored(result) and not already_after_submit)
                    and callable(state["reporter"])):
                state["reporter"](success=bool(completed and (evaluate(result) or already_after_submit)))
        finally:
            _current.reset(token)

    if inspect.iscoroutinefunction(function):
        @functools.wraps(function)
        async def asynchronous(*args, **kwargs):
            state, token = begin(args, kwargs)
            result, completed, cancelled = None, False, False
            try:
                result = await function(*args, **kwargs)
                completed = True
                return result
            except asyncio.CancelledError:
                cancelled = True
                raise
            finally:
                finish(state, token, result, completed, cancelled)
        return asynchronous

    @functools.wraps(function)
    def synchronous(*args, **kwargs):
        state, token = begin(args, kwargs)
        result, completed, cancelled = None, False, False
        try:
            result = function(*args, **kwargs)
            completed = True
            return result
        except BaseException as error:
            cancelled = not isinstance(error, Exception)
            raise
        finally:
            finish(state, token, result, completed, cancelled)
    return synchronous


async def operation(ctx, callback, *, success=None, skip=None):
    """统计未被平台 Telegram 投递钩子覆盖的一次原生调用。"""
    @tracked(ctx=ctx, success=success, skip=skip)
    async def run():
        attempted()
        return await callback()
    return await run()

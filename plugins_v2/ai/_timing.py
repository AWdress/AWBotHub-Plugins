"""Content-free command timings, local to one handler invocation."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
from functools import wraps
import time


_current = ContextVar("ai_command_timing", default=None)
_STAGES = ("reply", "status", "reference", "model", "send")


class CommandTiming:
    def __init__(self, log, operation, *, clock=None):
        self._log = log
        self._operation = operation
        self._clock = clock or time.perf_counter
        self._entered = self._clock()
        self._matched = None
        self._first_result = None
        self._first_feedback = None
        self._admission_started = None
        self._finished = False
        self._branch = "plain"
        self._durations = {}
        self.outcome = "ok"

    def matched(self, branch):
        self._matched = self._clock()
        self._branch = branch

    def error(self):
        self.outcome = "error"

    def first_result(self):
        if self._first_result is None:
            self._first_result = self._clock()

    def first_feedback(self):
        if self._first_feedback is None:
            self._first_feedback = self._clock()

    def admission_started(self):
        self._admission_started = self._clock()

    def admission_finished(self):
        if self._admission_started is not None:
            self._durations["admission"] = self._clock() - self._admission_started
            self._admission_started = None

    async def wait(self, stage, awaitable):
        started = self._clock()
        try:
            return await awaitable
        finally:
            self._durations[stage] = self._durations.get(stage, 0) + self._clock() - started

    def finish(self):
        if self._matched is None or self._finished:
            return
        self._finished = True
        # Diagnostics must never turn an otherwise successful command into a failure.
        try:
            def ms(value):
                return "-" if value is None else f"{max(0, value) * 1000:.1f}"

            self._log.info(
                "[AI] 插件内耗时(不含进入插件前等待) command=%s branch=%s recognize_ms=%s reply_ms=%s "
                "status_rpc_ms=%s reference_ms=%s model_ms(含服务排队/上游)=%s "
                "send_ms(图片含上传)=%s matched_to_first_result_ms=%s matched_execution_ms=%s outcome=%s "
                "matched_to_first_feedback_ms=%s admission_ms=%s",
                self._operation, self._branch, ms(self._matched - self._entered),
                *(ms(self._durations.get(stage)) for stage in _STAGES),
                ms(None if self._first_result is None else self._first_result - self._matched),
                ms(self._clock() - self._matched), self.outcome,
                ms(None if self._first_feedback is None else self._first_feedback - self._matched),
                ms(self._durations.get("admission")),
            )
        except Exception:
            pass


def current_timing():
    return _current.get()


def timed_command(log, operation, *, clock=None):
    def decorate(handler):
        @wraps(handler)
        async def wrapped(*args, **kwargs):
            timing = CommandTiming(log, operation, clock=clock)
            token = _current.set(timing)
            try:
                return await handler(*args, **kwargs)
            except asyncio.CancelledError:
                timing.outcome = "cancel"
                raise
            except Exception:
                timing.error()
                raise
            finally:
                try:
                    timing.finish()
                finally:
                    _current.reset(token)
        return wrapped
    return decorate

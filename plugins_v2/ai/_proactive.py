"""Wait for the next configured reply deadline, not a one-minute heartbeat."""
from __future__ import annotations

import asyncio
import math
import time


async def wait_and_reply(ctx, state, save_next, callback, *, active, gap):
    def remember(deadline):
        # Keep the in-memory deadline even if authorization or a full task
        # budget prevents persistence. Never retry an ambiguous send sooner.
        state["proactive_next_ts"] = deadline
        try:
            save_next(deadline)
        except Exception as exc:
            ctx.log.warning("[AI] 下次搭话时间尚未保存：%s", type(exc).__name__)

    while active():
        now = time.time()
        deadline = state.get("proactive_next_ts")
        if not isinstance(deadline, (int, float)) or not math.isfinite(deadline) or deadline <= 0:
            deadline = now + gap()
            remember(deadline)
        await asyncio.sleep(max(0, deadline - now))
        if not active():
            return
        if time.time() < deadline:
            continue  # A backwards wall-clock adjustment must not send early.
        try:
            await ctx.execute("proactive_reply", callback)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            ctx.log.warning("[AI] 主动搭话未完成：%s", type(exc).__name__)
        # Admission denial or missing clients must not turn an expired deadline
        # into a busy loop. A failed/unknown send is never automatically replayed.
        if state.get("proactive_next_ts", 0) <= time.time():
            remember(time.time() + gap())

"""仪表盘只读统计；不调用抢包、OCR 或 Telegram。"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone


def register_dashboard(ctx):
    if not hasattr(ctx, "dashboard"):
        return

    @ctx.dashboard.register("overview", title="癫影红包记录", refresh_interval=120)
    async def overview():
        raw = await ctx.storage.get("snatch_history", [])
        invalid = False
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except (ValueError, TypeError):
                raw, invalid = [], True
        if not isinstance(raw, list):
            raw, invalid = [], True
        rows = [row for row in raw[-100:] if isinstance(row, dict)]
        last = "尚无记录"
        if rows:
            try:
                stamp = rows[-1].get("ts")
                if type(stamp) in (int, float) and stamp > 0:
                    last = datetime.fromtimestamp(stamp, timezone(timedelta(hours=8))).strftime("%m-%d %H:%M")
            except (ValueError, OverflowError, OSError):
                pass
        return {
            "metrics": [
                {"label": "抢到", "value": sum(row.get("ok") is True for row in rows), "unit": "次", "tone": "success"},
                {"label": "踩雷", "value": sum(row.get("mine") is True for row in rows), "unit": "次", "tone": "warning"},
                {"label": "未抢到", "value": sum(row.get("ok") is False and not row.get("mine") for row in rows), "unit": "次"},
            ],
            "rows": [{"label": "最近记录（北京时间）", "value": last}],
            "message": "记录格式异常，请查看插件日志。" if invalid else "统计当前实例保留的最近 100 条红包回执，不展示群组、口令或消息内容。",
        }


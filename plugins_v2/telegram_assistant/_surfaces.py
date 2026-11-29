"""Optional host surfaces. Callbacks only project this instance's saved business data."""
from __future__ import annotations

import json
import math
import re


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and 0 <= result <= 1e100 else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def records(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return []
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def timestamp(value):
    # Only dates/times, never exception text, user messages, or arbitrary saved strings.
    value = str(value or "")
    return value[:40] if re.fullmatch(r"[0-9T: .+Z/-]{4,40}", value) else "尚未运行"


def register(ctx, callback, *, title, page=False):
    dashboard = getattr(getattr(ctx, "dashboard", None), "register", None)
    if callable(dashboard):
        dashboard("overview", callback, title=title, description="当前插件实例的只读业务统计",
                  default_size={"w": 4, "h": 7}, min_size={"w": 3, "h": 5},
                  refresh_interval=120)
    pages = getattr(getattr(ctx, "pages", None), "register", None)
    if page and callable(pages):
        pages("overview", title=title, component="./Overview", icon="layout-dashboard",
              description="查看业务记录并执行管理操作", order=0)


"""Local session eligibility only. The forum must confirm the actual login."""

import json
import math
import os
import tempfile
import time
from urllib.parse import urlsplit


def write_state(path, state):
    """先完整写入同目录的临时文件，避免核验线程读取半份会话。"""
    if not isinstance(state, dict) or not isinstance(state.get("cookies"), list):
        raise ValueError("invalid storage_state")
    if not state["cookies"] or not all(isinstance(row, dict) and row.get("name")
                                       and isinstance(row.get("value"), str) for row in state["cookies"]):
        raise ValueError("invalid cookies")
    stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path),
                                         delete=False)
    try:
        with stream:
            json.dump(state, stream, ensure_ascii=False, indent=2)
        os.replace(stream.name, path)
    except BaseException:
        os.unlink(stream.name)
        raise


def session_status(path, base_url):
    if not os.path.isfile(path):
        return {"exists": False, "valid": False, "message": "未导入登录状态"}
    try:
        now = time.time()
        days = max(0, now - os.path.getmtime(path)) / 86400
        host = (urlsplit(base_url).hostname or "").lower()
        with open(path, encoding="utf-8-sig") as stream:
            cookies = json.load(stream)["cookies"]
        if not isinstance(cookies, list) or not all(isinstance(c, dict) for c in cookies):
            raise ValueError
        auth = [c for c in cookies if str(c.get("name", "")).endswith("_auth")]
        # Session-only cookies have no server expiry. Retain the previous local
        # age limit for them and for legacy exports without a Discuz auth key.
        valid = bool(cookies) and not auth and days <= 7
        for item in auth:
            domain = str(item.get("domain", "")).lstrip(".").lower()
            if not host or host != domain or not item.get("value"):
                continue
            expiry = float(item.get("expires", -1))
            if math.isfinite(expiry) and (expiry > now or (expiry == -1 and days <= 7)):
                valid = True
                break
        return {
            "exists": True, "valid": valid, "age_days": round(days, 1),
            "cookie_count": len(cookies),
            "message": "已保存，运行时由官网核验" if valid else "会话已过期或与站点不匹配",
        }
    except (OSError, TypeError, ValueError, KeyError, OverflowError):
        return {"exists": True, "valid": False, "message": "登录状态文件无法读取"}

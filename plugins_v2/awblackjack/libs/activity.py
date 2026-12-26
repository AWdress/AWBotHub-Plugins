"""工作进程只输出无凭据的业务结果事件，由父进程统一上报。"""
from __future__ import annotations
import itertools
import json

_sequence = itertools.count(1)
PREFIX = "AWB_ACTIVITY_V1 "


def report(success):
    print(PREFIX + json.dumps({"seq": next(_sequence), "success": bool(success)}, separators=(",", ":")), flush=True)

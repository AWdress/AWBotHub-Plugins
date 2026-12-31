"""Per Telegram account, bounded local history. No message bodies or attachment data."""
import copy
import time
import uuid
from datetime import datetime, timedelta, timezone

from .rules import Detector

CST = timezone(timedelta(hours=8))


def day(offset=0):
    return (datetime.now(CST).date() + timedelta(days=offset)).isoformat()


def trim(mapping, limit):
    while len(mapping) > limit:
        del mapping[next(iter(mapping))]


def display(user):
    parts = [getattr(user, key, None) or "" for key in ("first_name", "last_name")]
    return " ".join(" ".join(parts).split())[:60] or str(user.id)


class Account:
    def __init__(self, ctx, uid, cfg):
        self.ctx = ctx
        self.uid = uid
        self.cfg = cfg
        self.key = f"private_guard:{uid}"
        self.detector = Detector(cfg)
        self.pause_until = 0
        self.version = 0
        self.data = {}
        self.trusted = {}
        self.recent = {}
        self.prompts = []

    async def load(self):
        data = await self.ctx.storage.get(self.key, {})
        if not isinstance(data, dict):
            raise ValueError("私聊防护数据格式错误")
        for key in ("allow", "blocked", "pending", "auto", "days", "cooldown", "handled"):
            data.setdefault(key, {})
        data.setdefault("records", [])
        data.setdefault("total", 0)
        self.data = data
        self.prune()

    def prune(self):
        data = self.data
        cutoff = time.time() - self.cfg["retention"] * 86400
        data["records"] = [r for r in data["records"] if r["at"] >= cutoff][-2000:]
        for key in list(data["days"]):
            if key < day(-1):
                del data["days"][key]
        for pid, row in list(data["allow"].items()):
            if row["until"] and row["until"] <= time.time():
                del data["allow"][pid]
        for pid, until in list(data["cooldown"].items()):
            if until <= time.time():
                del data["cooldown"][pid]
        trim(data["handled"], 2048)
        trim(data["auto"], 4096)

    async def save(self):
        # 同一账号的消息串行。管理接口也可能更新名单；若写入期间有更新，确保最后写入最新快照。
        self.prune()
        self.version += 1
        while True:
            version = self.version
            await self.ctx.storage.set(self.key, copy.deepcopy(self.data))
            if version == self.version:
                return

    def allowed(self, pid):
        row = self.data["allow"].get(pid)
        if not row:
            return False
        return (not row["until"] or row["until"] > time.time()) and (
            row["kind"] == "手动" or "passed" in self.cfg["trust"])

    def allow(self, pid, name, *, passed=False):
        rows = self.data["allow"]
        if len(rows) >= 5000 and pid not in rows:
            raise ValueError("白名单已满")
        days = self.cfg["days"] if passed else 0
        rows[pid] = dict(name=name, until=int(time.time() + days*86400) if days else 0,
                         kind="验证" if passed else "手动")
        self.data["cooldown"].pop(pid, None)

    def count(self, key, pid):
        daily = self.data["days"].setdefault(day(), {})
        people = daily.setdefault(key, {})
        people[pid] = True
        if key == "intercept":
            self.data["total"] += 1
            daily["actions"] = daily.get("actions", 0) + 1

    def stats(self, date=None):
        daily = self.data["days"].get(date or day(), {})
        summary = {key: len(daily.get(key, {})) for key in
                   ("visitors", "normal", "passed", "failed", "intercept", "block", "archive")}
        return dict(summary, total=self.data["total"], pending=len(self.data["pending"]),
                    actions=daily.get("actions", 0))

    def record(self, pid, name, score, reasons, result, category):
        self.data["records"].append(dict(id=uuid.uuid4().hex, at=int(time.time()), peer=pid, name=name,
                                         score=score, reasons=reasons, result=result, category=category))

    def view(self, query):
        kind = query.get("kind", "records")
        if kind not in {"records", "allow", "blocked", "pending"}:
            return {"ok": False, "message": "无效的记录类型"}
        if kind == "records":
            cutoff = time.time() - self.cfg["retention"] * 86400
            rows = [r for r in reversed(self.data[kind]) if r["at"] >= cutoff]
        else:
            rows = [dict(peer=pid, name=r["name"], until=r.get("until", 0), kind=r.get("kind", ""))
                    for pid, r in reversed(self.data[kind].items())
                    if kind != "allow" or not r["until"] or r["until"] > time.time()]
        search = str(query.get("search", ""))[:64].strip().casefold()
        if search:
            rows = [r for r in rows if search in (r["peer"] + " " + r["name"] + " " +
                    " ".join(r.get("reasons", [])) + " " + r.get("result", "")).casefold()]
        if kind == "records" and query.get("category"):
            rows = [r for r in rows if r["category"] == query["category"]]
        try:
            page = max(1, min(int(query.get("page", 1)), max(1, (len(rows) + 9)//10)))
        except (ValueError, TypeError):
            page = 1
        rows = rows[(page-1)*10:page*10]
        if kind == "records":
            rows = [dict(r, blocked=r["peer"] in self.data["blocked"], allowed=self.allowed(r["peer"]))
                    for r in rows]
        return dict(ok=True, stats=self.stats(), page=page, total=len(rows), rows=rows)

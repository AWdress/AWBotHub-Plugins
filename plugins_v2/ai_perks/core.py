"""One shared monitor per plugin instance. All runs enter via host jobs/actions."""
from __future__ import annotations

import asyncio
import copy
import html
import json
import re
import time

from . import KINDS, PRODUCTS, __plugin__
from . import sources as feeds
from .events import SIGNAL, classify, excerpt, merge, render, when

KEY = "perks:1"
DAY = 86400


def options(config):
    cfg = {k: spec["default"] for k, spec in __plugin__["config_schema"].items() if "default" in spec}
    cfg.update(config)
    for key, allowed in (("products", PRODUCTS), ("kinds", KINDS)):
        if not isinstance(cfg[key], list) or not set(cfg[key]) <= set(allowed):
            raise ValueError("范围配置有误")
        cfg[key] = set(cfg[key])
    for key, low, high in (("interval", 5, 180), ("start_min", 0, 1440), ("end_min", 0, 1440)):
        cfg[key] = max(low, min(high, int(cfg[key])))
    targets = []
    for entry in re.split(r"[,，;；\s]+", cfg["targets"].strip()):
        if not entry:
            continue
        if re.fullmatch("-[1-9][0-9]{0,18}", entry):
            entry = int(entry)
        elif re.fullmatch("@[a-zA-Z][a-zA-Z0-9_]{3,31}", entry):
            entry = entry.lower()
        else:
            raise ValueError("群组或频道格式不正确")
        if entry not in targets:
            targets.append(entry)
    cfg["targets"] = targets
    return cfg


def reason(error):
    return str(error) if isinstance(error, feeds.FetchError) else type(error).__name__


def enabled(item, cfg):
    return (cfg["products"].intersection(item["products"])
            and cfg["kinds"].intersection(item["kinds"]))


class Monitor:
    def __init__(self, ctx):
        self.ctx = ctx
        self.busy = False
        self.state = {}
        self.issues = []

    async def load(self):
        data = await self.ctx.storage.get(KEY, None)
        if data is None:
            data = {"sources": {}, "queue": {}, "events": {}, "last": 0, "issues": []}
        if not isinstance(data, dict) or not all(isinstance(data.get(k), dict)
                                                for k in ("sources", "queue", "events")):
            raise ValueError("快讯记录损坏，暂停发布以免重复")
        self.state = data

    async def save(self):
        await self.ctx.storage.set(KEY, copy.deepcopy(self.state))

    async def manual(self):
        return await self.run(True)

    async def tick(self):
        return await self.run(False)

    async def run(self, manual):
        if self.busy:
            return {"ok": False, "message": "检查仍在进行中"}
        self.busy = True
        try:
            try:
                cfg = options(self.ctx.config)
            except (ValueError, TypeError):
                return {"ok": False, "message": "请检查群组、频道及监控范围"}
            if not cfg["targets"] or not cfg["products"] or not cfg["kinds"]:
                return {"ok": False, "message": "请先选择产品、活动类型并填写目标群组或频道"}
            now = int(time.time())
            self.issues = []
            sources = [s for s in feeds.SOURCES if cfg["products"].intersection(s.products)]
            if cfg.get("x_enabled") is True:
                if str(cfg.get("x_token") or "").strip():
                    sources.append(feeds.X)
                else:
                    self.issues.append("未填写 X API 凭据")
            active = self.state["sources"]
            # Do not replay a disabled feed's backlog after re-enabling it.
            names = {s.name for s in sources}
            for name in list(active):
                if name not in names:
                    del active[name]
            due = [s for s in sources if now >= active.get(s.name, {}).get("next", 0)
                   or (manual and s.mode != "x" and now >= active.get(s.name, {}).get("at", 0) + 60)]
            self.prune(now, names)
            if not self.ctx.ai.is_available("text"):
                self.issues.append("请配置平台文本 AI 并允许本插件使用")
            if due:
                sem = asyncio.Semaphore(4)

                async def scan(source):
                    async with sem:
                        await self.scan(source, cfg, now)

                await asyncio.gather(*(scan(s) for s in due))
                self.state["last"] = now
                await self.save()
            await self.analyze(cfg, now)
            await self.deliver(cfg, int(time.time()))
            if self.issues[:10] != self.state.get("issues") or due:
                if self.issues and self.issues[:10] != self.state.get("issues"):
                    self.ctx.log.warning("AI 福利快讯 %s", "，".join(self.issues[:5]))
                self.state["issues"] = self.issues[:10]
                await self.save()
            return await self.status()
        finally:
            self.busy = False

    def prune(self, now, names):
        for url, item in list(self.state["queue"].items()):
            if now - item["first"] > 2 * DAY or item["source"] not in names:
                del self.state["queue"][url]
        for key, row in list(self.state["events"].items()):
            if now - max(row["created"], row["end"] or row["start"]) > 90 * DAY:
                del self.state["events"][key]

    async def scan(self, source, cfg, now):
        dest = self.state["sources"]
        old = dest.get(source.name, {})
        delay = max(source.floor, cfg["interval"]) * 60
        state = dict(old, at=now, next=now + delay, error="")
        baseline = "known" not in old
        known = dict(old.get("known", {}))
        details = dict(old.get("details", {}))
        try:
            async with asyncio.timeout(38):
                if source.mode == "x":
                    query = feeds.x_query(cfg["products"])
                    baseline = baseline or old.get("query") != query
                    params = {"query": query, "max_results": 30, "expansions": "author_id",
                              "user.fields": "username", "tweet.fields": "created_at,note_tweet,edit_history_tweet_ids"}
                    if not baseline and old.get("newest"):
                        params["since_id"] = old["newest"]
                    data, _ = await feeds.read(self.ctx, source.url, {}, token=cfg["x_token"].strip(), params=params)
                    posts = feeds.parse_x(data)
                    state["query"] = query
                    state["newest"] = json.loads(data)["meta"].get("newest_id", "" if baseline else old.get("newest"))
                    headers = {}
                else:
                    # Recheck the article itself even if its index/summary hasn't changed.
                    tracking = any(v.get("until", 0) >= now for v in details.values())
                    data, headers = await feeds.read(self.ctx, source.url, {} if tracking else old)
                    if data is None:
                        state.update(baseline=False, failures=0)
                        dest[source.name] = state
                        return
                    posts = await asyncio.to_thread(feeds.parse, source, data)
                if not baseline:
                    for post in posts:
                        if post.date and now - post.date > 2 * DAY and post.url not in known:
                            known[post.url] = post.fingerprint
                            continue
                        if post.detail:
                            if post.url in known and post.url not in details and known[post.url] == post.fingerprint:
                                continue
                            if details.get(post.url, {}).get("until", now) < now:
                                continue
                            try:
                                body, meta = await feeds.read(self.ctx, post.url, details.get(post.url, {}))
                                if body is None:
                                    continue
                                post.text = await asyncio.to_thread(feeds.article, body)
                            except Exception as exc:
                                # A removed article must not block newer announcements in this feed.
                                state["error"] = "正文 " + reason(exc)
                                details.setdefault(post.url, {"until": now + 2 * DAY})
                                if not post.text or post.url in known:
                                    continue
                                meta = {}
                            meta["until"] = details.get(post.url, {}).get("until", now + 30 * DAY)
                            details[post.url] = meta
                        if known.get(post.url) == post.fingerprint:
                            continue
                        known[post.url] = post.fingerprint
                        self.enqueue(source, post, cfg, now)
                else:
                    known = {p.url: p.fingerprint for p in posts}
                state.update(headers)
                state.update(known=dict(list(known.items())[-500:]), count=len(posts),
                             details={p.url: details[p.url] for p in posts if p.url in details},
                             baseline=baseline, failures=0)
        except Exception as exc:
            # Preserve progress on successful detail pages. An unavailable page must never become a new baseline.
            state = dict(old, at=now, error=reason(exc), failures=old.get("failures", 0) + 1)
            if not baseline:
                state["known"] = known
                if source.mode != "x":
                    state["details"] = details
            state["next"] = now + max(delay, min(21600, 300 * 2 ** min(state["failures"], 6)))
        dest[source.name] = state

    def enqueue(self, source, post, cfg, now):
        products = post.products or source.products
        body = feeds.clean(post.title + " " + post.text)
        if not cfg["products"].intersection(products) or not SIGNAL.search(body):
            self.state["queue"].pop(post.url, None)
            return
        if post.date and now - post.date > 2 * DAY and not any(
                post.url in r["urls"] for r in self.state["events"].values()):
            return
        queue = self.state["queue"]
        if len(queue) >= 80 and post.url not in queue:
            self.issues.append("候选超出 80 条，请检查来源")
            return
        queue[post.url] = {"products": list(products), "body": excerpt(body), "date": post.date,
                           "url": post.url, "first": now, "source": source.name, "retry": 0}

    async def analyze(self, cfg, now):
        queue = self.state["queue"]
        ready = [item for item in queue.values() if item["retry"] <= now][:3]
        for item in ready:
            try:
                result = await classify(self.ctx, item, self.state["events"], now)
            except Exception as exc:
                self.issues.append("平台 AI 待重试 " + reason(exc))
                item["retry"] = now + 900
                await self.save()
                if isinstance(exc, PermissionError):
                    break
                continue
            if result and enabled(result, cfg):
                merge(self.state["events"], item, result, now)
            del queue[item["url"]]
            await self.save()

    async def destinations(self, cfg):
        from telethon import utils
        route = (getattr(self.ctx.settings, "bot_routing", {}) or {}).get(self.ctx.plugin_id, "")
        bot = self.ctx.get_bot(str(route).split(",")[0].strip()) if route else self.ctx.bot
        if bot is None:
            self.issues.append("所选 Bot 未连接")
            return []
        me = await asyncio.wait_for(bot.get_me(), 10)
        if not me.bot:
            raise ValueError("仅支持 Bot")
        targets = {}
        complete = True
        for target in cfg["targets"]:
            try:
                peer = await asyncio.wait_for(bot.get_input_entity(target), 10)
                chat = utils.get_peer_id(peer)
                if chat >= 0 or (isinstance(target, int) and chat != target):
                    raise ValueError("群组或频道")
                targets[f"{me.id}:{chat}"] = (bot, peer)
            except Exception as exc:
                complete = False
                self.issues.append("目标不可用 " + reason(exc))
        return targets, complete

    async def deliver(self, cfg, now):
        targets = None
        for row in self.state["events"].values():
            if not enabled(row, cfg) or (row["end"] and now >= row["end"]):
                continue
            if not row["end"] and now - max(row["start"], row["created"]) > 7 * DAY:
                continue
            body = render(row)
            fingerprint = feeds.digest(body)
            reminders = {}
            for key in ("start", "end"):
                delta = row[key] - now
                if 0 < delta <= cfg[key + "_min"] * 60:
                    reminders[key] = row[key]
            if not self.needs_work(row, cfg, fingerprint, reminders, now):
                continue
            if targets is None:
                try:
                    targets, complete = await self.destinations(cfg)
                except Exception as exc:
                    self.issues.append("Bot 不可用 " + reason(exc))
                    return
            if complete:
                row["routing"] = self.routing(cfg)
                row["active"] = list(targets)
            for key, (bot, peer) in targets.items():
                if key not in row["posts"] and now - row["created"] > 2 * DAY:
                    continue
                record = row["posts"].setdefault(key, {})
                if record.get("retry", 0) > now or record.get("uncertain"):
                    continue
                try:
                    await self.publish(bot, peer, row, record, body, fingerprint, cfg, reminders, now)
                except Exception as exc:
                    # A Telegram RPC rejection is explicit. Transport errors may have been delivered.
                    from telethon.errors import RPCError
                    if isinstance(exc, RPCError) and 400 <= (getattr(exc, "code", 0) or 0) < 500:
                        record.pop("uncertain", None)
                    record["retry"] = now + max(900, int(getattr(exc, "seconds", 0) or 0))
                    record["error"] = reason(exc)
                    self.issues.append("发布异常 " + reason(exc))
                    await self.save()

    def needs_work(self, row, cfg, fingerprint, reminders, now):
        if row.get("routing") != self.routing(cfg):
            return True
        for key in row.get("active", []):
            post = row["posts"].get(key, {})
            if post.get("uncertain") or post.get("retry", 0) > now:
                continue
            if not post.get("id") and now - row["created"] > 2 * DAY:
                continue
            if post.get("hash") != fingerprint:
                return True
            if cfg["pin"] and not post.get("pinned") and post.get("pin_retry", 0) <= now:
                return True
            if any(post.get(k) != v for k, v in reminders.items()):
                return True
        return False

    def routing(self, cfg):
        return feeds.digest(str(cfg["targets"]) + str(getattr(self.ctx, "bot_id", ""))
                            + str((getattr(self.ctx.settings, "bot_routing", {}) or {}).get(self.ctx.plugin_id, "")))

    async def publish(self, bot, peer, row, record, body, fingerprint, cfg, reminders, now):
        kwargs = {"parse_mode": "html", "link_preview": False}
        fresh = not record.get("id")
        if fresh:
            if now - row["created"] > 2 * DAY:
                return
            # Persist before the irreversible send. After a transport timeout or restart, never blindly resend.
            record["uncertain"] = True
            await self.save()
            sent = await asyncio.wait_for(bot.send_message(peer, body, **kwargs), 20)
            if not sent or not sent.id:
                raise ValueError("未收到消息编号")
            record.update(id=sent.id, hash=fingerprint, uncertain=False, **reminders)
            await self.save()
        elif record.get("hash") != fingerprint:
            try:
                await asyncio.wait_for(bot.edit_message(peer, record["id"], body, **kwargs), 20)
            except Exception as exc:
                if type(exc).__name__ != "MessageNotModifiedError":
                    raise
            record["hash"] = fingerprint
            await self.save()
        if cfg["pin"] and not record.get("pinned") and record.get("pin_retry", 0) <= now:
            try:
                await asyncio.wait_for(bot.pin_message(peer, record["id"], notify=False), 15)
                record["pinned"] = True
                record.pop("pin_error", None)
            except Exception as exc:
                record["pin_retry"] = now + max(900, int(getattr(exc, "seconds", 0) or 0))
                record["pin_error"] = reason(exc)
                self.issues.append("公告已发，置顶失败 " + reason(exc))
            await self.save()
        for key, value in reminders.items():
            if record.get(key) == value:
                continue
            record[key] = value
            await self.save()
            label = "开始" if key == "start" else "结束"
            note = f"<b>活动即将{label}</b>　{html.escape(row['title'])}\n{when(value)} 北京时间"
            await asyncio.wait_for(bot.send_message(peer, note, reply_to=record["id"], **kwargs), 15)
        record.pop("error", None)
        record.pop("retry", None)

    async def status(self):
        sources = self.state["sources"]
        rows = [f"最近检查 {when(self.state['last']) or '尚未运行'} · 待识别 {len(self.state['queue'])} 条"]
        rows.extend(f"{key} · " + (s.get("error") or ("已建立基线" if s.get("baseline") else "正常"))
                    for key, s in sources.items())
        for event in list(self.state["events"].values())[-5:]:
            posts = list(event["posts"].values())
            rows.append(f"{event['title']} · 已发 {sum(bool(p.get('id')) for p in posts)}")
            for post in posts:
                if post.get("pin_error"):
                    rows.append("置顶失败 · " + post["pin_error"])
                if post.get("error"):
                    rows.append("投递异常 · " + post["error"])
        issues = list(self.state.get("issues", []))
        if any(p.get("uncertain") for e in self.state["events"].values() for p in e["posts"].values()):
            issues.append("有未确认的投递，请核对群内消息，未自动补发")
        return {"ok": not issues and not any(s.get("error") for s in sources.values()),
                "message": "\n".join(rows + issues)}

    async def overview(self):
        sources = self.state["sources"]
        events = list(self.state["events"].values())
        return {"metrics": [{"label": "正常来源", "value": sum(not s.get("error") for s in sources.values())},
                            {"label": "待识别", "value": len(self.state["queue"])},
                            {"label": "活动记录", "value": len(events)}],
                "rows": [{"label": "最近检查", "value": when(self.state["last"]) or "尚未运行"}]
                        + [{"label": e["title"], "value": when(e["start"]) or "见公告"} for e in events[-3:]]}

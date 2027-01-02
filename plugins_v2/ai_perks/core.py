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
from .events import (FOLLOWUP, RESET, SIGNAL, classify, claude_offer, contextualize, explicit_reset,
                     excerpt, merge, product_reset, progress_reset, render, when)

KEY = "perks:1"
DAY = 86400
CANDIDATE_REVISION = 4
TARGET_HELP = "请核对目标 ID 或用户名，确认所选 Bot 已入群且能发言，或已是有发布权限的频道管理员"


def coverage(cfg):
    selected = "、".join(label for key, label in PRODUCTS.items() if key in cfg["products"])
    inactive = "、".join(label for key, label in PRODUCTS.items() if key not in cfg["products"])
    kinds = "、".join(label for key, label in KINDS.items() if key in cfg["kinds"])
    return f"监控产品 {selected or '无'} · 活动 {kinds or '无'}" + (f" · 未选择 {inactive}" if inactive else "")


def timeline_history(posts, state, now):
    """Keep a small rolling window of public posts. Older evidence is never queued for delivery."""
    window = 7 * DAY
    saved = state.get("timeline", {})
    recent = {url: feeds.Post(url, row["title"], row["text"], row["date"], tuple(row["products"]))
              for url, row in saved.items() if 0 <= now - row["date"] <= window}
    incoming = {post.url for post in posts}
    for post in posts:
        recent.pop(post.url, None)
        if 0 <= now - post.date <= window and (RESET.search(post.text) or FOLLOWUP.search(post.text)):
            recent[post.url] = post
    ordered = sorted(recent.values(), key=lambda post: post.date, reverse=True)[:100]
    state["timeline"] = {p.url: dict(title=p.title, text=p.text[:3000], date=p.date, products=list(p.products))
                         for p in ordered}
    # Include prior batches, even when the current mirror only returned five posts.
    contextualize(list(posts) + [p for p in ordered if p.url not in incoming])
    history = []
    for p in ordered:
        item = dict(url=p.url, body=p.text, date=p.date, context=p.context, products=p.products)
        found = explicit_reset(item, now, history=True) or progress_reset(item, now, history=True)
        if found:
            history.append(dict(url=p.url, date=p.date, title=found["title"]))
        # A delayed parent can give a previously filtered short post the missing context.
        if p.context and FOLLOWUP.search(p.text) and not SIGNAL.search(p.text) and now - p.date <= 2 * DAY:
            prior = saved.get(p.url, {})
            state["timeline"][p.url]["linked"] = True
            if prior and not prior.get("linked") and p.url not in incoming:
                posts.append(p)
    state["reset_history"] = history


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


def ai_reason(error):
    """Describe host AI failures without exposing provider text, prompts or credentials."""
    labels = {
        "authentication": "AI 服务密钥认证失败，请检查平台 AI 服务凭据",
        "permission": "AI 服务拒绝访问，请检查服务商及模型权限",
        "configuration": "平台 AI 配置不可用，请检查文本模型和服务设置",
        "model_not_found": "模型不存在或无权使用，请检查平台文本模型",
        "endpoint_not_found": "AI 接口路径不存在，请检查平台 AI 接口地址和协议",
        "protocol_mismatch": "请求参数或接口协议不兼容，请核对平台模型与协议设置",
        "invalid_request": "AI 请求参数不兼容，请查看平台 AI 调用失败日志",
        "rate_limit": "AI 服务限流或配额不足，请检查服务商额度",
        "upstream": "AI 上游服务异常",
        "invalid_response": "AI 未返回可读取的文字或响应格式不匹配，请检查模型输出和接口协议",
        "timeout": "AI 请求超时",
        "network": "AI 网络连接失败",
        "budget": "平台 AI 调用预算不足，请检查平台资源配置",
        "http_error": "AI HTTP 请求失败，请查看平台 AI 调用失败日志",
        "incomplete_stream": "AI 响应未完整返回",
    }
    category = getattr(error, "category", None)
    code = getattr(error, "status_code", None)
    status = f"，HTTP {code}" if type(code) is int and 100 <= code <= 599 else ""
    if isinstance(category, str) and category in labels:
        detail = labels[category]
        # Only mention fixed parameter names, never the upstream error body.
        if category in {"invalid_request", "protocol_mismatch"}:
            text = str(error).lower()
            parameters = [p for p in ("temperature", "max_tokens", "max_completion_tokens", "max_output_tokens")
                          if re.search(r"(?<![a-z_])" + p + r"(?![a-z_])", text)]
            if parameters:
                detail += "（涉及参数 " + "/".join(parameters) + "）"
        return f"{detail}（{category}{status}）"
    if isinstance(error, PermissionError):
        return "平台 AI 不可用或未授权"
    if isinstance(error, TimeoutError):
        return "AI 请求超时（含插件 25 秒识别等待上限）"
    if isinstance(error, json.JSONDecodeError):
        return "AI 返回的活动分类不是有效 JSON"
    if isinstance(error, ValueError):
        return "AI 分类未通过活动证据或字段校验"
    return type(error).__name__ + status + "，请查看平台 AI 调用失败日志"


def enabled(item, cfg):
    return (cfg["products"].intersection(item["products"])
            and cfg["kinds"].intersection(item["kinds"]))


class Monitor:
    def __init__(self, ctx):
        self.ctx = ctx
        self.busy = False
        self.state = {}
        self.issues = []
        self.wake = asyncio.Event()
        self.closed = False
        self.updates = 0
        self.task = None
        self.analysis_after = 0

    def selected_sources(self, cfg):
        sources = [s for s in feeds.SOURCES if cfg["products"].intersection(s.products)]
        if cfg.get("rss_enabled") is True:
            sources.extend(s for s in feeds.RSS_SOURCES if cfg["products"].intersection(s.products))
        if cfg.get("x_enabled") is True and str(cfg.get("x_token") or "").strip():
            sources.append(feeds.X)
        return sources

    def next_work(self, cfg, now):
        """Only local queue/retry/reminder deadlines; never contact a source."""
        deadlines = [max(now, item["retry"], self.analysis_after) for item in self.state["queue"].values()]
        route = self.routing(cfg)
        retry = self.state.get("delivery_retry", 0)
        for row in self.state["events"].values():
            if not enabled(row, cfg) or row["end"] and row["end"] <= now:
                continue
            if not row["end"] and now - max(row["start"], row["created"]) > 7 * DAY:
                continue
            if row.get("routing") != route:
                if now - row["created"] <= 2 * DAY or any(p.get("id") for p in row["posts"].values()):
                    deadlines.append(max(now, retry))
                continue
            fingerprint = feeds.digest(render(row))
            for key in row.get("active", []):
                post = row["posts"].get(key, {})
                if post.get("uncertain"):
                    continue
                if not post.get("id") and now - row["created"] > 2 * DAY:
                    continue
                available = max(now, retry, post.get("retry", 0))
                if post.get("hash") != fingerprint:
                    deadlines.append(available)
                if cfg["pin"] and not post.get("pinned"):
                    deadlines.append(max(available, post.get("pin_retry", 0)))
                for field in ("start", "end"):
                    lead = cfg[field + "_min"] * 60
                    if lead and row[field] > now and post.get(field) != row[field]:
                        due = max(available, row[field] - lead)
                        if due < row[field]:
                            deadlines.append(due)
        return min(deadlines, default=None)

    async def wait_for_work(self):
        # One timer for all activities, asleep indefinitely when there is no
        # work. No per-message task, one-minute heartbeat or source HTTP here.
        not_before = 0
        while not self.closed:
            self.wake.clear()
            try:
                cfg = options(self.ctx.config)
            except (ValueError, TypeError):
                return
            if not cfg["targets"] or not cfg["products"] or not cfg["kinds"]:
                return
            deadline = None if self.busy else self.next_work(cfg, time.time())
            if deadline is None:
                await self.wake.wait()
                continue
            delay = max(deadline, not_before) - time.time()
            if delay > 0:
                try:
                    await asyncio.wait_for(self.wake.wait(), delay)
                except asyncio.TimeoutError:
                    pass
                continue
            try:
                await self.ctx.execute("activity_delivery", lambda: self.run(False, fetch=False))
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.ctx.log.warning("AI 福利快讯 活动处理未完成：%s", type(exc).__name__)
                not_before = time.time() + 900
                continue
            # analyze() enforces its own three-candidates/minute ceiling. Do not
            # postpone a different activity's imminent reminder by a full minute.
            # A non-progressing due item must still not create a busy retry loop.
            now = time.time()
            remaining = self.next_work(cfg, now)
            not_before = now + 60 if remaining is not None and remaining <= now else 0

    async def close(self):
        self.closed = True
        self.wake.set()
        if self.task is not None and self.task is not asyncio.current_task() and not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)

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

    async def blocked(self, message):
        if self.state.get("blocked") != message:
            self.state["blocked"] = message
            self.ctx.log.warning("AI 福利快讯 %s", message)
            await self.save()
        return {"ok": False, "message": message}

    async def run(self, manual, *, fetch=True):
        if self.busy:
            if manual:
                self.ctx.log.info("AI 福利快讯 本次手动检查跳过：上一轮仍在运行")
            return {"ok": True, "skipped": True, "message": "检查仍在进行中"}
        self.busy = True
        try:
            try:
                cfg = options(self.ctx.config)
            except (ValueError, TypeError):
                return await self.blocked("请检查群组、频道及监控范围")
            if not cfg["targets"] or not cfg["products"] or not cfg["kinds"]:
                return await self.blocked("请先选择产品、活动类型并填写目标群组或频道")
            if self.state.pop("blocked", None):
                await self.save()
            now = int(time.time())
            self.issues = []
            self.updates = 0
            sources = self.selected_sources(cfg)
            if fetch and cfg.get("x_enabled") is True and not str(cfg.get("x_token") or "").strip():
                self.issues.append("未填写 X API 凭据")
            active = self.state["sources"]
            # Do not replay a disabled feed's backlog after re-enabling it.
            names = {s.name for s in sources}
            counts = (len(active), len(self.state["queue"]), len(self.state["events"]))
            for name in list(active):
                if name not in names:
                    del active[name]
            self.prune(now, names)
            if counts != (len(active), len(self.state["queue"]), len(self.state["events"])):
                await self.save()
            due = [s for s in sources if fetch and (now >= active.get(s.name, {}).get("next", 0)
                   or (manual and s.mode not in ("x", "x_rss")
                       and now >= active.get(s.name, {}).get("at", 0) + 60))]
            if not manual and not due and (self.next_work(cfg, now) or float("inf")) > now:
                return {"ok": True, "skipped": True, "message": "尚无到期任务"}
            if not self.ctx.ai.is_available("text"):
                self.issues.append("请配置平台文本 AI 并允许本插件使用")
            if due or manual:
                self.ctx.log.info("AI 福利快讯 开始%s检查：到期来源 %d/%d，待识别 %d",
                                  "手动" if manual else "定时", len(due), len(sources), len(self.state["queue"]))
            if manual:
                for source in sources:
                    if source not in due and source.mode in ("x_rss", "x"):
                        prev = active[source.name]
                        self.ctx.log.info("AI 福利快讯 %s 本轮未抓取（间隔或退避），下次可检查 %s 北京时间%s",
                                          source.name, when(prev["next"]),
                                          "，届时补查" if prev.get("candidate_revision", 0) < CANDIDATE_REVISION else "")
            if due:
                sem = asyncio.Semaphore(4)

                async def scan(source):
                    async with sem:
                        await self.scan(source, cfg, now)

                await asyncio.gather(*(scan(s) for s in due))
                self.state["last"] = now
                await self.save()
            if fetch:
                self.issues.extend(f"{s.name} {active[s.name]['error']}" for s in due
                                   if active.get(s.name, {}).get("error"))
            if manual:
                self.state.pop("delivery_retry", None)
            await self.analyze(cfg, now)
            await self.deliver(cfg, int(time.time()))
            self.issues = list(dict.fromkeys(self.issues))
            if self.issues[:10] != self.state.get("issues"):
                if self.issues and self.issues[:10] != self.state.get("issues"):
                    self.ctx.log.warning("AI 福利快讯 %s", "，".join(self.issues[:5]))
                self.state["issues"] = self.issues[:10]
                await self.save()
            if due or manual:
                self.ctx.log.info("AI 福利快讯 检查完成：本轮抓取成功 %d 个，异常 %d 个，未到期 %d 个，待识别 %d，活动 %d，累计投递 %d",
                                  sum(not active[s.name].get("error") for s in due),
                                  sum(bool(active[s.name].get("error")) for s in due), len(sources)-len(due),
                                  len(self.state["queue"]), len(self.state["events"]),
                                  sum(bool(p.get("id")) for e in self.state["events"].values()
                                      for p in e["posts"].values()))
            status = await self.status()
            return status if manual else {**status, "ok": not self.issues}
        except asyncio.CancelledError:
            self.ctx.log.info("AI 福利快讯 本轮检查已取消，未完成的工作不记为成功")
            raise
        except Exception as exc:
            self.ctx.log.warning("AI 福利快讯 本轮检查中断：%s", type(exc).__name__)
            raise
        finally:
            self.busy = False
            self.wake.set()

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
        recheck = (not baseline and (source.mode in ("x", "x_rss", "claude", "deepseek")
                   or source.mode == "rss" and not set(source.products).intersection(feeds.OPENAI))
                   and old.get("candidate_revision", 0) < CANDIDATE_REVISION)
        known = dict(old.get("known", {}))
        details = dict(old.get("details", {}))
        counts = dict(candidate=0, unchanged=0, filtered=0, expired=0, deferred=0)
        try:
            async with asyncio.timeout(55 if source.mode == "x_rss" else 38):
                if source.mode == "x":
                    query = feeds.x_query(cfg["products"])
                    baseline = baseline or old.get("query") != query
                    params = {"query": query, "max_results": 30, "expansions": "author_id",
                              "user.fields": "username", "tweet.fields": "created_at,note_tweet,edit_history_tweet_ids"}
                    if not baseline and not recheck and old.get("newest"):
                        params["since_id"] = old["newest"]
                    data, _ = await feeds.read(self.ctx, source.url, {}, token=cfg["x_token"].strip(), params=params)
                    posts = feeds.parse_x(data)
                    state["query"] = query
                    state["newest"] = json.loads(data)["meta"].get("newest_id", "" if baseline else old.get("newest"))
                    headers = {}
                elif source.mode == "x_rss":
                    posts, headers = await feeds.read_timeline(self.ctx, source, {} if recheck else old, now)
                    if posts is None:
                        state.update(headers)
                        state.update(baseline=False, failures=0)
                        dest[source.name] = state
                        self.log_source(source, state, "未变化（缓存命中）")
                        return
                else:
                    # Recheck the article itself even if its index/summary hasn't changed.
                    tracking = any(v.get("until", 0) >= now for v in details.values())
                    data, headers = await feeds.read(self.ctx, source.url, {} if tracking or recheck else old)
                    if data is None:
                        state.update(baseline=False, failures=0)
                        dest[source.name] = state
                        self.log_source(source, state, "未变化（缓存命中）")
                        return
                    posts = await asyncio.to_thread(feeds.parse, source, data)
                posts = list(posts)
                received = len(posts)
                if source.mode in ("x", "x_rss"):
                    timeline_history(posts, state, now)
                    if recheck:
                        # A short fallback feed may not include all previously filtered posts.
                        # Revisit them on return, while keeping the delivery ledger intact.
                        visible = {post.url for post in posts}
                        recorded = {url for event in self.state["events"].values() for url in event["urls"]}
                        known = {url: fp for url, fp in known.items()
                                 if url in visible or url in recorded or url in self.state["queue"]}
                if not baseline or source.mode in ("claude", "deepseek"):
                    for post in posts:
                        if post.date and now - post.date > 2 * DAY and (post.url not in known or recheck):
                            known[post.url] = post.fingerprint
                            counts["expired"] += 1
                            continue
                        if post.detail:
                            if (post.url in known and post.url not in details and known[post.url] == post.fingerprint
                                    and source.mode not in ("claude", "deepseek")):
                                counts["unchanged"] += 1
                                continue
                            if details.get(post.url, {}).get("until", now) < now:
                                counts["expired"] += 1
                                continue
                            try:
                                body, meta = await feeds.read(self.ctx, post.url, {} if recheck else details.get(post.url, {}))
                                if body is None:
                                    counts["unchanged"] += 1
                                    continue
                                post.text = await asyncio.to_thread(feeds.article, body)
                            except Exception as exc:
                                # A removed article must not block newer announcements in this feed.
                                state["error"] = "正文 " + reason(exc)
                                details.setdefault(post.url, {"until": now + 2 * DAY})
                                if not post.text or post.url in known:
                                    counts["deferred"] += 1
                                    continue
                                meta = {}
                            meta["until"] = details.get(post.url, {}).get("until", now + 30 * DAY)
                            details[post.url] = meta
                        if baseline:
                            offer = claude_offer({"url": post.url, "body": post.text}, now)
                            if not offer or offer["end"] <= now or not enabled(offer, cfg):
                                known[post.url] = post.fingerprint
                                continue
                        if (recheck and source.mode == "deepseek" and post.url in known
                                and post.url not in old.get("details", {})):
                            known[post.url] = post.fingerprint
                            continue
                        linked = (state.get("timeline", {}).get(post.url, {}).get("linked")
                                  and not old.get("timeline", {}).get(post.url, {}).get("linked"))
                        if known.get(post.url) == post.fingerprint and (
                                not (recheck or linked) or any(post.url in row["urls"] for row in self.state["events"].values())):
                            counts["unchanged"] += 1
                            continue
                        outcome = self.enqueue(source, post, cfg, now)
                        counts[outcome] += 1
                        if outcome != "deferred":
                            known[post.url] = post.fingerprint
                else:
                    known = {p.url: p.fingerprint for p in posts}
                state.update(headers)
                state.update(known=dict(list(known.items())[-500:]), count=received,
                             details={p.url: details[p.url] for p in posts if p.url in details},
                             baseline=baseline, failures=0, candidate_revision=CANDIDATE_REVISION)
        except Exception as exc:
            # Preserve progress on successful detail pages. An unavailable page must never become a new baseline.
            state = dict(old, at=now, error=reason(exc), failures=old.get("failures", 0) + 1)
            if not baseline:
                state["known"] = known
                if source.mode != "x":
                    state["details"] = details
            state["next"] = now + max(delay, min(21600, 300 * 2 ** min(state["failures"], 6)))
        dest[source.name] = state
        if state.get("error"):
            self.log_source(source, state, "抓取部分失败" if not state.get("failures") else "抓取失败")
        elif baseline:
            self.log_source(source, state, "已建立基线：读取 %d 条，不补发旧闻，未结束活动候选 %d"
                            % (len(posts), counts["candidate"]))
        else:
            self.log_source(source, state,
                            "读取 %d 条，新增/更新候选 %d，已读/重复 %d，范围或关键词过滤 %d，过期 %d，暂缓 %d"
                            % (received, counts["candidate"], counts["unchanged"], counts["filtered"],
                               counts["expired"], counts["deferred"]))

    def log_source(self, source, state, outcome):
        # Only fixed source names and sanitized errors; never log URLs, credentials or article bodies.
        if source.mode in ("x_rss", "x") and not state.get("failures"):
            clues = sum(state["at"] - hit["date"] <= 7 * DAY for hit in state.get("reset_history", []))
            outcome += "，近 7 天重置线索 %d 条（含进展，非投递数）" % clues
            if source.mode == "x_rss" and state.get("count", 0) <= 5:
                outcome += "，当前通道返回条目较少，历史可能不完整"
        self.ctx.log.info("AI 福利快讯 来源 %s：%s；读取通道 %s；最新动态 %s；下次检查 %s 北京时间%s",
                          source.name, outcome, state.get("via") or "官方接口/页面",
                          when(state.get("latest", 0)) or "未提供", when(state["next"]),
                          "；原因 " + state["error"] if state.get("error") else "")

    def enqueue(self, source, post, cfg, now):
        queue = self.state["queue"]
        if post.url in queue and not queue[post.url].get("forwarded") and source.mode == "x_rss":
            return "unchanged"
        products = post.products or source.products
        body = feeds.clean(post.title + " " + post.text)
        candidate = SIGNAL.search(body) or (post.context and FOLLOWUP.search(body))
        if not cfg["products"].intersection(products) or not candidate:
            self.state["queue"].pop(post.url, None)
            return "filtered"
        if post.date and now - post.date > 2 * DAY and not any(
                post.url in r["urls"] for r in self.state["events"].values()):
            return "expired"
        if len(queue) >= 80 and post.url not in queue:
            self.issues.append("候选超出 80 条，请检查来源")
            return "deferred"
        queue[post.url] = {"products": list(products), "body": excerpt(body), "date": post.date,
                           "url": post.url, "first": now, "source": source.name, "retry": 0,
                           "forwarded": source.mode == "x_rss", "context": list(post.context)}
        self.updates += 1
        return "candidate"

    async def analyze(self, cfg, now):
        queue = self.state["queue"]
        if now < self.analysis_after:
            return
        ready = [item for item in queue.values() if item["retry"] <= now][:3]
        if ready:
            self.analysis_after = now + 60
            self.ctx.log.info("AI 福利快讯 开始 AI 识别：本批 %d 条，队列共 %d 条", len(ready), len(queue))
        for item in ready:
            failure = None
            try:
                result = await classify(self.ctx, item, self.state["events"], now)
            except Exception as exc:
                failure, result = exc, None
            denied = isinstance(failure, PermissionError) or getattr(failure, "category", "") == "permission"
            offer = None if denied else claude_offer(item, now)
            if offer:
                result = offer
                self.ctx.log.info("AI 福利快讯 Claude 官网活动已分别核对重置和加量期限，重置%s",
                                  "须手动使用" if "reset" in offer["kinds"] else "已截止")
                if "boost" not in cfg["kinds"] and "reset" in offer["kinds"]:
                    result.update(kinds=["reset"], end=offer["reset_deadline"], title="限时手动重置")
            if not result and "reset" in cfg["kinds"] and not denied:
                result = explicit_reset(item, now) or progress_reset(item, now) or product_reset(item, now)
                if result:
                    self.ctx.log.info("AI 福利快讯 来源 %s，%s，采用%s",
                                      item["source"], ai_reason(failure) if failure else "AI 未认定活动",
                                      "同账号前文复核（可能的进展）" if result.get("contextual") else "原文明示重置规则")
            if failure and not result:
                detail = ai_reason(failure)
                self.issues.append("平台 AI 待重试 " + detail)
                item["retry"] = now + 900
                item["error"] = detail
                await self.save()
                self.ctx.log.info("AI 福利快讯 AI 识别未完成：来源 %s，%s，15 分钟后重试",
                                  item["source"], detail)
                if isinstance(failure, PermissionError):
                    break
                continue
            if result and enabled(result, cfg):
                previous = len(self.state["events"])
                merge(self.state["events"], item, result, now)
                outcome = "新增活动" if len(self.state["events"]) > previous else "合并/更新已有活动"
                if result["end"] and result["end"] <= now:
                    outcome += "（已结束，不发布）"
            else:
                outcome = "不在配置监控范围" if result else "未认定为目标活动"
            del queue[item["url"]]
            self.updates += 1
            await self.save()
            self.ctx.log.info("AI 福利快讯 AI 识别完成：来源 %s，%s，剩余待识别 %d",
                              item["source"], outcome, len(queue))

    async def destinations(self, cfg):
        from telethon import utils
        route = (getattr(self.ctx.settings, "bot_routing", {}) or {}).get(self.ctx.plugin_id, "")
        bot = self.ctx.get_bot(str(route).split(",")[0].strip()) if route else self.ctx.bot
        if bot is None:
            self.issues.append("所选 Bot 未连接")
            return {}, False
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
                self.issues.append(f"目标不可用（{reason(exc)}），{TARGET_HELP}")
        return targets, complete

    async def deliver(self, cfg, now):
        if self.state.get("delivery_retry", 0) > now:
            return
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
                    self.state["delivery_retry"] = now + 900
                    await self.save()
                    self.ctx.log.info("AI 福利快讯 目标解析失败：%s，15 分钟后重试", reason(exc))
                    return
                if complete:
                    self.state.pop("delivery_retry", None)
                else:
                    self.state["delivery_retry"] = now + 900
                await self.save()
                self.ctx.log.info("AI 福利快讯 投递目标：可用 %d，解析%s%s", len(targets),
                                  "完成" if complete else "未完成",
                                  "" if complete else f"，{TARGET_HELP}。15 分钟后重试不可用目标")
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
                    detail = reason(exc)
                    if detail in {"ChatWriteForbiddenError", "ChannelPrivateError", "ChatAdminRequiredError",
                                  "UserBannedInChannelError", "ChatForbiddenError", "PeerIdInvalidError"}:
                        detail += "，" + TARGET_HELP
                    record["error"] = detail
                    self.issues.append("发布异常 " + detail)
                    await self.save()
                    self.ctx.log.info("AI 福利快讯 投递未完成：%s，%s", detail,
                                      "送达结果不明，不自动重发，请核对目标消息" if record.get("uncertain") else
                                      "下次重试 " + when(record["retry"]) + " 北京时间")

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
            self.ctx.log.info("AI 福利快讯 正在发布活动快讯")
            sent = await asyncio.wait_for(bot.send_message(peer, body, **kwargs), 20)
            if not sent or not sent.id:
                raise ValueError("未收到消息编号")
            record.update(id=sent.id, hash=fingerprint, uncertain=False, **reminders)
            self.updates += 1
            await self.save()
            self.ctx.log.info("AI 福利快讯 活动快讯发布成功")
        elif record.get("hash") != fingerprint:
            self.ctx.log.info("AI 福利快讯 正在更新已发布快讯")
            try:
                await asyncio.wait_for(bot.edit_message(peer, record["id"], body, **kwargs), 20)
            except Exception as exc:
                if type(exc).__name__ != "MessageNotModifiedError":
                    raise
            record["hash"] = fingerprint
            self.updates += 1
            await self.save()
            self.ctx.log.info("AI 福利快讯 已发布快讯更新完成")
        if cfg["pin"] and not record.get("pinned") and record.get("pin_retry", 0) <= now:
            try:
                await asyncio.wait_for(bot.pin_message(peer, record["id"], notify=False), 15)
                record["pinned"] = True
                record.pop("pin_error", None)
                self.ctx.log.info("AI 福利快讯 公告置顶成功")
            except Exception as exc:
                record["pin_retry"] = now + max(900, int(getattr(exc, "seconds", 0) or 0))
                record["pin_error"] = reason(exc)
                self.issues.append("公告已发，置顶失败 " + reason(exc))
                self.ctx.log.info("AI 福利快讯 公告置顶未完成：%s，下次重试 %s 北京时间",
                                  reason(exc), when(record["pin_retry"]))
            await self.save()
        for key, value in reminders.items():
            if record.get(key) == value:
                continue
            record[key] = value
            await self.save()
            label = "开始" if key == "start" else "结束"
            note = f"<b>活动即将{label}</b>　{html.escape(row['title'])}\n{when(value)} 北京时间"
            self.ctx.log.info("AI 福利快讯 正在发送活动%s前提醒", label)
            await asyncio.wait_for(bot.send_message(peer, note, reply_to=record["id"], **kwargs), 15)
            self.updates += 1
            self.ctx.log.info("AI 福利快讯 活动%s前提醒发送成功", label)
        record.pop("error", None)
        record.pop("retry", None)

    async def status(self):
        sources = self.state["sources"]
        rows = [f"最近检查 {when(self.state['last']) or '尚未运行'} · 待识别 {len(self.state['queue'])} 条"]
        try:
            rows.append(coverage(options(self.ctx.config)))
        except ValueError:
            rows.append("监控范围配置异常")
        selected = self.ctx.config.get("products", __plugin__["config_schema"]["products"]["default"])
        selected = selected if isinstance(selected, list) else []
        accounts = [feeds.relay_account(s.url) for s in feeds.RSS_SOURCES if set(selected).intersection(s.products)]
        rss_coverage = " / ".join(accounts) or "当前产品无内置开发者 RSS，仅监测官网公告"
        rows.append("免费开发者 RSS：" + (rss_coverage if self.ctx.config.get("rss_enabled", True) is True else "关闭"))
        if self.ctx.config.get("x_enabled") is not True:
            rows.append("X API 未启用；免费 RSS 不保证覆盖全部 X 动态")
        for key, state in sources.items():
            detail = state.get("error") or ("已建立基线，不补发旧闻" if state.get("baseline") else "正常")
            if state.get("via"):
                detail += " · 转发源 " + state["via"]
                if state.get("count", 0) <= 5:
                    detail += " · 历史可能不完整"
            if state.get("latest"):
                detail += " · 最新动态 " + when(state["latest"])
            if state.get("next") and state["next"] > time.time():
                detail += " · 下次可查 " + when(state["next"])
            rows.append(f"{key} · {detail}")
            for hit in state.get("reset_history", [])[:10]:
                if time.time() - hit["date"] <= 7 * DAY:
                    rows.append(f"历史线索 · {when(hit['date'])} · {hit['title']} · {hit['url']}")
        for event in list(self.state["events"].values())[-5:]:
            posts = list(event["posts"].values())
            rows.append(f"{event['title']} · 已发 {sum(bool(p.get('id')) for p in posts)}")
            for post in posts:
                if post.get("pin_error"):
                    rows.append("置顶失败 · " + post["pin_error"])
                if post.get("error"):
                    rows.append("投递异常 · " + post["error"])
        failures = list(dict.fromkeys((item["source"], item["error"], item["retry"])
                                     for item in self.state["queue"].values() if item.get("error")))
        for source, error, retry in failures[:5]:
            rows.append(f"待识别 · {source} · {error} · 重试不早于 {when(retry)} 北京时间")
        issues = list(self.state.get("issues", []))
        if self.state.get("blocked"):
            issues.append(self.state["blocked"])
        if any(p.get("uncertain") for e in self.state["events"].values() for p in e["posts"].values()):
            issues.append("有未确认的投递，请核对群内消息，未自动补发")
        return {"ok": not issues and not failures and not any(s.get("error") for s in sources.values()),
                "message": "\n".join(rows + issues)}

    async def overview(self):
        sources = self.state["sources"]
        events = list(self.state["events"].values())
        return {"metrics": [{"label": "正常来源", "value": sum(not s.get("error") for s in sources.values())},
                            {"label": "待识别", "value": len(self.state["queue"])},
                            {"label": "活动记录", "value": len(events)}],
                "rows": [{"label": "最近检查", "value": when(self.state["last"]) or "尚未运行"}]
                        + [{"label": e["title"], "value": when(e["start"]) or "见公告"} for e in events[-3:]]}

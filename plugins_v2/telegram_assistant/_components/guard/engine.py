import asyncio
import secrets
import time
from collections import deque

from .rules import SERVICE_IDS, card_name, official
from .state import display, trim
from .telegram import ACTIONS, account_id, apply_action, exempt, find_client, identity


def pause(account, error):
    seconds = getattr(error, "seconds", 0)
    if seconds:
        account.pause_until = max(account.pause_until, time.time() + int(seconds) + 1)
    account.ctx.log.warning("[私聊防护] 操作未完成（%s）%s", type(error).__name__,
                            f"，暂停 {seconds} 秒" if seconds else "")


class Guard:
    def __init__(self, ctx, cfg, command):
        self.ctx = ctx
        self.cfg = cfg
        self.command = command
        self.accounts = {}
        self.active = True
        self.queues = {}
        self.workers = set()
        self.wake = asyncio.Event()
        self.timer = None
        self.busy = set()

    def close(self):
        self.active = False
        self.wake.set()
        for task in tuple(self.workers):
            task.cancel()
        if self.timer:
            self.timer.cancel()
        self.queues.clear()

    def enqueue(self, account, callback):
        """同一账号按接收顺序处理，事件入口只投递，队列有界。"""
        if not self.active:
            return False
        uid = account.uid
        queue = self.queues.get(uid)
        if queue is not None:
            if len(queue) >= 128:
                self.ctx.log.warning("[私聊防护] 队列已满，本条跳过")
                return False
            queue.append(callback)
            return True
        self.queues[uid] = deque([callback])

        async def drain():
            try:
                while self.active and self.queues.get(uid):
                    work = self.queues[uid].popleft()
                    try:
                        await self.ctx.execute("private-guard:process", work)
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        pause(account, exc)
            finally:
                self.queues.pop(uid, None)

        work = drain()
        try:
            task = self.ctx.create_task(work, name="private-guard")
        except Exception as exc:
            work.close()
            self.queues.pop(uid, None)
            pause(account, exc)
            return False
        self.workers.add(task)
        task.add_done_callback(self.workers.discard)
        return True

    def remember_delivery(self, client, peer, ids):
        """自动搬运的出站消息不能成为主动私聊或双向往来的依据。"""
        account = self.accounts.get(account_id(client))
        if not self.active or not account or not isinstance(peer, int) or peer <= 0 or peer == account.uid:
            return
        if ids:
            account.data["auto"].update({str(mid): True for mid in ids})
            trim(account.data["auto"], 4096)
            self.enqueue(account, account.save)

    def receive(self, event, edited=False):
        msg = event.message
        if (not event.is_private or event.out or getattr(msg, "action", None)
                or not event.sender_id or event.sender_id != event.chat_id or event.id <= 0):
            return
        uid, peer = account_id(event.client), event.sender_id
        account = self.accounts.get(uid)
        if not account or peer in SERVICE_IDS or peer == uid or peer <= 0:
            return
        pid = str(peer)
        if account.pause_until > time.time():
            return
        if account.allowed(pid) and pid not in account.data["pending"]:
            if getattr(msg, "contact", None):
                self.ctx.log.info("[私聊防护] 名片放行，已在放行名单")
            return
        # 同一秒多次编辑仍须检查。只保留有限的进程内摘要。
        key = (pid, msg.id, edited)
        signature = hash((msg.raw_text, card_name(msg), str(getattr(msg, "edit_date", None)),
                          tuple(getattr(e, "url", None) for e in msg.entities or []),
                          getattr(getattr(msg, "document", None), "id", None)))
        if account.recent.get(key) == signature:
            return
        if self.enqueue(account, lambda: self.process(account, event, edited)):
            account.recent[key] = signature
            trim(account.recent, 2048)

    async def process(self, account, event, edited):
        pid = str(event.sender_id)
        client = event.client
        if (not self.active or account.pause_until > time.time()
                or find_client(self.ctx, account.uid) is not client):
            return
        key = account.uid, pid
        if key in self.busy:
            return
        self.busy.add(key)
        try:
            user = await identity(client, pid, event.sender)
            if official(user):
                return
            await self.inspect(account, client, user, event.message, edited)
        except Exception as exc:
            pause(account, exc)
        finally:
            self.busy.discard(key)

    async def inspect(self, account, client, user, msg, edited):
        pid, mid = str(user.id), msg.id
        data = account.data
        # 结果终态防重，已处置消息重新投递或编辑也不重复执行。
        token = f"{pid}:{mid}"
        if token in data["handled"] and not (edited and data["pending"].get(pid, {}).get("mid") == mid):
            return
        trusted, first = await exempt(account, client, user, mid, self.command)
        pending = data["pending"].get(pid)
        if pending and time.time() - pending["until"] > 300:
            # 长时间停机后不追罚旧题。当前来信继续按现行规则处理。
            await self.finish_prompt(account, client, pid)
            pending = None
        if trusted:
            if getattr(msg, "contact", None):
                self.ctx.log.info("[私聊防护] 名片放行，命中%s", trusted)
            if pending:
                await self.finish_prompt(account, client, pid)
            return
        cfg = self.cfg
        text = (msg.raw_text or "").strip()
        # 答题时连续输入数字不算刷屏。带链接、转发或媒体的消息不可作为答案。
        answer = (pending and text.isdecimal() and not msg.entities and not msg.media and not msg.fwd_from)
        score, reasons = (0, []) if answer else account.detector.inspect(user, msg, first=first, edited=edited)
        if getattr(msg, "contact", None):
            self.ctx.log.info("[私聊防护] 陌生人名片，评分 %d，命中%s", score, "、".join(reasons) or "无")
        account.count("visitors", pid)
        if cfg["mode"] == "observe":
            if score >= cfg["suspect"]:
                account.record(pid, display(user), score, reasons, "仅记录", "observe")
            else:
                account.count("normal", pid)
            await account.save()
            return
        if score >= cfg["ad"] or cfg["mode"] == "strict":
            if pending:
                await self.finish_prompt(account, client, pid)
            action = cfg["risk_action"] if score >= cfg["risk"] else cfg["action"]
            if cfg["mode"] == "strict" and score < cfg["ad"]:
                reasons.append("严格模式")
            await self.dispose(account, client, user, mid, action, score, reasons)
            return
        if pending:
            if edited or mid <= pending["last"]:
                return
            if pending["until"] <= time.time():
                await self.reject(account, client, user, pending, expired=True)
                return
            pending["last"] = mid
            if answer and text == str(pending["answer"]):
                account.count("passed", pid)
                if "passed" in cfg["trust"]:
                    account.allow(pid, display(user), passed=True)
                else:
                    account.trusted[pid] = time.monotonic() + 3600
                    trim(account.trusted, 2048)
                account.record(pid, display(user), None, ["回答正确"], "验证通过", "passed")
                data["handled"][token] = True
                await self.finish_prompt(account, client, pid)
            elif text:
                pending["errors"] += 1
                if pending["errors"] >= cfg["attempts"]:
                    await self.reject(account, client, user, pending, expired=False)
                else:
                    await account.save()
            return
        suspicious = score >= cfg["suspect"]
        if (cfg["mode"] == "verify" or (cfg["verify"] and suspicious)) and not user.bot:
            await self.ask(account, client, user, mid, score, reasons)
        elif suspicious:
            account.record(pid, display(user), score, reasons, "仅记录", "observe")
            await account.save()
        else:
            account.count("normal", pid)
            await account.save()

    async def ask(self, account, client, user, mid, score, reasons):
        pid = str(user.id)
        now = time.time()
        data = account.data
        if data["cooldown"].get(pid, 0) > now:
            return
        account.prompts = [at for at in account.prompts if now - at < 60]
        if len(account.prompts) >= 8 or len(data["pending"]) >= 128:
            account.record(pid, display(user), score, reasons, "验证发送限频", "observe")
            await account.save()
            return
        account.prompts.append(now)
        a, b = 11 + secrets.randbelow(70), 2 + secrets.randbelow(18)
        question = f"{a} + {b} = ?"
        text = self.cfg["template"].replace("{question}", question).replace("{seconds}", str(self.cfg["timeout"]))
        # 先登记发送尝试，发送超时或重启都不补发同一题。
        data["cooldown"][pid] = now + 3600
        await account.save()
        try:
            sent = await client.send_message(user, text, parse_mode=None, link_preview=False)
            prompt_id = sent.id
        except Exception as exc:
            pause(account, exc)
            account.record(pid, display(user), score, reasons, "题目发送未确认", "error")
            await account.save()
            return
        data["auto"][str(prompt_id)] = True
        data["pending"][pid] = dict(name=display(user), answer=a+b, errors=0, mid=mid, last=prompt_id,
                                    prompt=prompt_id, until=int(time.time()) + self.cfg["timeout"])
        data["handled"][f"{pid}:{mid}"] = True
        data["cooldown"].pop(pid, None)
        self.wake.set()
        await account.save()

    async def finish_prompt(self, account, client, pid):
        entry = account.data["pending"].pop(pid, None)
        self.wake.set()
        await account.save()
        if entry and self.cfg["clean"]:
            try:
                await client.delete_messages(int(pid), [entry["prompt"]], revoke=True)
            except Exception as exc:
                pause(account, exc)

    async def reject(self, account, client, user, entry, *, expired):
        pid = str(user.id)
        reason = "验证超时" if expired else "验证失败"
        account.count("failed", pid)
        account.data["cooldown"][pid] = time.time() + 3600
        await self.finish_prompt(account, client, pid)
        action = self.cfg["timeout_action" if expired else "fail_action"]
        await self.dispose(account, client, user, entry["mid"], action, None, [reason])

    async def dispose(self, account, client, user, mid, action, score, reasons):
        pid = str(user.id)
        if not self.active or account.allowed(pid) or official(user):
            return
        if action not in ACTIONS:
            action = "record"
        account.data["handled"][f"{pid}:{mid}"] = True
        # 连续刷屏、验证失败后的追发只改变一次会话状态。逐条清理仍以消息 ID 为准。
        if action in {"mute", "archive", "block"}:
            key = f"{pid}:{action}"
            if account.data["cooldown"].get(key, 0) > time.time():
                await account.save()
                return
            account.data["cooldown"][key] = time.time() + 60
        await account.save()
        result = ACTIONS[action]
        category = "observe" if action == "record" else "intercept"
        if category == "intercept":
            try:
                if account.pause_until > time.time():
                    raise RuntimeError("限频中")
                await apply_action(account, client, user, mid, action)
            except Exception as exc:
                pause(account, exc)
                category, result = "error", result + "未完成"
            else:
                account.count("intercept", pid)
                if action in {"block", "block_clear"}:
                    account.count("block", pid)
                if action == "archive":
                    account.count("archive", pid)
        account.record(pid, display(user), score, reasons, result, category)
        await account.save()
        if category != "observe" and self.cfg["notify"]:
            await self.ctx.notify(f"私聊防护 · {result}\n账号 {account.uid} · 用户 {pid}\n{'、'.join(reasons)}",
                                  category="私聊防护", count_activity=False)

    async def expire(self, account, pid, prompt_id):
        entry = account.data["pending"].get(pid)
        if not entry or entry["prompt"] != prompt_id or entry["until"] > time.time():
            return
        if time.time() - entry["until"] > 600:
            account.data["pending"].pop(pid, None)
            await account.save()
            return
        client = find_client(self.ctx, account.uid)
        key = account.uid, pid
        if key in self.busy or not client or account.pause_until > time.time():
            return
        self.busy.add(key)
        try:
            user = await identity(client, pid)
            trusted, _ = await exempt(account, client, user, entry["mid"], self.command)
            if trusted or time.time() - entry["until"] > 300:
                await self.finish_prompt(account, client, pid)
                return
            await self.reject(account, client, user, entry, expired=True)
        except Exception as exc:
            pause(account, exc)
        finally:
            self.busy.discard(key)

    async def deadlines(self):
        """每个实例只等最近一个到期时间。无待验证用户时由新题唤醒。"""
        while self.active:
            self.wake.clear()
            due = [(max(e["until"], e.get("retry", 0), a.pause_until), a, pid, e)
                   for a in self.accounts.values() for pid, e in a.data["pending"].items()]
            if not due:
                await self.wake.wait()
                continue
            deadline, account, pid, entry = min(due, key=lambda item: item[0])
            delay = deadline - time.time()
            if delay > 0:
                try:
                    await asyncio.wait_for(self.wake.wait(), delay)
                except asyncio.TimeoutError:
                    pass
                continue
            # 限制查不到身份或临时离线时的重试，避免过期后忙循环。
            entry["retry"] = time.time() + 60
            self.enqueue(account, lambda a=account, p=pid, n=entry["prompt"]: self.expire(a, p, n))

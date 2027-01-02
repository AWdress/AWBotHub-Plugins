"""只处理未命中信任规则的私聊。消息正文仅用于本次判定。"""
import re
import time
import unicodedata
from collections import OrderedDict

# Telegram Notifications & Verification Codes (TDLib UserManager).
SERVICE_IDS = {777000, 489000}
HIDDEN = re.compile(r"[\u00ad\u034f\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
URL = re.compile(r"(?:https?://|www\.|tg://|(?<![\w.])(?:[a-z0-9-]+\.)+(?:com|net|org|cn|io|me|cc|xyz|top|vip|app|co|link|club|ly)\b)", re.I)
INVITE = re.compile(r"(?:\b(?:t\.me|telegram\.(?:me|dog))/[+\w]|tg://(?:join|resolve)\?)", re.I)
DANGER = re.compile(r"\.(?:apk|exe|scr|msi|bat|cmd|ps1|vbs|lnk|com|jar|dmg)(?:[\s.]*$)", re.I)
SPLIT = re.compile(r"[\s._·•|~\-/]+")
STRONG = ("刷单返利", "高薪兼职", "日赚千元", "日结工资", "稳赚不赔", "博彩", "真人娱乐城",
          "包赢包赚", "免费领币", "投资返利", "充值返利", "裸聊", "同城约炮", "代开发票", "跑分洗钱")
WEAK = ("兼职", "返利", "日结", "投注", "代投", "加我领取", "内部福利", "投资群", "扫码进群", "入金")
CARD_PROMO = re.compile(r"(?:源头|批发|出售|低价|代理|直供).{0,14}(?:官?key|ai产品|api|账号|会员)"
                        r"|(?:主页|看简介|点头像).{0,8}(?:万人社区|进群|加群|领取|福利|购买)")


def normalize(text):
    return HIDDEN.sub("", unicodedata.normalize("NFKC", text or "")).casefold()


def card_name(msg):
    # 仅使用展示名。名片的 user_id、电话和 vCard 均不参与身份或信任判断。
    card = getattr(msg, "contact", None)
    return " ".join(filter(None, (card.first_name, card.last_name))) if card else ""


def official(user):
    return bool(user.id in SERVICE_IDS or getattr(user, "is_self", False)
                or getattr(user, "support", False)
                or (getattr(user, "bot", False) and getattr(user, "verified", False)))


def flagged(user):
    return bool(getattr(user, "scam", False) or getattr(user, "fake", False))


def personal(message, auto_ids, command):
    """仅把可确认的普通本人消息作为历史往来依据。"""
    if not getattr(message, "out", False) or str(message.id) in auto_ids:
        return False
    if any(getattr(message, key, None) for key in (
            "action", "via_bot_id", "via_business_bot_id", "offline", "from_scheduled")):
        return False
    text = getattr(message, "raw_text", "") or ""
    return not command.fullmatch(text) and not text.startswith("私聊安全验证\n")


def history(messages, current, auto_ids, command):
    """按时间识别最早的有效方向。长历史无法排除既有往来时跳过本轮。"""
    outgoing = incoming = False
    first_out = None
    for msg in messages:  # Telegram 默认倒序
        if getattr(msg, "action", None):
            continue
        if msg.id == current:
            # 等待验证期间本人已经回复了最初的来信，即使没有更早的私聊也算双向。
            if outgoing:
                incoming = True
                first_out = False
            continue
        if getattr(msg, "out", False):
            if not personal(msg, auto_ids, command):
                continue
            outgoing = True
            first_out = True
        else:
            incoming = True
            first_out = False
    return outgoing and incoming, first_out, len(messages) >= 101


class Detector:
    def __init__(self, cfg):
        self.rules = set(cfg["rules"])
        extra = re.split(r"[\n,，;；]", cfg["words"][:4000])
        self.keywords = STRONG + tuple(SPLIT.sub("", normalize(w)) for w in extra if w.strip())
        self.recent = OrderedDict()

    def inspect(self, user, msg, *, first=False, edited=False):
        rules = self.rules
        raw = getattr(msg, "raw_text", "") or ""
        card = card_name(msg)
        if card:
            raw = (raw + " " + card).strip()
        text = normalize(raw)
        compact = SPLIT.sub("", text)
        hits = {}

        def keyword(value):
            return any(word and word in value for word in self.keywords)

        if "risk" in rules and flagged(user):
            hits["诈骗或仿冒标记"] = 100
        if "words" in rules:
            if card and (CARD_PROMO.search(compact) or keyword(compact)):
                hits["推广名片"] = 60
            elif keyword(compact):
                hits["广告关键词"] = 50
            elif any(word in compact for word in WEAK):
                hits["可疑关键词"] = 20
        if "name" in rules:
            name = "".join(getattr(user, k, "") or "" for k in ("first_name", "last_name", "username"))
            if keyword(SPLIT.sub("", normalize(name))):
                hits["昵称广告"] = 30

        # 链接类仅取最高分，TG 实体中隐藏的网址也参与判断。
        targets = [e.url for e in (getattr(msg, "entities", None) or []) if getattr(e, "url", None)]
        urls = " ".join([text, *map(normalize, targets)])
        if targets and "hidden" in rules:
            hits["隐藏链接"] = 40
        elif "links" in rules:
            if INVITE.search(urls):
                hits["Telegram 邀请链接"] = 40
            elif URL.search(urls):
                hits["外部网址"] = 25
        if "unicode" in rules and (HIDDEN.search(raw) or (compact != text and keyword(compact) and not keyword(text))):
            hits["字符混淆"] = 20
        if "mentions" in rules and len(set(re.findall(r"@[a-z0-9_]{4,32}", text))) >= 3:
            hits["大量用户名"] = 30
        if "forward" in rules and getattr(msg, "fwd_from", None):
            hits["转发消息"] = 30
        if "media" in rules and first and not raw.strip() and (getattr(msg, "photo", None) or getattr(msg, "video", None)):
            hits["首次纯媒体"] = 30
        if "file" in rules:
            file = getattr(msg, "file", None)
            if DANGER.search(normalize(getattr(file, "name", ""))) or getattr(file, "mime_type", "") in {
                    "application/vnd.android.package-archive", "application/x-msdownload", "application/x-dosexec"}:
                hits["高风险文件"] = 70

        now = time.monotonic()
        recent = self.recent.pop(user.id, [])
        recent = [row for row in recent if now - row[0] <= 15]
        group = getattr(msg, "grouped_id", None)
        if not edited and not any(row[1] == msg.id or (group and row[3] == group) for row in recent):
            # 进程内短时指纹，不存原文。相册只计一次。
            digest = hash(compact) if compact else None
            recent.append((now, msg.id, digest, group))
            if "repeat" in rules and digest and sum(row[2] == digest for row in recent) >= 3:
                hits["重复消息"] = 40
            if "burst" in rules and sum(now - row[0] <= 10 for row in recent) >= 5:
                hits["连续刷屏"] = 50
        self.recent[user.id] = recent[-20:]
        while len(self.recent) > 1024:
            self.recent.popitem(last=False)
        return sum(hits.values()), list(hits)

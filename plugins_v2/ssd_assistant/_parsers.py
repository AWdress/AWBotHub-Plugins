"""SSD 消息的只读解析；调用方必须先核实官方发送者和群组。"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
import unicodedata


BOT_ID = 752250569
GROUPS = (-1002014253433, -1001173590111)
_NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
_IDENTITIES = {"MessageEntityMentionName", "InputMessageEntityMentionName",
               "MessageEntityTextUrl", "MessageEntityMention"}


def raw_text(message) -> str:
    for name in ("raw_text", "message", "text", "caption"):
        value = getattr(message, name, None)
        if isinstance(value, str) and value:
            return value
    return ""


@dataclass(frozen=True)
class Lottery:
    lottery_id: str
    code: str


def parse_lottery(message) -> Lottery | None:
    text = raw_text(message)
    if not text or len(text) > 16000:
        return None
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or not re.fullmatch(r"🎁\ufe0f?\s*.+的抽奖(?:\s*[·•]\s*进行中)?", lines[0]):
        return None
    if any(marker in text for marker in (
        "已开奖", "开奖完成", "中奖名单", "抽奖结束", "已取消", "活动结束", "已结束", "已过期",
    )):
        return None
    # 新版把开奖条件、参与方式和底部 ID 合到标题行。只拆结构分隔符，
    # 不拆介绍、奖品或口令中的中点，也不把复制按钮当成参与动作。
    fields = []
    for line in lines[1:]:
        inline = re.fullmatch(r"(开奖|参与|已参与\s*[0-9]+\s*人)\s*[·•]\s*(.+)", line)
        if inline:
            fields.extend(inline.groups())
        else:
            fields.append(line)
    if any(fields.count(title) != 1 for title in ("奖品", "开奖", "参与")):
        return None
    join = fields.index("参与")
    if not fields.index("奖品") < fields.index("开奖") < join or join + 1 >= len(fields):
        return None
    ids = [line for line in fields if re.match(r"ID\s*[:：]", line)]
    if len(ids) != 1 or not (identifier := re.fullmatch(r"ID\s*[:：]\s*([A-Fa-f0-9]{8})", ids[0])):
        return None
    if not any(re.fullmatch(r"已参与\s*[0-9]+\s*人", line) for line in fields[join + 2:]):
        return None
    if sum(line.startswith("发送口令") for line in fields) != 1:
        return None
    match = re.fullmatch(
        r'发送口令\s*(?:「([^「」]{1,128})」|“([^“”]{1,128})”|"([^"]{1,128})")\s*参与[。.]?',
        fields[join + 1],
    )
    if not match:
        return None
    code = next(part for part in match.groups() if part)
    # 不改写口令来规避命令：带斜杠或控制字符的口令保守跳过。
    candidate = "".join(ch for ch in code if unicodedata.category(ch) != "Cf").strip()
    if (not candidate or candidate.startswith(("/", "／"))
            or re.fullmatch(r"\+\s*[0-9]+(?:\.[0-9]+)?(?:\s*-\s*[0-9]+(?:\.[0-9]+)?)?", candidate.strip())
            or any(ord(char) < 32 or ord(char) == 127 for char in code)):
        return None
    return Lottery(identifier[1].upper(), code)


def transfer_request(message) -> tuple[Decimal, Decimal] | None:
    text = raw_text(message).strip()
    if len(text) > 180:
        return None
    match = re.fullmatch(r"\+\s*([0-9]+(?:\.[0-9]+)?)(?:\s*-\s*([0-9]+(?:\.[0-9]+)?))?", text)
    if match is None:
        return None
    try:
        lower = Decimal(match[1])
        upper = Decimal(match[2] or match[1])
        return (lower, upper) if lower.is_finite() and upper.is_finite() and 0 < lower <= upper else None
    except InvalidOperation:
        return None


def keyboard(message) -> list[list]:
    markup = getattr(message, "reply_markup", None)
    if markup is None:
        return []
    rows = getattr(markup, "inline_keyboard", None)
    if rows is None:
        rows = [getattr(row, "buttons", ()) for row in getattr(markup, "rows", ()) or ()]
    return [list(row or ()) for row in rows or ()]


def button_url(button):
    return getattr(button, "url", None) or getattr(getattr(button, "type", None), "url", None)


def callback_data(button):
    """Old raw/MessageButton callbacks and the new typed inline TL schema."""
    if button_url(button):
        return None
    kind = getattr(button, "type", None)
    if kind is not None:
        if type(kind).__name__ != "InlineButtonTypeCallback":
            return None
        data = getattr(kind, "data", None)
    else:
        data = getattr(button, "data", None)
    return data if isinstance(data, bytes) and 1 <= len(data) <= 64 else None


def confirmation_button(message, mode: str) -> tuple[int, int] | None:
    if mode not in ("once", "5min"):
        return None
    found = []
    for row_index, row in enumerate(keyboard(message)):
        for col_index, button in enumerate(row):
            label = "".join(char for char in str(getattr(button, "text", "") or "")
                            if not char.isspace() and unicodedata.category(char) != "Cf").lower()
            if (callback_data(button) is None
                    or any(word in label for word in (
                        "取消", "返回", "拒绝", "不确认", "不确定", "暂不", "放弃", "cancel",
                        "notconfirm", "donotconfirm", "don'tconfirm", "don’tconfirm",
                    ))):
                continue
            five = any(word in label for word in ("5分钟", "五分钟", "5min"))
            confirm = any(word in label for word in ("确认", "确定", "confirm"))
            bare = re.sub(r"^[\W_]+|[\W_]+$", "", label)
            once_label = re.sub(r"[()（）]", "", bare)
            once = once_label in ("确认", "确定", "确认转账", "确定转账",
                                  "确认once", "确定once", "confirmonce", "confirmtransferonce") or any(
                word in label for word in ("仅此", "本次", "一次", "单次")
            )
            if confirm and ((mode == "5min" and five) or (mode == "once" and once and not five)):
                found.append((row_index, col_index))
    return found[0] if len(found) == 1 else None


def _status_text(message):
    """Exclude Telegram identity spans, not arbitrary formatted/linked statuses.

    Entity offsets use UTF-16 units. Malformed spans are never used to hide
    terminal words. A nickname is not the transfer's state.
    """
    text = raw_text(message)
    encoded = text.encode("utf-16-le")
    raw = encoded
    for entity in getattr(message, "entities", None) or ():
        kind = type(entity).__name__
        if kind not in _IDENTITIES:
            continue
        if kind == "MessageEntityTextUrl" and not re.fullmatch(
            r"tg://user\?id=[1-9][0-9]*", str(getattr(entity, "url", ""))
        ):
            continue
        offset, length = getattr(entity, "offset", None), getattr(entity, "length", None)
        if (type(offset) is not int or type(length) is not int
                or offset < 0 or length <= 0 or offset + length > len(raw) // 2):
            continue
        start, end = offset * 2, (offset + length) * 2
        try:
            encoded[:start].decode("utf-16-le")
            encoded[start:end].decode("utf-16-le")
            encoded[end:].decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        raw = raw[:start] + b" \x00" * length + raw[end:]
    return raw.decode("utf-16-le")


def confirmation_pending(message) -> bool:
    if raw_text(message).lstrip().startswith("🎁"):
        return False
    text = _status_text(message)
    if any(word in text for word in (
        "失败", "错误", "余额不足", "已取消", "取消成功", "转账成功", "转赠成功",
        "转账完成", "转赠完成", "已成功",
    )):
        return False
    pending = any(word in text for word in (
        "请确认转账", "请确认你的转账", "确认你的转账", "转账金额过大", "转账金额较大",
    ))
    buttons = any(confirmation_button(message, mode) is not None for mode in ("once", "5min"))
    # The official preview now also starts with 💸. Only the explicit preview
    # plus a known callback can override that prefix; success/yue is not one.
    if text.lstrip().startswith("💸"):
        return pending and buttons
    return pending or buttons


def confirmation_amount(message) -> Decimal | None:
    """只取唯一的“转出金额”字段，不误用税费、到账额或昵称数字。"""
    text = raw_text(message)
    fields = [line for line in re.finditer(r"[^\r\n]+", text)
              if re.match(r"\s*转出金额(?=[:：\s]|$)", line.group())]
    if len(fields) != 1:
        return None
    field = fields[0]
    # 仅完整新版确认卡允许金额与单位紧挨，旧版单独字段仍要求分隔。
    card = (re.match(r"\s*💸\ufe0f?\s*请确认转账\s*$", text, re.M)
            and re.search(r"^\s*预计税费\s*[:：]", text, re.M)
            and re.search(r"^\s*预计到账\s*[:：]", text, re.M))
    unit = r"\s*茉莉" if card else r"\s+茉莉"
    match = re.fullmatch(r"\s*转出金额\s*[:：]\s*(" + _NUMBER
                         + ")" + unit + r"[。.]?\s*", field.group())
    if match is None:
        return None
    start = len(text[:field.start()].encode("utf-16-le")) // 2
    end = start + len(field.group().encode("utf-16-le")) // 2
    for entity in getattr(message, "entities", None) or ():
        if type(entity).__name__ not in _IDENTITIES:
            continue
        offset, length = getattr(entity, "offset", None), getattr(entity, "length", None)
        if (type(offset) is not int or type(length) is not int or offset < 0 or length <= 0
                or offset < end and start < offset + length):
            return None
    try:
        amount = Decimal(match[1].replace(",", ""))
        return amount if amount.is_finite() and amount > 0 else None
    except InvalidOperation:
        return None

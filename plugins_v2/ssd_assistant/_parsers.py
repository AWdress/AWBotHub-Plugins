"""SSD 消息的只读解析；调用方必须先核实官方发送者和群组。"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
import unicodedata

from ._ssd_rich import content, get_activity_photo, keyboard


BOT_ID = 752250569
GROUPS = (-1002014253433, -1001173590111)
_NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
_IDENTITIES = {"MessageEntityMentionName", "InputMessageEntityMentionName",
               "MessageEntityTextUrl", "MessageEntityMention"}
_SEPARATORS = str.maketrans({ch: " " for ch in "\u200b\u200e\u200f\u2060\u2063\ufeff"})


def _layout(line):
    # Telegram 客户端不显示这些分隔符。仅处理卡片排版，保留引号中的原口令。
    if "发送口令" in line:
        quoted = re.search(r'「[^」]*」|“[^”]*”|"[^"]*"', line)
        if quoted:
            return (line[:quoted.start()].translate(_SEPARATORS) + quoted[0]
                    + line[quoted.end():].translate(_SEPARATORS))
    return line.translate(_SEPARATORS)


def raw_text(message) -> str:
    return content(message).text


@dataclass(frozen=True)
class Choice:
    label: str
    code: str = ""
    callback: bytes | None = None


@dataclass(frozen=True)
class Challenge:
    mode: str
    prompt: str
    options: tuple[Choice, ...]
    image_id: int | None = None


@dataclass(frozen=True)
class Lottery:
    lottery_id: str
    code: str
    callback: bytes | None = None
    challenge: Challenge | None = None


@dataclass(frozen=True)
class Redpack:
    redpack_id: str
    code: str
    callback: bytes | None = None
    challenge: Challenge | None = None


def slash_prefixed(text):
    """识别命令前缀，不改写原文；空白或不可见格式字符不能绕过检查。"""
    candidate = "".join(ch for ch in text if unicodedata.category(ch) != "Cf").lstrip()
    return candidate.startswith(("/", "／"))


def _safe_code(code):
    """检查原始口令，但不改写它，不引入零宽字符或转账指令。"""
    candidate = "".join(ch for ch in code if unicodedata.category(ch) != "Cf").strip()
    return bool(candidate and not slash_prefixed(code)
                and not re.fullmatch(r"\+\s*[0-9]+(?:\.[0-9]+)?(?:\s*-\s*[0-9]+(?:\.[0-9]+)?)?", candidate)
                and not any(ord(char) < 32 or ord(char) == 127 for char in code))


def _without_deleted_quote(lines):
    # 官方卡片可能回复一条已删除的消息；仅接受这个明确、单行的引用占位。
    if lines and lines[0] in ("消息已删除", "> 消息已删除", "已删除消息", "> 已删除消息"):
        return lines[1:]
    return lines


def _command_quote(text):
    quoted = [line.strip() for line in text.splitlines() if line.strip()]
    request = r"/[A-Za-z0-9_]{1,32}(?:@[A-Za-z][A-Za-z0-9_]{4,31})?(?:[ \t]+[^\x00-\x1f\x7f]{1,128})?"
    return (1 <= len(quoted) <= 2 and sum(bool(re.fullmatch(request, line)) for line in quoted) == 1
            and not any(len(line) > 160 or line.startswith("/") and not re.fullmatch(request, line)
                        for line in quoted))


def _activity_text(message):
    """仅剥离明确前置引用中的 Telegram 命令，不执行引用或从普通正文猜测删除行。"""
    body = content(message)
    blocks = getattr(getattr(message, "rich_message", None), "blocks", None)
    if blocks and len(blocks) >= 2 and type(blocks[0]).__name__ in (
        "PageBlockBlockquote", "PageBlockBlockquoteBlocks", "PageBlockPullquote",
    ):
        from ._ssd_rich import _render
        remainder = _render(blocks[1:]).text
        if _command_quote(_render(blocks[:1]).text) and re.match(r"\s*(?:🧧|🎁)", remainder):
            return remainder
        return body.text
    encoded = body.text.encode("utf-16-le")
    matches = []
    for entity in body.entities:
        if type(entity).__name__ != "MessageEntityBlockquote":
            continue
        offset, length = getattr(entity, "offset", None), getattr(entity, "length", None)
        if (type(offset) is not int or type(length) is not int or offset < 0 or length <= 0
                or offset + length > len(encoded) // 2):
            continue
        try:
            before = encoded[:offset * 2].decode("utf-16-le")
            quoted = encoded[offset * 2:(offset + length) * 2].decode("utf-16-le")
            remainder = encoded[(offset + length) * 2:].decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        if (not before.strip() and _command_quote(quoted)
                and (quoted.endswith(("\n", "\r")) or remainder.startswith(("\n", "\r")))
                and re.match(r"\s*(?:🧧|🎁)", remainder)):
            matches.append(remainder)
    return matches[0] if len(matches) == 1 else body.text


def _participation_callback(message, label):
    candidates = [callback_data(button) for row in keyboard(message) for button in row
                  if "".join(char for char in str(getattr(button, "text", "") or "")
                             if not char.isspace() and unicodedata.category(char) != "Cf") == label]
    return candidates[0] if len(candidates) == 1 else None


def _choice_label(value):
    return "".join(char for char in str(value or "")
                   if not char.isspace() and unicodedata.category(char) != "Cf" and char != "\ufe0f")


def _copy_payload(button):
    """复制按钮只读取 payload，绝不把它当作远端点击动作。"""
    if button_url(button):
        return None
    kind = getattr(button, "type", None)
    if kind is not None:
        if type(kind).__name__ != "InlineButtonTypeCopy":
            return None
        value = getattr(kind, "copy_text", None)
    else:
        raw = getattr(button, "button", button)
        if type(raw).__name__ != "KeyboardButtonCopy":
            return None
        value = getattr(raw, "copy_text", None)
    return value if isinstance(value, str) and 1 <= len(value) <= 128 and _safe_code(value) else None


def _activity_choices(message):
    buttons = [button for row in keyboard(message) for button in row]
    if not 2 <= len(buttons) <= 8:
        return None
    options = []
    for button in buttons:
        label = str(getattr(button, "text", "") or "").strip()
        code, callback = _copy_payload(button), callback_data(button)
        if (not label or len(label) > 80 or any(ord(char) < 32 for char in label)
                or (code is None) == (callback is None)):
            return None
        options.append(Choice(label, code or "", callback))
    if (len({_choice_label(option.label) for option in options}) != len(options)
            or len({(option.code, option.callback) for option in options}) != len(options)
            or len({option.callback is not None for option in options}) != 1):
        return None
    return tuple(options)


def _choice_activity(message, text):
    """返回已明示的唯一选择或需受控识别的挑战；未声明选择玩法不猜测。"""
    targets = re.findall(r"(?m)^\s*(?:👉\ufe0f?\s*)?正确图标\s*[:：]\s*【([^【】\r\n]{1,80})】[^\r\n]*$", text)
    riddles = re.findall(r"(?m)^\s*(?:👉\ufe0f?\s*)?请点下方对应图标\s*[:：]\s*【([^【】\r\n]{1,180})】[^\r\n]*$", text)
    image_lines = [line.strip() for line in text.splitlines()
                   if re.match(r"\s*(?:👉\ufe0f?\s*)?请看上方图片[，,]\s*点对应图标复制真口令", line)]
    modes = bool(targets) + bool(riddles) + bool(image_lines)
    if (modes != 1 or max(len(targets), len(riddles), len(image_lines)) != 1
            or text.count("正确图标") != len(targets)
            or text.count("请点下方对应图标") != len(riddles)
            or text.count("请看上方图片") != len(image_lines)):
        return None
    options = _activity_choices(message)
    if options is None:
        return None
    if targets:
        matches = [option for option in options if _choice_label(option.label) == _choice_label(targets[0])]
        return matches[0] if len(matches) == 1 else None
    if riddles:
        if not all(option.callback is not None for option in options):
            return None
        return Challenge("riddle", riddles[0].strip(), options)
    photo = get_activity_photo(message)
    if photo is None or not all(option.code for option in options):
        return None
    return Challenge("image", image_lines[0], options, photo.id)


def is_command_message(message):
    # 仅检查实际正文；明确的引用命令已由 _activity_text 剥离，绝不执行引用内容。
    return slash_prefixed(_activity_text(message))


def parse_lottery(message) -> Lottery | None:
    text = _activity_text(message)
    if not text or len(text) > 16000:
        return None
    lines = _without_deleted_quote([value for line in text.splitlines() if (value := _layout(line).strip())])
    if not lines or not re.fullmatch(r"🎁\ufe0f?\s*.+的抽奖(?:\s*[·•・]\s*进行中)?", lines[0]):
        return None
    if any(marker in text for marker in (
        "已开奖", "开奖完成", "中奖名单", "抽奖结束", "已取消", "活动结束", "已结束", "已过期",
    )):
        return None
    # 新版把开奖条件、参与方式和底部 ID 合到标题行。只拆结构分隔符，
    # 不拆介绍、奖品或口令中的中点，也不把复制按钮当成参与动作。
    fields = []
    for line in lines[1:]:
        inline = re.fullmatch(r"(开奖|参与|已参与\s*[0-9]+\s*人)\s*[·•・:：]\s*(.+)", line)
        if inline is None:
            inline = re.fullmatch(r"(参与)\s+(👉\ufe0f?\s*正确图标\s*[:：].+)", line)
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
    participation = fields[join + 1]
    markers = ("正确图标", "请看上方图片", "请点下方对应图标")
    selected = (_choice_activity(message, participation)
                if all(text.count(marker) == participation.count(marker) for marker in markers) else None)
    if selected is not None:
        if any(re.match(r"(?:发送口令|口令\s*[:：])", field) for field in fields):
            return None
        if isinstance(selected, Challenge):
            return Lottery(identifier[1].upper(), "", challenge=selected)
        return Lottery(identifier[1].upper(), selected.code, selected.callback)
    if "正确图标" in text or "请看上方图片" in text or "请点下方对应图标" in text:
        return None
    if re.fullmatch(r"点击下方按钮参与[。.]?", fields[join + 1]):
        if any(line.startswith("发送口令") for line in fields):
            return None
        callback = _participation_callback(message, "参与抽奖")
        if callback is None:
            return None
        return Lottery(identifier[1].upper(), "", callback)
    if sum(line.startswith("发送口令") for line in fields) != 1:
        return None
    match = re.fullmatch(
        r'发送口令\s*(?:「([^「」]{1,128})」|“([^“”]{1,128})”|"([^"]{1,128})")\s*参与[。.]?',
        fields[join + 1],
    )
    if not match:
        return None
    code = next(part for part in match.groups() if part)
    if not _safe_code(code):
        return None
    return Lottery(identifier[1].upper(), code)


def parse_redpack(message) -> Redpack | None:
    text = _activity_text(message)
    if not text or len(text) > 16000:
        return None
    # 布局可以标准化，口令字段必须从原行提取，不能吞掉其标点或空格。
    lines = _without_deleted_quote([line.strip() for line in text.splitlines() if line.strip()])
    if not lines or not (title := re.fullmatch(
        r"🧧\ufe0f?\s*.+的(普通|拼手气|口令|口令拼手气)红包\s*[·•・]\s*进行中", _layout(lines[0]),
    )):
        return None
    if any(marker in text for marker in (
        "已领完", "已抢完", "已结束", "已过期", "已取消", "活动结束", "领取结束", "红包结束",
    )):
        return None
    fields = {}
    for line in lines[1:]:
        match = re.match(r"(总额|可领|口令|ID)\s*[:：]", _layout(line))
        if match:
            name = match[1]
            if name in fields:
                return None
            fields[name] = line
    has_code = title[1].startswith("口令")
    selected = _choice_activity(message, "\n".join(lines[1:]))
    challenge = selected if isinstance(selected, Challenge) else None
    new_mode = selected is not None
    required = {"总额", "可领"}
    allowed = required | {"ID", "口令"}
    if (not required <= set(fields) or not set(fields) <= allowed
            or not new_mode and set(fields) != (allowed if has_code else required | {"ID"})):
        return None
    total = re.fullmatch(r"总额\s*[:：]\s*(" + _NUMBER
                         + r")\s*茉莉(?:\s*[（(][^（）()\r\n]{1,20}[）)])?"
                         + (r"(?:\s*[·•・]\s*([0-9]+)\s*份)?" if challenge else r"\s*[·•・]\s*([0-9]+)\s*份"),
                         _layout(fields["总额"]))
    remaining = re.fullmatch(r"可领\s*[:：]\s*(" + _NUMBER
                             + r")\s*茉莉\s*/\s*([0-9]+)\s*份", _layout(fields["可领"]))
    identifier = re.fullmatch(r"ID\s*[:：]\s*([A-Fa-f0-9]{12})", _layout(fields.get("ID", "")))
    if "ID" in fields and identifier is None:
        return None
    if identifier:
        activity_id = identifier[1].upper()
    elif challenge and type(getattr(message, "id", None)) is int and message.id > 0:
        activity_id = f"M{message.id}"
    else:
        return None
    if not (total and remaining):
        return None
    total_amount = Decimal(total[1].replace(",", ""))
    remaining_amount = Decimal(remaining[1].replace(",", ""))
    if (not 0 < remaining_amount <= total_amount or not 0 < int(remaining[2])
            or total[2] is not None and not int(remaining[2]) <= int(total[2])):
        return None
    if new_mode:
        if "发送口令" in text:
            return None
        instruction = fields.get("口令")
        if instruction is not None:
            payload = re.fullmatch(r"口令\s*[:：][ \t]*(.{1,128})", instruction)
            if payload is None:
                return None
            if challenge and challenge.mode == "image":
                if not re.fullmatch(r"看上方图片[，,]\s*点对应按钮一键复制[。.]?", payload[1]):
                    return None
            elif isinstance(selected, Choice):
                target = re.fullmatch(r"点下方【([^【】\r\n]{1,80})】\s*一键复制[。.]?", payload[1])
                if target is None or _choice_label(target[1]) != _choice_label(selected.label):
                    return None
            else:
                return None
        elif has_code:
            return None
        if challenge is not None:
            return Redpack(activity_id, "", challenge=challenge)
        return Redpack(activity_id, selected.code, selected.callback)
    if "正确图标" in text or "请看上方图片" in text or "请点下方对应图标" in text:
        return None
    if has_code:
        code = re.fullmatch(r"口令\s*[:：][ \t]*(.{1,128})", fields["口令"])
        if (not code or not _safe_code(code[1])
                or not any(re.fullmatch(r"在群里发送完整口令就能领取[。.]?", _layout(line)) for line in lines[1:])):
            return None
        return Redpack(identifier[1].upper(), code[1])
    if not any(re.fullmatch(r"(?:点|点击)下方按钮领取[。.]?", _layout(line)) for line in lines[1:]):
        return None
    callback = _participation_callback(message, "领取红包")
    return Redpack(identifier[1].upper(), "", callback) if callback is not None else None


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


def button_url(button):
    return getattr(button, "url", None) or getattr(getattr(button, "type", None), "url", None)


def callback_data(button):
    """Old raw/MessageButton callbacks and the new typed inline TL schema."""
    if button_url(button):
        return None
    kind = getattr(button, "type", None)
    if kind is not None:
        if type(kind).__name__ != "InlineButtonTypeCallback" or getattr(kind, "requires_password", False):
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
    text, entities, _ = content(message)
    encoded = text.encode("utf-16-le")
    raw = encoded
    for entity in entities:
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
    return raw.decode("utf-16-le").translate(_SEPARATORS)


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
    if text.lstrip().startswith("💸") or getattr(message, "rich_message", None) is not None:
        return pending and buttons
    return pending or buttons


def confirmation_amount(message) -> Decimal | None:
    """只取唯一的“转出金额”字段，不误用税费、到账额或昵称数字。"""
    text, entities, _ = content(message)
    # 每个替换字符都占一个 UTF-16 单元，用户实体位置保持有效。
    text = text.translate(_SEPARATORS)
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
    for entity in entities:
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

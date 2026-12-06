"""Single-message Telegram posters, kept local for independent installation.

Only local preparation may degrade. Never retry a network send/edit: an error
or a missing receipt may mean Telegram already accepted the message.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
from typing import Any

_CAPTION_BYTES = 1024  # Conservative for Bots, ordinary users and Premium alike.
_MAX_INPUT = 1_000_000  # Includes escaped 1000-winner names, not bitmap pixels.
_GATE = asyncio.Semaphore(2)
_ASSETS = Path(__file__).with_name("_poster_assets")
_THEMES = {
    "red": ("#982c3e", "#fff1db", "#d9a98d"),
    "gold": ("#243d5f", "#f8edcf", "#a9bcd1"),
    "lottery": ("#243d5f", "#f8edcf", "#a9bcd1"),
    "green": ("#27564e", "#eff3d9", "#adc6b6"),
    "bean": ("#27564e", "#eff3d9", "#adc6b6"),
    "indigo": ("#3b466f", "#f4efdf", "#b2bddb"),
    "sugar": ("#3b466f", "#f4efdf", "#b2bddb"),
    "amber": ("#695033", "#fff2db", "#d9c3a4"),
    "blue": ("#243d5f", "#f8edcf", "#a9bcd1"),
}


class PosterCapacityError(ValueError):
    """Required copyable actions cannot fit safely in one photo caption."""


def _fits(value, limit=_CAPTION_BYTES):
    # Also bound serialized markup. This is stricter than Telegram's visible
    # UTF-16 limit, but avoids capability checks and a second network attempt.
    return len(value.encode("utf-8")) <= limit and len(value.encode("utf-16-le")) // 2 <= limit


def _identity_link(href):
    return bool(re.match(r"^tg://(?:user\?id=|openmessage\?user_id=)", href, re.I)
                or re.fullmatch(r"https?://(?:t\.me|telegram\.me)/[a-zA-Z0-9_]+/?", href, re.I))


class _HTML(HTMLParser):
    """Balanced caption HTML, readable source for counting, copyable actions."""
    _style = {"strong": "b", "em": "i", "del": "s", "strike": "s"}
    _safe = {"b", "i", "u", "s", "pre", "code", "blockquote", "a"}
    _block = {"p", "div", "section", "article", "ul", "ol", "li", "tr", "table", "caption"}
    _hidden = {"script", "style", "iframe", "object", "svg", "math"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.plain, self.stack, self.actions = [], [], [], []
        self.hidden = 0
        self.cell = 0
        self.rows = []
        self._row = None

    def newline(self):
        self.out.append("\n")
        self.plain.append("\n")

    def handle_starttag(self, tag, attrs):
        if tag in self._hidden:
            self.hidden += 1
        if self.hidden:
            return
        original = tag
        if tag == "br":
            self.newline()
            return
        if tag in self._block or re.fullmatch(r"h[1-6]", tag):
            self.newline()
        if tag == "tr":
            self.cell = 0
            self._row = {"start": len(self.plain), "data": False, "header": False}
        elif tag in {"th", "td"}:
            if self._row is not None:
                self._row["data" if tag == "td" else "header"] = True
            if self.cell:
                self.handle_data(" · ")
            self.cell += 1
        elif tag == "li":
            self.handle_data("• ")
        if re.fullmatch(r"h[1-6]", tag) or tag == "th":
            tag = "b"
        tag = self._style.get(tag, tag)
        if tag not in self._safe or len(self.stack) >= 16:
            return
        attrs = dict(attrs)
        href = str(attrs.get("href") or "") if tag == "a" else ""
        if tag == "a" and not re.match(r"^(?:https?://|tg://|mailto:)", href, re.I):
            return
        markup = '<a href="' + escape(href, quote=True) + '">' if tag == "a" else "<" + tag + ">"
        self.out.append(markup)
        self.stack.append((original, tag, href, len(self.out) - 1, len(self.plain)))

    def handle_endtag(self, original):
        if self.hidden:
            if original in self._hidden:
                self.hidden -= 1
            return
        indexes = [i for i, row in enumerate(self.stack) if row[0] == original]
        if indexes:
            index = indexes[-1]
            for _, tag, href, start, plain_start in reversed(self.stack[index:]):
                self.out.append("</" + tag + ">")
                outer_copy = any(row[1] in {"code", "pre"} for row in self.stack[:index])
                if (tag in {"code", "pre"} and not outer_copy) or (tag == "a" and not _identity_link(href)):
                    action = "".join(self.out[start:])
                    if action not in self.actions:
                        self.actions.append(action)
                if href and not _identity_link(href) and href != "".join(self.plain[plain_start:]).strip():
                    self.plain.append(" (" + href + ")")
            del self.stack[index:]
        if original in self._block or re.fullmatch(r"h[1-6]", original):
            self.newline()
        if original == "tr" and self._row is not None:
            if self._row["data"] and not self._row["header"]:
                row = "".join(self.plain[self._row["start"]:]).strip()
                if row:
                    self.rows.append(row)
            self._row = None

    def handle_data(self, text):
        if not self.hidden:
            self.out.append(escape(text, quote=False))
            self.plain.append(text)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag != "br":
            self.handle_endtag(tag)

    def finish(self):
        # A malformed unclosed hidden element must not prevent closing visible
        # wrappers forever. Hidden data was already discarded while parsing.
        self.hidden = 0
        while self.stack:
            self.handle_endtag(self.stack[-1][0])
        clean = lambda s: re.sub(r"\n[ \t]+", "\n", re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", s))).strip()
        return clean("".join(self.out)), clean("".join(self.plain))


def caption_content(content, title=None):
    """Keep text below the image; long lists show their first entries and total."""
    content = str(content or "")
    if not content.strip() or len(content) > _MAX_INPUT:
        raise ValueError("海报内容为空或超出单条容量，请减少展示条数")
    parser = _HTML()
    parser.feed(content)
    parser.close()
    html, plain = parser.finish()
    if not plain.strip():
        raise ValueError("海报内容不能为空")
    if _fits(html):
        return html, plain, False
    heading = str(title or plain.splitlines()[0])
    summary = "<b>" + escape(heading[:80]) + "</b>"
    # Keep every copyable code and action URL. If these alone cannot fit, fail
    # locally instead of silently truncating a keyword or publishing half of it.
    for action in parser.actions:
        if action in summary:
            continue
        candidate = summary + "\n" + action
        if not _fits(candidate):
            raise PosterCapacityError("可复制口令或操作链接超出单条图片说明容量")
        summary = candidate
    lines = [line.strip() for line in plain.splitlines() if line.strip()]
    numbered = [line for line in lines if re.match(r"^(?:\d+\s*(?:[.、)]|·)|[•●-]\s)", line)]
    entries = parser.rows or numbered
    if entries:
        # Count the full result, not the preview. Never change the underlying
        # participant/winner/payment collection just to shorten its display.
        footer = f"\n<blockquote>共 {len(entries)} 项，以上仅展示前几项。</blockquote>"
        for line in lines[1:]:
            if line in entries or len(line) > 160:
                continue
            candidate = summary + "\n" + escape(line)
            if _fits(candidate + footer) and len(summary) < 320:
                summary = candidate
            if len(summary) >= 320:
                break
        shown = 0
        for line in entries[:3]:
            preview = line[:120] + ("…" if len(line) > 120 else "")
            candidate = summary + "\n" + escape(preview)
            if not _fits(candidate + footer):
                break
            summary = candidate
            shown += 1
        footer = f"\n<blockquote>共 {len(entries)} 项，已展示前 {shown} 项。</blockquote>"
        if not _fits(summary + footer):
            # An unusually long action may consume the whole caption. It has
            # priority over a decorative heading, but the total must remain.
            summary = "\n".join(parser.actions)
            footer = f"\n共 {len(entries)} 项，名单已省略。"
        if not _fits(summary + footer):
            raise PosterCapacityError("参与操作及名单总数超出单条图片说明容量")
        summary += footer
    else:
        footer = "\n<blockquote>内容较长，仅展示摘要。</blockquote>"
        for line in lines[1:4]:
            preview = line[:120] + ("…" if len(line) > 120 else "")
            candidate = summary + "\n" + escape(preview)
            if _fits(candidate + footer):
                summary = candidate
        if _fits(summary + footer):
            summary += footer
    return summary, plain, True


def _font(size):
    from PIL import ImageFont
    # Self-hosted OFL font ensures CJK works in minimal Linux installations;
    # never fetch fonts during a send or substitute an ASCII-only default.
    for path in (_ASSETS / "NotoSerifSC-Regular.otf", Path("C:/Windows/Fonts/simsun.ttc"),
                 Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")):
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    raise OSError("未找到可用的中文海报字体")


def _display(value):
    # Emoji stay in the copyable caption. The typographic poster uses words,
    # not missing-glyph boxes, for common result markers.
    value = str(value).replace("✅", "成功 ").replace("❌", "失败 ").replace("⚠️", "注意 ")
    return re.sub(r"[\U0001f000-\U0001ffff\u2600-\u27bf\ufe0f]", "", value).strip()


def render_poster(plain, *, title=None, value=None, unit="", details=(), theme="red", image_path=None,
                  style="poster", full_details=False):
    """Only a compact summary image. Body/list text never changes its height.

    ``full_details`` remains accepted for old internal callers, but no longer
    expands a poster. Body text belongs in the single message's caption.
    """
    from PIL import Image, ImageDraw, ImageOps
    background, ink, accent = _THEMES.get(theme, _THEMES["gold"])
    style = "receipt" if style == "receipt" else "poster"
    image = Image.new("RGB", (1000, 500), background if style == "poster" else ink)
    draw = ImageDraw.Draw(image)
    detail_rows = []
    for entry in details:
        text = "：".join(map(str, entry)) if isinstance(entry, (list, tuple)) else str(entry)
        detail_rows.append(_display(text))
    captcha = None
    if image_path is not None:
        with Image.open(image_path) as source:
            if source.width * source.height > 4_000_000:
                raise ValueError("附图尺寸过大")
            source.load()
            captcha = ImageOps.contain(source.convert("RGB"), (876, 260), Image.Resampling.LANCZOS)
    if captcha:
        image = Image.new("RGB", (1000, 500 + captcha.height + 40),
                          background if style == "poster" else ink)
        draw = ImageDraw.Draw(image)

    def text(value, xy, size, max_width=876, color=ink):
        value = _display(value)
        font = _font(size)
        if draw.textlength(value, font=font) > max_width:
            low, high = 20, size
            while low < high:
                middle = (low + high + 1) // 2
                candidate = _font(middle)
                if draw.textlength(value, font=candidate) <= max_width:
                    low = middle
                else:
                    high = middle - 1
            font = _font(low)
        if draw.textlength(value, font=font) > max_width:
            while value and draw.textlength(value + "…", font=font) > max_width:
                value = value[:-1]
            value += "…"
        draw.text(xy, value, font=font, fill=color, anchor="lt")

    heading = _display(title or plain.splitlines()[0])
    hero = _display(value if value is not None else "活动消息")

    def brand():
        # Supplied transparent logo is bundled, never downloaded on a send.
        # Keep branding a faint white watermark, including on receipt paper.
        # Composite once so the logo and lettering have the same opacity.
        watermark = Image.new("RGBA", image.size, (0, 0, 0, 0))
        logo_path = _ASSETS / "logo.png"
        if logo_path.is_file():
            try:
                with Image.open(logo_path) as original:
                    logo = ImageOps.contain(original.convert("RGBA"), (60, 60), Image.Resampling.LANCZOS)
                white = Image.new("RGBA", logo.size, "#ffffff")
                white.putalpha(logo.getchannel("A").point(lambda alpha: round(alpha * .4)))
                watermark.alpha_composite(white, (724 + (60 - logo.width) // 2, 48 + (60 - logo.height) // 2))
            except (OSError, ValueError):
                pass  # Brand asset failure must not suppress a business result.
        ImageDraw.Draw(watermark).text((797, 65), "AWBotHub", font=_font(29),
                                       fill=(255, 255, 255, 102), anchor="lt")
        image.paste(watermark, (0, 0), watermark)

    if style == "poster":
        # The approved upper panel only: heading, hero and one summary line.
        from PIL import ImageColor
        bg_rgb, line_rgb = ImageColor.getrgb(background), ImageColor.getrgb(accent)
        faint = tuple(round(a * .82 + b * .18) for a, b in zip(bg_rgb, line_rgb))
        for i in range(9):
            radius = i * 24
            draw.ellipse((600 - radius, -180 - radius, 1450 + radius, 540 + radius), outline=faint, width=2)
        text(heading, (62, 58), 48, 615)
        brand()
        draw.line((62, 132, 938, 132), fill=accent)
        text(hero, (60, 214), 152)
        summary = " · ".join(part for part in [str(unit or ""), detail_rows[0] if detail_rows else ""] if part)
        text(summary, (67, 392), 48)
        draw.line((62, 474, 938, 474), fill=accent)
    else:
        # Receipt: solid vertical title band, paper body, no long-list section.
        draw.rectangle((0, 0, 238, 499), fill=background)
        side = re.split(r"[·#]", heading, maxsplit=1)[0].strip()
        side = re.sub(r"(?:已完成|已结束|完成|失败|进行中|已取消|回执|总榜)$", "", side).strip() or "消息回执"
        side = "版本发布" if "AWBotHub" in side else re.sub(r"\s+", "", side)
        side = side[:6]
        top = max(40, (440 - len(side) * 58) // 2)
        for index, char in enumerate(side):
            text(char, (90, top + index * 58), 54, 70)
        text(heading, (288, 65), 32, 410, color=background)
        brand()
        text(hero, (284, 125), 136, 660, color=background)
        text(unit, (290, 284), 43, 650, color=background)
        draw.line((288, 365, 944, 365), fill=accent)
        for index, row in enumerate(detail_rows[:2]):
            text(row, (288, 391 + index * 42), 33, 656, color=background)
    if captcha:
        image.paste(captcha, ((1000 - captcha.width) // 2, 520))
    result = BytesIO()
    result.name = "awbothub-poster.png"
    image.save(result, "PNG", optimize=False)
    result.seek(0)
    return result


async def prepare_poster(content, **poster):
    """Prepare one PNG and caption; usable by Bot API multipart adapters too."""
    caption, plain, _ = caption_content(content, poster.get("title"))
    async with _GATE:
        image = await asyncio.to_thread(render_poster, plain, **poster)
    return image, caption


def _peer_id(value):
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value) if re.fullmatch(r"-?\d+", value) else None
    try:
        from telethon.utils import get_peer_id
        return get_peer_id(value)
    except (ImportError, TypeError, ValueError, AttributeError):
        return None


def _message_ids(result, chat_id):
    if isinstance(result, (list, tuple)):
        return [mid for item in result for mid in _message_ids(item, chat_id)]
    if isinstance(result, dict):
        mid = result.get("message_id")
        actual = result.get("chat", {}).get("id")
        return [mid] if type(mid) is int and mid > 0 and (actual is None or actual == _peer_id(chat_id)) else []
    if result is None or getattr(result, "out", None) is False:
        return []
    peer = getattr(result, "chat_id", None)
    if peer is None:
        peer = getattr(result, "peer_id", None)
    if peer is not None and (_peer_id(peer) is None or _peer_id(peer) != _peer_id(chat_id)):
        return []
    mid = getattr(result, "id", None)
    if type(mid) is int and mid > 0 and (
        type(result).__name__ == "UpdateShortSentMessage" or callable(getattr(result, "delete", None))
        or callable(getattr(result, "edit", None)) or (peer is not None and getattr(result, "out", None) is True)
    ):
        return [mid]
    updates = getattr(result, "updates", None)
    if isinstance(updates, (list, tuple)):
        return [mid for update in updates for mid in _message_ids(getattr(update, "message", None), chat_id)]
    return []


@dataclass
class RichDelivery:
    ids: list[int]
    _client: Any = field(repr=False)
    _chat_id: Any = field(repr=False)
    confirmed: bool = True

    @property
    def id(self):
        return self.ids[0] if self.ids else None

    async def delete(self):
        if self.ids:
            return await self._client.delete_messages(self._chat_id, self.ids)


async def _prepare(content, poster):
    caption, _, _ = caption_content(content, poster.get("title"))
    try:
        return await prepare_poster(content, **poster)
    except (OSError, ImportError, RuntimeError):
        # Only a *local* rendering failure may degrade, before any Telegram RPC.
        # Preserve the challenge image; never turn CAPTCHA mode into text mode.
        path = poster.get("image_path")
        if path is not None:
            data = Path(path).read_bytes()
            if not data:
                raise OSError("验证码附图不可用")
            image = BytesIO(data)
            image.name = Path(path).name
            return image, caption
        return None, caption


async def send_poster(client, chat_id, content, reply_to=None, *, on_sent=None, title=None,
                      value=None, unit="", details=(), theme="red", image_path=None, style="poster"):
    poster = dict(title=title, value=value, unit=unit, details=details, theme=theme, image_path=image_path, style=style)
    image, caption = await _prepare(content, poster)
    options = {"reply_to": reply_to} if reply_to is not None else {}
    if image is None:
        result = await client.send_message(chat_id, caption, parse_mode="html", **options)
    else:
        result = await client.send_file(chat_id, image, caption=caption, parse_mode="html", **options)
    ids = list(dict.fromkeys(_message_ids(result, chat_id)))
    delivery = RichDelivery(ids, client, chat_id, confirmed=bool(ids))
    if on_sent is not None:
        on_sent(delivery)
    return delivery


async def edit_poster(client, chat_id, message_id, content, *, on_sent=None, title=None,
                      value=None, unit="", details=(), theme="red", image_path=None, style="poster"):
    """Edit media/caption in place, keeping the participation/reply message ID."""
    poster = dict(title=title, value=value, unit=unit, details=details, theme=theme, image_path=image_path, style=style)
    image, caption = await _prepare(content, poster)
    options = {"file": image} if image is not None else {}
    result = await client.edit_message(chat_id, message_id, caption, parse_mode="html", **options)
    ids = list(dict.fromkeys(_message_ids(result, chat_id)))
    delivery = RichDelivery(ids, client, chat_id, confirmed=message_id in ids)
    if on_sent is not None:
        on_sent(delivery)
    return delivery

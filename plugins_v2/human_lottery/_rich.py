"""Plugin-local rich delivery: platform downgrade, IDs and safe message cleanup.

No retry on an uncertain send: a timeout may already have delivered the message.
Kept local so installing one plugin never requires installing another plugin.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
import re
from typing import Any


_NATIVE = set("table caption tr th td b strong i em mark br p div code pre section article blockquote ul ol li h1 h2 h3 h4 h5 h6".split())
_STANDARD = set("b strong i em u s del strike code pre blockquote a".split())
_BLOCKS = set("p div section article ul ol caption h1 h2 h3 h4 h5 h6".split())
_DANGEROUS = set("script style iframe object embed svg math".split())


def _units(value):
    return len(value.encode("utf-16-le")) // 2


class _HTML(HTMLParser):
    """Render templates to supported HTML; preserve links as URLs in native HTML."""

    def __init__(self, native):
        super().__init__(convert_charrefs=True)
        self.native = native
        self.tokens = []
        self.links = []
        self.hidden = 0
        self.cell = 0

    def text(self, value):
        if not self.hidden:
            self.tokens.append(("text", value, ""))

    def handle_data(self, value):
        self.text(value)
        for link in self.links:
            link[1].append(value)

    def handle_starttag(self, tag, attrs):
        if tag in _DANGEROUS:
            self.hidden += 1
        if self.hidden:
            return
        attrs = dict(attrs)
        if tag == "a":
            url = str(attrs.get("href") or "")
            url = url if re.match(r"^(?:https?://|tg://|mailto:)", url, re.I) else ""
            if self.native:
                self.links.append([url, []])
                return
            if url and _units(url) < 1000:
                self.tokens.append(("open", tag, '<a href="' + escape(url, quote=True) + '">'))
            else:
                # Unbounded URL attributes cannot be split safely.
                self.links.append([url, []])
            return
        if tag == "br":
            self.tokens.append(("break", "", "<br>" if self.native else "\n"))
            return
        if not self.native:
            if tag == "tr":
                self.cell = 0
            elif tag in {"td", "th"}:
                if self.cell:
                    self.text(" ｜ ")
                self.cell += 1
            elif tag == "li":
                self.text("• ")
            elif tag in _BLOCKS:
                self.tokens.append(("break", "", "\n"))
        if tag in (_NATIVE if self.native else _STANDARD):
            extra = ""
            if self.native and tag == "table":
                extra = "".join(" " + key for key in ("bordered", "striped") if key in attrs)
            elif self.native and tag in {"td", "th"} and attrs.get("align") in {"left", "center", "right"}:
                extra = ' align="' + attrs["align"] + '"'
            self.tokens.append(("open", tag, "<" + tag + extra + ">"))

    def handle_endtag(self, tag):
        if self.hidden:
            if tag in _DANGEROUS:
                self.hidden -= 1
            return
        if tag == "a" and self.links:
            url, label = self.links.pop()
            if url and "".join(label).strip() != url:
                self.text(" (" + url + ")")
            return
        if tag in (_NATIVE if self.native else _STANDARD):
            self.tokens.append(("close", tag, "</" + tag + ">"))
        if not self.native and tag in (_BLOCKS | {"tr", "li", "table"}):
            self.tokens.append(("break", "", "\n"))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag != "br":
            self.handle_endtag(tag)


def _chunks(content, native, limit=3400):
    """Bound both serialized and visible UTF-16 size, balancing tags per chunk."""
    parser = _HTML(native)
    parser.feed(str(content or "").replace("\r\n", "\n").replace("\r", "\n"))
    parser.close()
    stack = []
    pieces = []
    body = []
    size = 0
    visible = False

    def closing():
        return "".join("</" + tag + ">" for tag, markup in reversed(stack) if markup)

    def flush():
        nonlocal body, size, visible
        if visible:
            pieces.append("".join(body) + closing())
        body = [markup for _, markup in stack if markup]
        size = _units("".join(body))
        visible = False

    for token_index, (kind, tag, markup) in enumerate(parser.tokens):
        if native and kind == "open" and tag == "tr" and visible:
            # Keep ordinary table rows intact rather than splitting every cell
            # at the size boundary. Oversized individual cells still split.
            row_size = 0
            for row_kind, row_tag, row_markup in parser.tokens[token_index:]:
                value = escape(row_tag, quote=False).replace("\n", "<br>") if row_kind == "text" else row_markup
                row_size += _units(value)
                if row_kind == "close" and row_tag == "tr":
                    break
            if size + row_size + _units(closing()) > limit:
                flush()
        if kind == "text":
            # Split data, never tags, HTML entities or UTF-16 surrogate pairs.
            for char in tag:
                value = "<br>" if native and char == "\n" else escape(char, quote=False)
                if size + _units(value + closing()) > limit:
                    flush()
                body.append(value)
                size += _units(value)
                visible = visible or bool(char.strip())
        elif kind == "open":
            # Excessively nested custom templates degrade only their extra wrappers.
            overhead = "".join(value for _, value in stack) + closing() + markup + "</" + tag + ">"
            if len(stack) >= 16 or _units(overhead) > 1200:
                stack.append((tag, ""))
                continue
            if size + _units(markup + "</" + tag + ">" + closing()) > limit:
                flush()
            body.append(markup)
            size += _units(markup)
            stack.append((tag, markup))
        elif kind == "close":
            indexes = [index for index, entry in enumerate(stack) if entry[0] == tag]
            if indexes:
                index = indexes[-1]
                suffix = "".join("</" + name + ">" for name, value in reversed(stack[index:]) if value)
                body.append(suffix)
                size += _units(suffix)
                del stack[index:]
        else:
            if size + _units(markup + closing()) > limit:
                flush()
            body.append(markup)
            size += _units(markup)
    flush()
    if not pieces:
        raise ValueError("消息内容不能为空")
    return pieces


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
        return [mid] if isinstance(mid, int) and mid > 0 and (actual is None or actual == _peer_id(chat_id)) else []
    if result is None or getattr(result, "out", None) is False:
        return []
    peer = getattr(result, "chat_id", None)
    if peer is None:
        peer = getattr(result, "peer_id", None)
    if peer is not None and (_peer_id(peer) is None or _peer_id(peer) != _peer_id(chat_id)):
        return []
    mid = getattr(result, "id", None)
    if isinstance(mid, int) and mid > 0 and (
        type(result).__name__ == "UpdateShortSentMessage"
        or callable(getattr(result, "delete", None))
        or callable(getattr(result, "edit", None))
        or (peer is not None and getattr(result, "out", None) is True)
    ):
        return [mid]
    updates = getattr(result, "updates", None)
    if isinstance(updates, (list, tuple)):
        return [mid for update in updates for mid in _message_ids(getattr(update, "message", None), chat_id)]
    update = getattr(result, "update", None)
    return _message_ids(getattr(update, "message", None), chat_id) if update is not None else []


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


async def send_rich(client, chat_id, content, reply_to=None, *, on_sent=None):
    """Send sequentially; the platform decides Premium/native downgrade.

    on_sent is a synchronous bookkeeping hook, called after each chunk. It lets
    activities retain cleanup IDs even if a later chunk fails or is cancelled.
    No automatic ordinary resend after any native/network error.
    """
    native = callable(getattr(client, "send_rich", None))
    delivered = RichDelivery([], client, chat_id)
    for piece in _chunks(content, native):
        if native:
            options = {"reply_to_message_id": reply_to} if reply_to is not None else {}
            result = await client.send_rich(chat_id, piece, format="html", **options)
        else:
            options = {"reply_to": reply_to} if reply_to is not None else {}
            result = await client.send_message(chat_id, piece, parse_mode="html", **options)
        ids = list(dict.fromkeys(_message_ids(result, chat_id)))
        delivered.ids.extend(mid for mid in ids if mid not in delivered.ids)
        delivered.confirmed = delivered.confirmed and bool(ids)
        if on_sent is not None:
            on_sent(RichDelivery(ids, client, chat_id, confirmed=bool(ids)))
    return delivered

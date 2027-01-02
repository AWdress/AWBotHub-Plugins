"""读取 SSD 机器人的原生 RichMessage。两个插件独立安装，各自携带此适配器。"""
from typing import NamedTuple


class RichButton(NamedTuple):
    text: str
    type: object


class Content(NamedTuple):
    text: str
    entities: tuple
    rows: tuple


def _render(blocks):
    from telethon.tl import types as tl

    parts, entities, rows = [], [], []
    units = 0

    def append(text):
        nonlocal units
        if text:
            parts.append(text)
            units += len(text.encode("utf-16-le")) // 2

    def inline(node, depth):
        if node is None:
            return
        if depth > 48:
            raise ValueError("SSD 富文本嵌套过深")
        if isinstance(node, str):
            append(node)
            return
        kind = type(node).__name__
        if kind == "TextConcat":
            for child in node.texts:
                inline(child, depth + 1)
        elif kind == "TextCustomEmoji":
            append(node.alt)
        elif kind == "TextButton":
            buttons([node], depth)
        else:
            start = units
            inline(getattr(node, "text", None), depth + 1)
            length = units - start
            if length and kind == "TextMentionName":
                entities.append(tl.MessageEntityMentionName(start, length, node.user_id))
            elif length and kind == "TextUrl":
                entities.append(tl.MessageEntityTextUrl(start, length, node.url))
            elif length and kind == "TextMention":
                entities.append(tl.MessageEntityMention(start, length))

    def buttons(items, depth):
        # 标签属于按钮，不拼入正文（如“取消转账”“删除本消息”）。
        def label(node, level):
            if level > 48 or node is None:
                return ""
            if isinstance(node, str):
                return node
            if type(node).__name__ == "TextConcat":
                return "".join(label(child, level + 1) for child in node.texts)
            if type(node).__name__ == "TextCustomEmoji":
                return str(getattr(node, "alt", "") or "")
            return label(getattr(node, "text", None), level + 1)

        rows.append([RichButton(label(item.text, depth), item.type) for item in items])

    def visit(items, depth=0):
        if depth > 48:
            raise ValueError("SSD 富文本嵌套过深")
        for block in items:
            kind = type(block).__name__
            if kind == "PageBlockButtonRow":
                buttons(block.buttons, depth)
                continue
            if parts and not parts[-1].endswith("\n"):
                append("\n")
            if kind in ("PageBlockList", "PageBlockOrderedList"):
                visit(block.items, depth + 1)
            elif kind == "PageBlockTable":
                for row in block.rows:
                    for cell in row.cells:
                        inline(cell.text, depth + 1)
                    append("\n")
            elif hasattr(block, "blocks"):
                visit(block.blocks, depth + 1)
            else:
                inline(getattr(block, "text", None), depth + 1)
            if kind in ("PageBlockBlockquote", "PageBlockBlockquoteBlocks", "PageBlockPullquote"):
                append("\n")
                inline(block.caption, depth + 1)

    visit(blocks)
    return Content("".join(parts), tuple(entities), tuple(rows))


def content(message):
    blocks = getattr(getattr(message, "rich_message", None), "blocks", None)
    rich = _render(blocks) if blocks else None
    if rich and rich.text.strip():
        return rich
    for field in ("raw_text", "message", "text", "caption"):
        text = getattr(message, field, None)
        if isinstance(text, str) and text:
            return Content(text, tuple(getattr(message, "entities", None) or ()), rich.rows if rich else ())
    return rich or Content("", (), ())


def keyboard(message):
    markup = getattr(message, "reply_markup", None)
    rows = getattr(markup, "inline_keyboard", None)
    if rows is None:
        rows = [getattr(row, "buttons", ()) for row in getattr(markup, "rows", ()) or ()]
    # 普通键盘在前，保留原行列。原生富文本按钮只能按已复核的 callback data 点击。
    result = [list(row or ()) for row in rows]
    if getattr(message, "rich_message", None) is not None:
        result.extend(content(message).rows)
    return result


def get_activity_photo(message):
    """只返回消息实际引用的唯一 Telegram Photo，不跟随外链或猜测媒体。"""
    rich = getattr(message, "rich_message", None)
    references = []

    def visit(blocks, depth=0):
        if depth > 48:
            raise ValueError("SSD 富文本嵌套过深")
        for block in blocks or ():
            if type(block).__name__ == "PageBlockPhoto":
                references.append(getattr(block, "photo_id", None))
            for attr in ("blocks", "items"):
                children = getattr(block, attr, None)
                if isinstance(children, (tuple, list)):
                    visit(children, depth + 1)

    visit(getattr(rich, "blocks", ()))
    attached = getattr(message, "photo", None)
    if attached is None:
        media = getattr(message, "media", None)
        if type(media).__name__ == "MessageMediaPhoto":
            attached = getattr(media, "photo", None)
    if references:
        if len(references) != 1 or type(references[0]) is not int or references[0] <= 0:
            return None
        matches = [photo for photo in getattr(rich, "photos", ()) or ()
                   if type(photo).__name__ == "Photo" and getattr(photo, "id", None) == references[0]]
        if len(matches) != 1:
            return None
        photo = matches[0]
        if attached is not None and getattr(attached, "id", None) != photo.id:
            return None
        return photo
    if type(attached).__name__ == "Photo" and type(getattr(attached, "id", None)) is int and attached.id > 0:
        return attached
    return None

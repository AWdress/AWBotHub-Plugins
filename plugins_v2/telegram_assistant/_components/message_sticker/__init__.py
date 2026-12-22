"""Render a replied Telegram message as a native static sticker."""
from __future__ import annotations

import asyncio
import copy
import re
import time
import unicodedata
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Any

from telethon import functions, types
from ..._command_runtime import CommandTasks


__plugin__ = {
    "id": "message_sticker",
    "name": "消息贴图",
    "version": "1.0.2",
    "author": "AWdress",
    "scope": "user",
    "plugin_api_version": 2,
    "requirements": ["Pillow>=10.0"],
    "render_mode": "schema",
    "description": "把被回复消息的头像、昵称和正文生成 Telegram 原生贴纸。",
    "config_schema": {
        "command": {"type": "string", "default": ".贴图", "label": "触发命令"},
        "delete_command": {"type": "boolean", "default": True, "label": "成功后删除命令"},
    },
}


# Telegram 的基础消息色按红、橙、紫、绿、青、蓝、粉排列。
_ACCENTS = (0xCC4646, 0xC4650C, 0x8654CC, 0x218543, 0x008595, 0x0088D5, 0xC33C85)
_DARK_ACCENTS = (0xFF8787, 0xFFB663, 0xC2A1FF, 0x77DF96, 0x65D7E0, 0x71C4FF, 0xFF93C9)


def _hex_color(value):
    if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return int(value[1:], 16)
    return None


def _rgb(value):
    return (value >> 16 & 255, value >> 8 & 255, value & 255)


async def _sticker_colors(client, source, sender, config, cache):
    """消息强调色来自 Telegram，客户端主题无法从消息中读取。"""
    bubble = _hex_color(config.get("bubble_color"))
    bg = bubble if bubble is not None else (0xE1FFC7 if getattr(source, "out", False) else 0xDBF1FF)
    r, g, b = _rgb(bg)
    dark = 299 * r + 587 * g + 114 * b < 140000
    body = _hex_color(config.get("text_color"))
    name = _hex_color(config.get("name_color"))
    palette = _DARK_ACCENTS if dark else _ACCENTS
    if name is None:
        peer = getattr(source, "color", None) or getattr(sender, "color", None)
        if dark:
            name = getattr(peer, "dark_accent_color", None)
        if name is None:
            name = getattr(peer, "accent_color", None)
        index = getattr(peer, "color", None)
        if name is None and isinstance(index, int) and index >= 0:
            if index < len(palette):
                name = palette[index]
            else:
                # 扩展调色板是公共数据，仅首次遇到扩展颜色时按需读取。
                if time.monotonic() >= cache.get("expires", 0):
                    cache["expires"] = time.monotonic() + 300
                    try:
                        result = await asyncio.wait_for(client(functions.help.GetPeerColorsRequest(hash=0)), 2)
                        cache["colors"] = {item.color_id: item for item in result.colors}
                        cache["expires"] = time.monotonic() + 86400
                    except Exception:
                        pass  # 老版客户端或离线时使用基础颜色
                option = cache.get("colors", {}).get(index)
                colors = getattr(getattr(option, "dark_colors", None), "colors", None) if dark else None
                colors = colors or getattr(getattr(option, "colors", None), "colors", None)
                if colors:
                    name = colors[0]
    return {
        "name_color": _rgb(name if isinstance(name, int) else palette[5]),
        "text_color": _rgb(body if body is not None else (0xFFFFFF if dark else 0)),
        "bubble_color": _rgb(bg),
        "gradient": bubble is None,
    }


_FONT_DIR = Path(__file__).resolve().parent / "fonts"
_FONT_ROOTS = (
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts/opentype/noto"),
    Path("/usr/share/fonts/truetype/noto"),
    Path("/usr/share/fonts/truetype/wqy"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/System/Library/Fonts"),
)


def _font(size: int, *, bold: bool = False):
    from PIL import ImageFont

    names = (
        ("msyhbd.ttc", "NotoSansCJK-Bold.ttc", "wqy-microhei.ttc", "DejaVuSans-Bold.ttf")
        if bold
        else ("msyh.ttc", "NotoSansCJK-Regular.ttc", "wqy-microhei.ttc", "DejaVuSans.ttf")
    )
    for root in _FONT_ROOTS:
        for name in names:
            path = root / name
            if path.exists():
                try:
                    return ImageFont.truetype(str(path), size=size)
                except OSError:
                    continue
    for name in names:
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


@lru_cache(maxsize=12)
def _name_fonts(size: int, *, bold: bool = True) -> list[Any]:
    """Load CJK, Emoji and symbol fonts used as per-character fallbacks."""
    from PIL import ImageFont

    fonts = [_font(size, bold=bold)]
    candidates = (
        str(_FONT_DIR / "NotoSansSymbols2-Regular.ttf"),
        str(_FONT_DIR / "NotoSansMath-Regular.ttf"),
        str(_FONT_DIR / "NotoSans-Regular.ttf"),
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/seguihis.ttf",
        "C:/Windows/Fonts/simsunb.ttf",
        "C:/Windows/Fonts/YuGothM.ttc",
        "C:/Windows/Fonts/msjh.ttc",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoEmoji-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoEmoji-Regular.ttf",
        "C:/Windows/Fonts/seguisym.ttf",
        "C:/Windows/Fonts/seguiemj.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansSymbols2-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansSymbols2-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMath-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansMath-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/ancient-scripts/Symbola_hint.ttf",
        "/System/Library/Fonts/Apple Color Emoji.ttc",
    )
    loaded_names = {getattr(font, "path", None) for font in fonts}
    for candidate in candidates:
        path = Path(candidate)
        if not path.exists() or str(path) in loaded_names:
            continue
        try:
            font = ImageFont.truetype(str(path), size=size)
        except OSError:
            continue
        fonts.append(font)
        loaded_names.add(str(path))
    return fonts


def _glyph_signature(font, char: str) -> tuple[tuple[int, int], bytes]:
    mask = font.getmask(char)
    return mask.size, bytes(mask)


@lru_cache(maxsize=4096)
def _has_glyph(font, char):
    try:
        return _glyph_signature(font, char) != _glyph_signature(font, "\U0010ffff")
    except (OSError, UnicodeError, ValueError):
        return False


def _font_for_char(fonts: list[Any], char: str):
    for font in fonts:
        if _has_glyph(font, char):
            return font
    return fonts[0]


def _display_text(text, fonts, assets):
    # 先保留原字形，只有缺字时才尝试兼容字符。Emoji 已合并成图片占位符。
    result = []
    for char in text:
        if char in "\n\r\t " or (assets and char in assets):
            result.append(char)
        elif unicodedata.category(char) == "Cf" or 0xFE00 <= ord(char) <= 0xFE0F or 0xE0100 <= ord(char) <= 0xE01EF:
            continue
        elif any(_has_glyph(f, char) for f in fonts):
            result.append(char)
        else:
            equivalent = unicodedata.normalize("NFKC", char)
            result.append(equivalent if all(any(_has_glyph(f, c) for f in fonts) for c in equivalent) else "?")
    return "".join(result)


def _asset_width(asset: Any, fonts: list[Any]) -> int:
    metrics = []
    for font in fonts:
        try:
            metrics.append(font.getmetrics())
        except Exception:
            metrics.append((getattr(font, "size", 30), 0))
    max_size = max(22, min(34, int(max(ascent for ascent, _ in metrics) * 0.9)))
    width, height = getattr(asset, "size", (max_size, max_size))
    if not width or not height:
        return max_size
    return max(1, min(max_size, round(width * min(max_size / width, max_size / height))))


def _fallback_width(
    draw,
    text: str,
    fonts: list[Any],
    emoji_assets: dict[str, Any] | None = None,
) -> float:
    return sum(
        _asset_width(emoji_assets[char], fonts)
        if emoji_assets and char in emoji_assets
        else _text_width(draw, char, _font_for_char(fonts, char))
        for char in text
    )


def _fit_fallback_line(
    draw,
    text: str,
    fonts: list[Any],
    width: int,
    emoji_assets: dict[str, Any] | None = None,
) -> str:
    value = str(text or "").strip()
    if _fallback_width(draw, value, fonts, emoji_assets) <= width:
        return value
    suffix = "…"
    while value and _fallback_width(draw, value + suffix, fonts, emoji_assets) > width:
        value = value[:-1]
    return (value + suffix) if value else suffix


def _draw_fallback_text(
    draw,
    position: tuple[float, float],
    text: str,
    fonts: list[Any],
    fill,
    emoji_assets: dict[str, Any] | None = None,
    canvas: Any = None,
) -> None:
    from PIL import Image

    x, y = position
    metrics = []
    for font in fonts:
        try:
            metrics.append(font.getmetrics())
        except Exception:
            metrics.append((getattr(font, "size", 30), 0))
    baseline = y
    for char in text:
        if emoji_assets and char in emoji_assets and canvas is not None:
            asset = emoji_assets[char].copy()
            max_size = max(22, min(34, int(max(ascent for ascent, _ in metrics) * 0.9)))
            asset.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            top = int(baseline - asset.height * 0.86)
            canvas.alpha_composite(asset, (int(x), top))
            x += asset.width
            continue
        font = _font_for_char(fonts, char)
        try:
            draw.text((x, baseline), char, font=font, fill=fill, anchor="ls", embedded_color=True)
        except (TypeError, ValueError):
            draw.text((x, baseline), char, font=font, fill=fill, anchor="ls")
        x += _text_width(draw, char, font)


def _text_width(draw, text: str, font) -> float:
    try:
        return float(draw.textlength(text, font=font))
    except AttributeError:
        left, _, right, _ = draw.textbbox((0, 0), text, font=font)
        return float(right - left)


def _fit_line(draw, text: str, font, width: int) -> str:
    value = str(text or "").strip()
    if _text_width(draw, value, font) <= width:
        return value
    suffix = "…"
    while value and _text_width(draw, value + suffix, font) > width:
        value = value[:-1]
    return (value + suffix) if value else suffix


def _wrap(draw, text: str, font, width: int, max_lines: int = 9) -> list[str]:
    lines: list[str] = []
    paragraphs = str(text or "").replace("\r", "").split("\n")
    overflow = False
    for paragraph_index, paragraph in enumerate(paragraphs):
        paragraph = re.sub(r"[\t ]+", " ", paragraph).strip()
        if not paragraph:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        current = ""
        for char in paragraph:
            candidate = current + char
            if current and _text_width(draw, candidate, font) > width:
                lines.append(current.rstrip())
                current = char.lstrip()
                if len(lines) >= max_lines:
                    overflow = True
                    break
            else:
                current = candidate
        if overflow:
            break
        if current or not lines:
            lines.append(current.rstrip())
        if len(lines) >= max_lines and paragraph_index < len(paragraphs) - 1:
            overflow = True
            break
    lines = lines[:max_lines] or ["…"]
    if overflow:
        lines[-1] = _fit_line(draw, lines[-1].rstrip("…") + "…", font, width)
    return lines


def _wrap_fallback(
    draw,
    text: str,
    fonts: list[Any],
    width: int,
    max_lines: int = 9,
    emoji_assets: dict[str, Any] | None = None,
) -> list[str]:
    """Wrap text using the same per-character fonts that will draw it."""
    lines: list[str] = []
    paragraphs = str(text or "").replace("\r", "").split("\n")
    overflow = False
    for paragraph_index, paragraph in enumerate(paragraphs):
        paragraph = re.sub(r"[\t ]+", " ", paragraph).strip()
        if not paragraph:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        current = ""
        for char in paragraph:
            candidate = current + char
            if current and _fallback_width(draw, candidate, fonts, emoji_assets) > width:
                lines.append(current.rstrip())
                current = char.lstrip()
                if len(lines) >= max_lines:
                    overflow = True
                    break
            else:
                current = candidate
        if overflow:
            break
        if current or not lines:
            lines.append(current.rstrip())
        if len(lines) >= max_lines and paragraph_index < len(paragraphs) - 1:
            overflow = True
            break
    lines = lines[:max_lines] or ["…"]
    if overflow:
        lines[-1] = _fit_fallback_line(
            draw,
            lines[-1].rstrip("…") + "…",
            fonts,
            width,
            emoji_assets,
        )
    return lines


def _placeholder(source: Any) -> str:
    for attribute, label in (
        ("photo", "[图片]"), ("sticker", "[贴纸]"), ("video", "[视频]"),
        ("voice", "[语音]"), ("audio", "[音频]"), ("document", "[文件]"),
    ):
        if getattr(source, attribute, None):
            return label
    return "[消息]"


def _display_name(sender: Any, sender_id: Any) -> str:
    title = str(getattr(sender, "title", "") or "").strip()
    if title:
        return title
    first_name = str(getattr(sender, "first_name", "") or "").strip()
    last_name = str(getattr(sender, "last_name", "") or "").strip()
    full_name = " ".join(part for part in (first_name, last_name) if part)
    if full_name:
        return full_name
    username = str(getattr(sender, "username", "") or "").strip()
    return f"@{username}" if username else str(sender_id or "Telegram")


def _utf16_boundaries(text: str) -> list[int]:
    """Return Python indexes for Telegram's UTF-16 entity offsets."""
    boundaries = [0]
    units = 0
    for char in text:
        units += 2 if ord(char) > 0xFFFF else 1
        boundaries.append(units)
    return boundaries


def _entity_python_range(text: str, entity: Any, boundaries: list[int]) -> tuple[int, int] | None:
    offset = int(getattr(entity, "offset", 0) or 0)
    length = int(getattr(entity, "length", 0) or 0)
    end = offset + length
    try:
        start_index = boundaries.index(offset)
        end_index = boundaries.index(end)
    except ValueError:
        return None
    if start_index >= end_index or start_index >= len(text):
        return None
    return start_index, min(end_index, len(text))


async def _emoji_document_image(client: Any, document: Any):
    """Return a static RGBA representation for static or animated custom Emoji."""
    from PIL import Image

    for options in ({"thumb": -1}, {"thumb": 0}, {}):
        try:
            payload = await client.download_media(document, file=bytes, **options)
            image = Image.open(BytesIO(payload or b""))
            if getattr(image, "is_animated", False):
                image.seek(0)
            image = image.convert("RGBA")
            image.thumbnail((34, 34), Image.Resampling.LANCZOS)
            if image.getbbox():
                return image.copy()
        except Exception:
            continue
    return None


async def _custom_emoji_content(client: Any, source: Any, text: str) -> tuple[str, dict[str, Any]]:
    """Download static custom Emoji documents and replace their entity ranges."""
    entities = [
        entity for entity in (getattr(source, "entities", None) or [])
        if isinstance(entity, types.MessageEntityCustomEmoji)
    ]
    if not entities or not text:
        return text, {}
    ids = list(dict.fromkeys(int(entity.document_id) for entity in entities))
    try:
        documents = await client(functions.messages.GetCustomEmojiDocumentsRequest(document_id=ids))
    except Exception:
        return text, {}
    documents_by_id = {int(getattr(document, "id", 0)): document for document in documents or []}
    images_by_id: dict[int, Any] = {}
    assets: dict[str, Any] = {}
    replacements: list[tuple[int, int, str]] = []
    boundaries = _utf16_boundaries(text)
    for entity in entities:
        document_id = int(entity.document_id)
        document = documents_by_id.get(document_id)
        span = _entity_python_range(text, entity, boundaries)
        if document is None or span is None:
            continue
        image = images_by_id.get(document_id)
        if image is None:
            image = await _emoji_document_image(client, document)
        if image is None:
            continue
        # Repeated entities reuse successful downloads only within this command.
        images_by_id[document_id] = image
        token = chr(0xE000 + len(assets))
        assets[token] = image
        replacements.append((span[0], span[1], token))
    if not replacements:
        return text, {}
    result: list[str] = []
    cursor = 0
    for start, end, token in sorted(replacements):
        if start < cursor:
            continue
        result.append(text[cursor:start])
        result.append(token)
        cursor = end
    result.append(text[cursor:])
    return "".join(result), assets


def _is_emoji_base(char: str) -> bool:
    codepoint = ord(char)
    return (
        0x1F000 <= codepoint <= 0x1FAFF
        or 0x2600 <= codepoint <= 0x27BF
        or 0x2300 <= codepoint <= 0x23FF
        or 0x25AA <= codepoint <= 0x25FF
        or codepoint in {0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299}
    )


def _emoji_spans(text: str) -> list[tuple[int, int]]:
    """Find Emoji graphemes without splitting modifiers, flags or ZWJ sequences."""
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(text):
        start = index
        codepoint = ord(text[index])
        if text[index] in "#*0123456789":
            cursor = index + 1
            if cursor < len(text) and ord(text[cursor]) == 0xFE0F:
                cursor += 1
            if cursor < len(text) and ord(text[cursor]) == 0x20E3:
                spans.append((start, cursor + 1))
                index = cursor + 1
                continue
        if 0x1F1E6 <= codepoint <= 0x1F1FF:
            end = index + 1
            if end < len(text) and 0x1F1E6 <= ord(text[end]) <= 0x1F1FF:
                end += 1
            spans.append((start, end))
            index = end
            continue
        if not _is_emoji_base(text[index]):
            index += 1
            continue
        cursor = index + 1
        while cursor < len(text) and ord(text[cursor]) in range(0xFE00, 0xFE10):
            cursor += 1
        if cursor < len(text) and 0x1F3FB <= ord(text[cursor]) <= 0x1F3FF:
            cursor += 1
        while cursor < len(text) and ord(text[cursor]) == 0x200D:
            next_index = cursor + 1
            if next_index >= len(text) or not _is_emoji_base(text[next_index]):
                break
            cursor = next_index + 1
            while cursor < len(text) and ord(text[cursor]) in range(0xFE00, 0xFE10):
                cursor += 1
            if cursor < len(text) and 0x1F3FB <= ord(text[cursor]) <= 0x1F3FF:
                cursor += 1
        while cursor < len(text) and 0xE0020 <= ord(text[cursor]) <= 0xE007E:
            cursor += 1
        if cursor < len(text) and ord(text[cursor]) == 0xE007F:
            cursor += 1
        spans.append((start, cursor))
        index = cursor
    return spans


_UNICODE_EMOJI_CACHE: dict[str, Any] = {}


@lru_cache(maxsize=1)
def _emoji_font():
    from PIL import ImageFont
    return ImageFont.truetype(str(_FONT_DIR / "NotoColorEmoji.ttf"), size=109)


def _unicode_emoji_image(sequence: str):
    from PIL import Image, ImageDraw

    cached = _UNICODE_EMOJI_CACHE.get(sequence)
    if cached is not None:
        return cached.copy()
    if "\u200d" in sequence:
        parts = [part for part in sequence.split("\u200d") if part]
        images = [_unicode_emoji_image(part) for part in parts]
        images = [image for image in images if image is not None]
        if images:
            tile = 17 if len(images) > 2 else 22
            composed = Image.new("RGBA", (34, 34), (0, 0, 0, 0))
            positions = (
                ((0, 6), (12, 6))
                if len(images) == 2
                else ((0, 0), (17, 0), (0, 17), (17, 17))
            )
            for image, position in zip(images[:4], positions):
                image = image.copy()
                image.thumbnail((tile, tile), Image.Resampling.LANCZOS)
                composed.alpha_composite(image, position)
            bounds = composed.getbbox()
            if bounds:
                composed = composed.crop(bounds)
                _UNICODE_EMOJI_CACHE[sequence] = composed.copy()
                return composed
    if len(sequence) == 2 and all(0x1F1E6 <= ord(char) <= 0x1F1FF for char in sequence):
        country = "".join(chr(ord(char) - 0x1F1E6 + ord("A")) for char in sequence)
        composed = Image.new("RGBA", (48, 34), (0, 0, 0, 0))
        draw = ImageDraw.Draw(composed)
        draw.rounded_rectangle((1, 2, 46, 31), radius=7, fill=(61, 132, 224, 255))
        font = _font(20, bold=True)
        bounds = draw.textbbox((0, 0), country, font=font)
        x = (48 - (bounds[2] - bounds[0])) / 2
        y = (34 - (bounds[3] - bounds[1])) / 2 - bounds[1]
        draw.text((x, y), country, font=font, fill=(255, 255, 255, 255))
        _UNICODE_EMOJI_CACHE[sequence] = composed.copy()
        return composed
    font_path = _FONT_DIR / "NotoColorEmoji.ttf"
    if not font_path.exists():
        return None
    try:
        font = _emoji_font()
        if not _has_glyph(font, sequence[0]):
            return None
        canvas = Image.new("RGBA", (max(256, len(sequence) * 150), 180), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        draw.text((8, 8), sequence, font=font, embedded_color=True)
        bounds = canvas.getbbox()
        if not bounds:
            return None
        image = canvas.crop(bounds)
        image.thumbnail((34, 34), Image.Resampling.LANCZOS)
        _UNICODE_EMOJI_CACHE[sequence] = image.copy()
        return image
    except Exception:
        return None


def _unicode_emoji_content(
    text: str,
    assets: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    assets = dict(assets or {})
    spans = _emoji_spans(text)
    if not spans:
        return text, assets
    result: list[str] = []
    cursor = 0
    for start, end in spans:
        result.append(text[cursor:start])
        image = _unicode_emoji_image(text[start:end])
        if image is None:
            result.append(text[start:end])
        else:
            token = chr(0xE000 + len(assets))
            while token in text or token in assets:
                token = chr(ord(token) + 1)
            assets[token] = image
            result.append(token)
        cursor = end
    result.append(text[cursor:])
    return "".join(result), assets


async def _profile_emoji_status(client: Any, sender: Any):
    status = getattr(sender, "emoji_status", None)
    document_id = int(getattr(status, "document_id", 0) or 0)
    if not document_id:
        return None
    expires = getattr(status, "until", None)
    if expires is not None:
        try:
            expiry = expires.timestamp() if hasattr(expires, "timestamp") else float(expires)
            if expiry <= time.time():
                return None
        except (TypeError, ValueError, OSError):
            pass
    try:
        documents = await client(
            functions.messages.GetCustomEmojiDocumentsRequest(document_id=[document_id])
        )
    except Exception:
        return None
    return await _emoji_document_image(client, next(iter(documents or []), None))


def _initial(name: str) -> str:
    for char in str(name or ""):
        if char.isalnum() or ord(char) > 127:
            return char.upper()
    return "T"


def _draw_message_bubble(image, bounds, color, gradient) -> None:
    """Draw one seamless incoming bubble with a curved bottom-left tail."""
    from PIL import Image, ImageDraw

    left, bottom = bounds[0], bounds[3]
    scale = 3
    mask = Image.new("L", (image.width * scale, image.height * scale), 0)
    shape = ImageDraw.Draw(mask)
    shape.rounded_rectangle(
        tuple(value * scale for value in bounds), radius=34 * scale, fill=255,
    )

    def curve(start, control1, control2, end):
        points = []
        for step in range(21):
            t = step / 20
            points.append(tuple(
                (1 - t) ** 3 * start[axis]
                + 3 * (1 - t) ** 2 * t * control1[axis]
                + 3 * (1 - t) * t ** 2 * control2[axis]
                + t ** 3 * end[axis]
                for axis in (0, 1)
            ))
        return points

    # Stay within the existing avatar gap. The mask unions the tail and body,
    # so translucent fill does not make a darker overlap or an internal seam.
    tail = curve(
        (left, bottom - 34), (left, bottom - 14),
        (left - 2, bottom - 5), (left - 16, bottom),
    ) + [(left + 34, bottom), (left + 34, bottom - 34)]
    shape.polygon([(round(x * scale), round(y * scale)) for x, y in tail], fill=255)
    mask = mask.resize(image.size, Image.Resampling.LANCZOS)
    layer = Image.new("RGBA", image.size, color)
    if gradient:
        # 浅色气泡从左向右渐变，用户指定的颜色则原样使用。
        painter = ImageDraw.Draw(layer)
        for x in range(bounds[2]):
            amount = 0.52 * max(0, min(1, (bounds[2] - x) / (bounds[2] - left)))
            shade = tuple(round(channel + (255 - channel) * amount) for channel in color)
            painter.line((x, 0, x, image.height), fill=shade)
    layer.putalpha(mask)
    image.alpha_composite(layer)


def render_sticker(
    avatar: bytes | None,
    name: str,
    text: str,
    sender_key: Any = "",
    custom_emoji_assets: dict[str, Any] | None = None,
    name_emoji_assets: dict[str, Any] | None = None,
    *,
    name_color=(0, 136, 213),
    text_color=(0, 0, 0),
    bubble_color=(219, 241, 255),
    gradient=True,
) -> BytesIO:
    """Return a Telegram-compatible 512px WebP sticker stream."""
    from PIL import Image, ImageDraw, ImageOps

    width = 512
    outer = 12
    avatar_size = 82
    gap = 18
    bubble_x = outer + avatar_size + gap
    bubble_width = width - bubble_x - outer
    inset = 24
    probe = Image.new("RGBA", (width, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)
    body_width = bubble_width - inset * 2
    name_fonts = _name_fonts(33)
    name = _display_text(name[:128], name_fonts, name_emoji_assets)
    for name_size in range(32, 24, -1):
        if _fallback_width(draw, name, name_fonts, name_emoji_assets) <= body_width:
            break
        name_fonts = _name_fonts(name_size)
    # 不用符号备用字体的最大行高决定留白，否则短消息过空，长消息底行被截断。
    for body_size, line_height in ((39, 52), (32, 43)):
        body_fonts = _name_fonts(body_size, bold=False)
        lines = _wrap_fallback(
            draw, _display_text(text, body_fonts, custom_emoji_assets),
            body_fonts, body_width, emoji_assets=custom_emoji_assets,
        )
        bubble_height = 86 + line_height * len(lines)
        if bubble_height + outer * 2 <= 512:
            break
    height = bubble_height + outer * 2

    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image, "RGBA")
    bubble_bottom = height - outer
    _draw_message_bubble(image, (bubble_x, outer, width - outer, bubble_bottom), bubble_color, gradient)
    avatar_top = bubble_bottom - avatar_size
    avatar_box = (outer, avatar_top, outer + avatar_size, bubble_bottom)
    mask = Image.new("L", (avatar_size, avatar_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, avatar_size - 1, avatar_size - 1), fill=255)
    avatar_image = None
    if avatar:
        try:
            avatar_image = Image.open(BytesIO(avatar)).convert("RGB")
            avatar_image = ImageOps.fit(avatar_image, (avatar_size, avatar_size), method=Image.Resampling.LANCZOS)
        except Exception:
            avatar_image = None
    if avatar_image is not None:
        image.paste(avatar_image.convert("RGBA"), avatar_box[:2], mask)
    else:
        draw.ellipse(
            (avatar_box[0], avatar_box[1], avatar_box[2] - 1, avatar_box[3] - 1),
            fill=name_color,
        )
        letter = _initial("".join(c for c in name if not name_emoji_assets or c not in name_emoji_assets))
        initial_font = _font_for_char(_name_fonts(40), letter[0])
        bounds = draw.textbbox((0, 0), letter, font=initial_font)
        tx = avatar_box[0] + (avatar_size - (bounds[2] - bounds[0])) / 2
        ty = avatar_box[1] + (avatar_size - (bounds[3] - bounds[1])) / 2 - bounds[1]
        ink = "black" if sum(name_color[:3]) > 495 else "white"
        draw.text((tx, ty), letter, font=initial_font, fill=ink)
    name_text = _fit_fallback_line(
        draw,
        name,
        name_fonts,
        body_width,
        name_emoji_assets,
    )
    text_x = bubble_x + inset
    text_y = outer + 55
    _draw_fallback_text(
        draw,
        (text_x, text_y),
        name_text,
        name_fonts,
        name_color,
        emoji_assets=name_emoji_assets,
        canvas=image,
    )
    body_y = text_y + line_height + 3
    for line in lines:
        _draw_fallback_text(
            draw,
            (text_x, body_y),
            line,
            body_fonts,
            text_color,
            emoji_assets=custom_emoji_assets,
            canvas=image,
        )
        body_y += line_height

    output = BytesIO()
    image.save(output, format="WEBP", lossless=True, method=6)
    if output.tell() > 500 * 1024:
        output = BytesIO()
        image.save(output, format="WEBP", quality=88, method=6)
    output.seek(0)
    output.name = "message-sticker.webp"
    output.width = width
    output.height = height
    return output


def _command_args(text: str, configured: Any) -> str | None:
    bare = str(configured or ".贴图").strip().lstrip("/.") or "贴图"
    parts = str(text or "").strip().split(maxsplit=1)
    if not parts or parts[0].lower() not in {f".{bare}".lower(), f"/{bare}".lower()}:
        return None
    return parts[1].strip() if len(parts) > 1 else ""


async def _avatar_bytes(client, sender: Any) -> bytes | None:
    if sender is None:
        return None
    try:
        value = await client.download_profile_photo(sender, file=bytes, download_big=False)
        return bytes(value) if value else None
    except Exception:
        return None


async def setup(ctx):
    commands = CommandTasks(ctx)
    color_cache = {}
    @ctx.on_message(
        pattern=lambda text: _command_args(text, ctx.config.get("command", ".贴图")) is not None,
        incoming=False, outgoing=True, interactive=True, priority=100,
    )
    async def make_sticker(event):
        override = _command_args(event.raw_text or "", ctx.config.get("command", ".贴图"))
        if override is None:
            return
        if not commands.claim(event, "command:message-sticker"):
            return
        original = copy.copy(getattr(event, "message", event))
        has_media = bool(getattr(event, "media", None))
        status = await event.reply("处理中…") if has_media else event
        if not has_media:
            await status.edit("处理中…")

        async def fail(message):
            if commands.active:
                await status.edit(message)

        async def work():
            source = await original.get_reply_message()
            if source is None:
                await fail("请先回复一条要生成贴图的消息")
                return
            sender = await source.get_sender()
            sender_id = getattr(source, "sender_id", None)
            name = _display_name(sender, sender_id)
            name, name_emoji_assets = _unicode_emoji_content(name)
            status_image = await _profile_emoji_status(event.client, sender)
            if status_image is not None:
                status_token = chr(0xE000 + len(name_emoji_assets))
                while status_token in name or status_token in name_emoji_assets:
                    status_token = chr(ord(status_token) + 1)
                name_emoji_assets[status_token] = status_image
                name = f"{name} {status_token}"
            source_text = str(getattr(source, "raw_text", "") or "").strip()
            text = override or source_text or _placeholder(source)
            custom_emoji_assets = {}
            if not override and source_text:
                text, custom_emoji_assets = await _custom_emoji_content(event.client, source, text)
            text, custom_emoji_assets = _unicode_emoji_content(text, custom_emoji_assets)
            colors = await _sticker_colors(event.client, source, sender, ctx.config, color_cache)
            sticker = render_sticker(
                await _avatar_bytes(event.client, sender),
                name,
                text,
                sender_id,
                custom_emoji_assets=custom_emoji_assets,
                name_emoji_assets=name_emoji_assets,
                **colors,
            )
            attributes = [
                types.DocumentAttributeFilename(file_name="message-sticker.webp"),
                types.DocumentAttributeImageSize(w=sticker.width, h=sticker.height),
                types.DocumentAttributeSticker(alt="💬", stickerset=types.InputStickerSetEmpty()),
            ]
            await event.client.send_file(
                event.chat_id,
                sticker,
                mime_type="image/webp",
                attributes=attributes,
                force_document=False,
                allow_cache=False,
            )
            if ctx.config.get("delete_command", True):
                try:
                    if commands.active:
                        # Attached command media must remain intact.
                        await status.delete()
                except Exception as error:
                    ctx.log.debug("[消息贴图] 删除命令失败: %s", type(error).__name__)
            else:
                await fail("贴图已发送 ✓")

        await commands.submit(
            "command:message-sticker", work, name="message-sticker-command", on_failure=fail,
        )


async def teardown(ctx):
    ctx.log.info("[消息贴图] 已停用")

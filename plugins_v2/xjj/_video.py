"""Bounded video downloads through the platform-managed HTTP service."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

API_URL = "http://api.yujn.cn/api/zzxjj.php"
LEGACY_API_URL = "http://47.115.231.249/API/sjsp/api.php?msg=热舞"
MAX_VIDEO_BYTES = 100 * 1024 * 1024
MAX_METADATA_BYTES = 64 * 1024
_CHUNK_BYTES = 64 * 1024


class VideoError(ValueError):
    """An error safe to display without exposing URLs or credentials."""


def api_url(configured):
    value = str(configured or "").strip()
    # Migrate only the former default; never silently replace a custom API.
    return API_URL if not value or unquote(value) == LEGACY_API_URL else value


def _http_url(value, base):
    if not isinstance(value, str) or not value.strip():
        raise VideoError("接口未返回视频链接")
    value = value.strip()
    if any(ord(char) < 33 for char in value):
        raise VideoError("视频链接格式无效")
    if value.startswith("//"):
        value = "https:" + value
    elif value.startswith(("/", "./", "../")):
        value = urljoin(base, value)
    elif "://" not in value:
        # Preserve the old JSON API's scheme-less CDN link support.
        if "." not in value.split("/", 1)[0]:
            raise VideoError("视频链接格式无效")
        value = "https://" + value
    try:
        parsed = urlsplit(value)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username or parsed.password):
            raise ValueError
        parsed.port
    except ValueError:
        raise VideoError("视频链接必须是有效的 HTTP 或 HTTPS 地址") from None
    return value


def video_url(data, key="url", base=API_URL):
    """Read configurable or common link fields, including nested data objects."""
    def find(value, depth=0):
        if depth > 4:
            return None
        if isinstance(value, str):
            try:
                return _http_url(value, base)
            except VideoError:
                return None
        if isinstance(value, dict):
            for field in dict.fromkeys((key, "url", "video", "mp4", "data")):
                found = find(value.get(field), depth + 1)
                if found:
                    return found
        return None

    result = find(data)
    if result is None:
        raise VideoError("接口未返回有效的视频链接")
    return result


async def _read_response(response, path, key, base):
    chunks = response.aiter_bytes(chunk_size=_CHUNK_BYTES).__aiter__()
    prefix = bytearray()
    while len(prefix) < 12:
        chunk = await anext(chunks, None)
        if chunk is None:
            break
        prefix.extend(chunk)
    if not prefix:
        raise VideoError("接口返回的视频内容为空")

    # MP4/QuickTime or WebM: never upload an HTML/JSON error page as a video.
    if prefix[4:8] == b"ftyp" or prefix.startswith(b"\x1aE\xdf\xa3"):
        total = len(prefix)
        if total > MAX_VIDEO_BYTES:
            raise VideoError("视频超过 100 MB，已停止下载")
        with path.open("wb") as output:
            output.write(prefix)
            async for chunk in chunks:
                total += len(chunk)
                if total > MAX_VIDEO_BYTES:
                    raise VideoError("视频超过 100 MB，已停止下载")
                output.write(chunk)
        return None

    body = prefix
    if len(body) > MAX_METADATA_BYTES:
        raise VideoError("接口未返回有效视频，响应内容过大")
    async for chunk in chunks:
        if len(body) + len(chunk) > MAX_METADATA_BYTES:
            raise VideoError("接口未返回有效视频，响应内容过大")
        body.extend(chunk)
    try:
        data = json.loads(body)
    except (ValueError, UnicodeError):
        raise VideoError("接口返回的不是视频，请稍后重试") from None
    return video_url(data, key, base)


async def download_video(ctx, api, key, timeout, path):
    """Handle redirects, direct videos and JSON links without refetching the API."""
    path = Path(path)
    initial_url = _http_url(api_url(api), API_URL)
    url = initial_url
    retries = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # A total deadline also bounds a server that indefinitely trickles data.
        async with asyncio.timeout(timeout):
            for _ in range(8):
                async with ctx.http.stream(
                    "GET", url, timeout=timeout, follow_redirects=False,
                ) as response:
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location")
                        if not location:
                            raise VideoError("视频接口跳转地址为空")
                        url = _http_url(urljoin(url, location), url)
                        continue
                    if response.status_code != 200:
                        # Random pools can contain expired CDN links. Retry only
                        # the selected API, never the removed/default legacy source.
                        if (response.status_code in (403, 404, 410)
                                and url != initial_url and retries < 2):
                            retries += 1
                            url = initial_url
                            continue
                        raise VideoError(f"视频接口返回 HTTP {response.status_code}")
                    response.raise_for_status()
                    next_url = await _read_response(response, path, key, url)
                if next_url is None:
                    return path
                url = next_url
            raise VideoError("视频接口跳转次数过多，已停止请求")
    except BaseException:
        # Includes cancellation; remove only this call's UUID-named temporary file.
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

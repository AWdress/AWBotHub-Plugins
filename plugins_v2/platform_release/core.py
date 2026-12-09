"""Latest-release announcements, delivered exclusively by the platform Telegram Bot.

New announcements use one poster and a caption with the original release link.
Existing text announcements keep their message IDs and original edit workflow.
No history replay, user-account fallback, or AI-generated changelog summaries.
"""
from __future__ import annotations

import asyncio
import copy
import hashlib
import html
import json
import re
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit


REPOSITORY = "AWdress/AWBotHub"
LEGACY_REPOSITORY = "AWdress/AWBotNest"
API = "https://api.github.com/repos/" + REPOSITORY + "/releases/latest"
LIST_API = "https://api.github.com/repos/" + REPOSITORY + "/releases"
RELEASES = "https://github.com/" + REPOSITORY + "/releases"
LEGACY_RELEASES = "https://github.com/" + LEGACY_REPOSITORY + "/releases"
STATE_KEY = "release_publisher_v1"
TZ = timezone(timedelta(hours=8))
MESSAGE_LIMIT = 3900
MESSAGE_BUDGET = 12
POSTER_SOURCE_LIMIT = 3200
POSTER_LINE_LIMIT = 80
PHOTO_CAPTION_LIMIT = 1024


class PublishError(ValueError):
    """An error safe to display without credentials or request URLs."""


class BotError(PublishError):
    def __init__(self, message, *, uncertain=False, retry_after=0, error_code=0, http_status=0):
        super().__init__(message)
        self.uncertain = uncertain
        self.retry_after = retry_after
        self.error_code = error_code if type(error_code) is int else 0
        self.http_status = http_status if type(http_status) is int else 0


def _stamp():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")


def _units(text):
    return len(text.encode("utf-16-le")) // 2


def _visible_units(markup):
    class TextReader(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts = []

        def handle_data(self, data):
            self.parts.append(data)

    reader = TextReader()
    reader.feed(markup)
    return _units("".join(reader.parts))


def _pieces(text, limit):
    chunk, size = [], 0
    for char in text:
        width = 2 if ord(char) > 0xFFFF else 1
        if size + width > limit:
            yield "".join(chunk)
            chunk, size = [], 0
        chunk.append(char)
        size += width
    if chunk:
        yield "".join(chunk)


def parse_targets(raw):
    if not isinstance(raw, str):
        raise PublishError("请在目标群组或频道中每行填写一个 ID 或 @用户名")
    result = []
    for value in re.split(r"[\s,，;；]+", raw.strip()):
        if not value:
            continue
        if re.fullmatch(r"-\d{1,20}", value) and int(value) < 0:
            value = str(int(value))
        elif re.fullmatch(r"@[A-Za-z][A-Za-z0-9_]{3,31}", value):
            value = value.lower()
        else:
            raise PublishError("目标格式不正确：请填写负数群组/频道 ID 或 @用户名，不支持用户私聊")
        if value not in result:
            result.append(value)
    if not result:
        raise PublishError("请先填写目标群组或频道，保存配置后再发布")
    if len(result) > 20:
        raise PublishError("一次最多配置 20 个群组或频道")
    return result


def normalize_release(data, *, allow_prereleases=False):
    if not isinstance(data, dict) or data.get("draft") or (data.get("prerelease") and not allow_prereleases):
        raise PublishError("GitHub 没有返回符合所选类型的已发布版本")
    release_id = data.get("id")
    tag = data.get("tag_name")
    published = data.get("published_at")
    if isinstance(release_id, bool) or not isinstance(release_id, int) or release_id <= 0:
        raise PublishError("GitHub 版本 ID 无效，已停止发布")
    if not isinstance(tag, str) or not tag.strip() or len(tag) > 200:
        raise PublishError("GitHub 版本号无效，已停止发布")
    try:
        date = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
        if date.tzinfo is None:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        raise PublishError("GitHub 发布时间无效，已停止发布") from None
    body = data.get("body") or ""
    if not isinstance(body, str) or len(body) > 160000:
        raise PublishError("GitHub 更新内容格式或长度异常，已停止发布")
    name = data.get("name") or tag
    if not isinstance(name, str) or len(name) > 300:
        name = tag
    return {"id": release_id, "tag": tag.strip(), "name": name.strip(),
            "published_at": date.isoformat(), "timestamp": date.timestamp(),
            "prerelease": bool(data.get("prerelease")),
            "body": body.replace("\r\n", "\n").replace("\r", "\n"),
            "url": RELEASES + "/tag/" + quote(tag.strip(), safe="")}


def _version(tag):
    match = re.fullmatch(r"[vV]?(\d+(?:\.\d+)+)", tag)
    if not match:
        return None
    numbers = [int(n) for n in match[1].split(".")]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


def _inline(text):
    """Small safe GitHub-Markdown subset; never pass upstream HTML to Telegram."""
    pattern = r"`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|!?\[([^\]]+)\]\(([^\s)]+)\)"
    out, start = [], 0
    for match in re.finditer(pattern, text):
        out.append(html.escape(text[start:match.start()]))
        code, bold, underline_bold, label, url = match.groups()
        if code is not None:
            out.append("<code>" + html.escape(code) + "</code>")
        elif bold is not None or underline_bold is not None:
            out.append("<b>" + html.escape(bold or underline_bold) + "</b>")
        else:
            try:
                parts = urlsplit(url)
                safe = parts.scheme in {"https", "http"} and parts.netloc and not parts.username and not parts.password
            except ValueError:
                safe = False
            if safe:
                out.append('<a href="' + html.escape(url, quote=True) + '">' + html.escape(label) + "</a>")
            else:
                out.append(html.escape(label + " (" + url + ")"))
        start = match.end()
    out.append(html.escape(text[start:]))
    return "".join(out)


def render_messages(release):
    """Chunk source lines before HTML formatting, keeping every output tag balanced."""
    title = "AWBotHub " + release["tag"] + (" · 预发行版" if release.get("prerelease") else " 发布")
    date = datetime.fromisoformat(release["published_at"]).astimezone(TZ).strftime("%Y-%m-%d %H:%M")
    header = "<b>" + html.escape(title) + "</b>\n发布时间：" + date + "（北京时间）"
    if release["name"] not in {release["tag"], title}:
        header += "\n" + html.escape(release["name"])
    blocks = []
    in_code = False
    for line in (release["body"].strip() or "此版本未填写更新说明，请查看原始发布页面。").split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        heading = re.match(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$", line) if not in_code else None
        if heading:
            line = heading[1]
        if not in_code:
            line = re.sub(r"^(\s*)[-*+]\s+", r"\1• ", line)
            if re.fullmatch(r"\s*[-*_]{3,}\s*", line):
                line = ""
        for piece in _pieces(line, 2400) if line else [""]:
            rendered = "<code>" + html.escape(piece) + "</code>" if in_code else _inline(piece)
            if heading:
                rendered = "<b>" + html.escape(piece) + "</b>"
            blocks.append(rendered)
    footer = '\n\n<a href="' + html.escape(release["url"], quote=True) + '">查看 GitHub 发布详情</a>'
    chunks, current = [], header + "\n\n<b>更新内容</b>\n"
    for block in blocks:
        if _visible_units(current + block + "\n" + footer) > MESSAGE_LIMIT:
            chunks.append(current.rstrip())
            current = "<b>AWBotHub " + html.escape(release["tag"]) + " · 更新内容（续）</b>\n\n"
        current += block + "\n"
    chunks.append(current.rstrip() + footer)
    return chunks


def _target_parts(release, parts, record):
    """Reuse every existing message ID, even when a changelog becomes shorter.

    Telegram cannot always delete older messages. Replace surplus continuation
    text instead, and reuse those slots if a later edit grows the changelog.
    """
    if record.get("media"):
        return [render_photo_content(release)[0]]
    surplus = max(0, len(record.get("message_ids", [])) - len(parts))
    notice = ("<b>AWBotHub " + html.escape(release["tag"]) + " · 更新内容已调整</b>\n"
              "本续段已不再使用，请查看首条公告。\n"
              '<a href="' + html.escape(release["url"], quote=True) + '">查看最新发布详情</a>')
    return parts + [notice] * surplus


def _photo_style(config):
    return "receipt" if config.get("message_style", "poster") == "receipt" else "poster"


def _record_complete(record, release, parts, style="poster"):
    media = record.get("media")
    media_synced = not media or (media.get("digest") == media.get("sent_digest") == _photo_digest(release)
                                and media.get("style", "poster") == style)
    return (record.get("release_id") == release["id"] and record.get("pinned")
            and record.get("inflight") is None and not record.get("error")
            and len(record.get("message_ids", [])) == len(parts)
            and record.get("parts") == parts and record.get("sent_parts") == parts and media_synced)


def _photo_digest(release):
    """Track all official source changes, even beyond the visible excerpt."""
    source = json.dumps(release, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def _photo_body_lines(body):
    """Keep source paragraphs and lists; format only a safe Markdown subset."""
    lines, in_code = [], False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        kind = "code" if in_code else "text"
        if not in_code:
            line = line.strip()
            heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
            if heading:
                line, kind = heading[1], "heading"
            elif re.fullmatch(r"[-*_]{3,}\s*", line):
                line = ""
            else:
                line = re.sub(r"^[-*+]\s+", "• ", line)
            # The caption already owns this heading. Avoid repeating it when
            # a release starts with the same plain/Markdown section label.
            if not lines and line.strip("*_ ").rstrip("：:").strip() == "更新内容":
                continue
        if line or (lines and lines[-1][0]):
            lines.append((line, kind))
    while lines and not lines[-1][0]:
        lines.pop()
    return lines


def _photo_line_html(text, kind):
    if kind == "code":
        return "<code>" + html.escape(text) + "</code>"
    if kind == "heading":
        return "<b>" + html.escape(text) + "</b>"
    return _inline(text)


def _photo_body_caption(body, limit):
    lines = _photo_body_lines(body)
    formatted = [_photo_line_html(text, kind) for text, kind in lines]
    complete = "\n".join(formatted)
    if _visible_units(complete) <= limit:
        return complete
    notice = "\n\n<i>（节选，完整内容见原文）</i>"
    budget = max(0, limit - _visible_units(notice))
    selected, size = [], 0
    for (text, kind), formatted_line in zip(lines, formatted):
        separator = 1 if selected else 0
        width = _visible_units(formatted_line)
        if size + separator + width <= budget:
            selected.append(formatted_line)
            size += separator + width
            continue
        remaining = budget - size - separator - 1  # Reserve the ellipsis.
        if remaining > 20 or (remaining > 0 and not selected):
            # Clip source, never generated HTML: inline tags stay balanced and
            # even astral emoji obey Telegram's visible UTF-16 caption limit.
            prefix = next(_pieces(text, remaining), "")
            if prefix:
                selected.append(_photo_line_html(prefix.rstrip(), kind) + "…")
        break
    return "\n".join(selected).rstrip() + notice


def render_photo_content(release, *, source_limit=POSTER_SOURCE_LIMIT, line_limit=POSTER_LINE_LIMIT):
    """Bound image copy explicitly; the original release always remains linked."""
    date = datetime.fromisoformat(release["published_at"]).astimezone(TZ).strftime("%Y-%m-%d %H:%M")
    kind = "预发行版" if release.get("prerelease") else "正式发布"
    body = release["body"].strip() or "此版本未填写更新说明，请查看原始发布页面。"
    footer = '<a href="' + html.escape(release["url"], quote=True) + '">查看 GitHub 发布详情</a>'
    header = ("<b>AWBotHub " + html.escape(release["tag"]) + " · " + kind + "</b>\n"
              + date + "（北京时间）\n\n<b>更新内容</b>\n")
    available = PHOTO_CAPTION_LIMIT - _visible_units(header + "\n\n" + footer)
    caption = header + _photo_body_caption(body, available) + "\n\n" + footer
    selected = []
    size = 0
    shortened = False
    for line in body.split("\n"):
        remaining = source_limit - size
        if len(selected) >= line_limit or remaining <= 0:
            shortened = True
            break
        if _units(line) > remaining:
            selected.append(next(_pieces(line, remaining)))
            shortened = True
            break
        selected.append(line)
        size += _units(line) + 1
    # Image text is readable source, not another copyable-action caption.
    # The real caption above already retains the clickable official link;
    # a percent-encoded long tag must not hit the helper's stricter caption cap.
    content = "\n".join(html.escape(line) for line in selected)
    if shortened:
        content += "\n\n<blockquote>发布说明较长，海报仅展示部分原文；完整内容请打开 GitHub 发布链接。</blockquote>"
    content += "\n\nGitHub 完整发布说明：" + html.escape(release["url"])
    details = (kind + " · " + date + " 北京时间", release["name"],
               "发布说明为节选，完整内容请打开原文。" if shortened else "更新内容与原文链接见下方。")
    return caption, content, details


def _selected_bot(ctx):
    settings = ctx.settings
    specs = {str(spec.id): str(spec.token or "").strip() for spec in settings.bot_specs()}
    routes = getattr(settings, "bot_routing", {}) or {}
    route = str(routes.get(ctx.plugin_id, "") or "").strip()
    if route:
        for candidate in route.split(","):
            if specs.get(candidate.strip()):
                return candidate.strip(), specs[candidate.strip()]
        raise PublishError("插件指定的渠道没有可用 Telegram Bot，请在平台选择 Bot")
    selected = str(getattr(ctx, "bot_id", "") or getattr(settings, "default_bot_id", "default") or "default")
    token = specs.get(selected, "")
    if not token:
        raise PublishError("平台尚未配置当前 Telegram Bot，请先在平台添加 Bot")
    return selected, token


def _selected_token(ctx):
    return _selected_bot(ctx)[1]


class ReleasePublisher:
    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = asyncio.Lock()
        self.state = None
        self.identity = None
        self.identity_key = ""

    async def load(self):
        if self.state is not None:
            return
        state = await self.ctx.storage.get(STATE_KEY, None)
        if state is not None and (not isinstance(state, dict) or state.get("schema") != 1):
            raise PublishError("版本缓存格式异常，已停止发布；请保留数据并检查插件存储")
        candidate = copy.deepcopy(state) if state else {
            "schema": 1, "repository": REPOSITORY, "latest": None, "etag": "", "targets": {}, "aliases": {},
        }
        repository = candidate.get("repository")
        if repository not in (None, LEGACY_REPOSITORY, REPOSITORY):
            raise PublishError("版本缓存仓库不匹配，已停止发布；请保留发送记录并检查插件存储")
        migrating_repository = repository != REPOSITORY
        if not isinstance(candidate.get("targets"), dict) or not isinstance(candidate.get("aliases"), dict):
            raise PublishError("发送记录格式异常，已停止发布，避免重复发送")
        def restore_release(latest):
            try:
                original = {**latest, "prerelease": latest.get("prerelease", False)}
                checked = normalize_release({"id": latest["id"], "tag_name": latest["tag"],
                                             "published_at": latest["published_at"],
                                             "name": latest["name"], "body": latest["body"],
                                             "prerelease": original["prerelease"]}, allow_prereleases=True)
                # Accept only the exact URL generated by the former plugin,
                # never arbitrary hosts or repositories.
                # Keep message text/IDs unchanged so the normal editor updates links in place.
                legacy_url = LEGACY_RELEASES + "/tag/" + quote(checked["tag"], safe="")
                if migrating_repository and original.get("url") == legacy_url:
                    original["url"] = checked["url"]
                if checked != original:
                    raise ValueError
                return checked
            except (AttributeError, KeyError, TypeError, ValueError):
                raise PublishError("最新版本缓存异常，已停止发布，避免误发旧版") from None
        legacy_latest = candidate.get("latest")
        if legacy_latest is not None:
            candidate["latest"] = restore_release(candidate["latest"])
        pages = candidate.get("list_pages", {})
        if not isinstance(pages, dict):
            raise PublishError("预发行列表缓存异常，已停止发布")
        for page in pages.values():
            if not isinstance(page, dict) or not isinstance(page.get("has_next"), bool):
                raise PublishError("预发行分页缓存异常，已停止发布")
            if page.get("candidate") is not None:
                page["candidate"] = restore_release(page["candidate"])
        for record in candidate["targets"].values():
            if not isinstance(record, dict) or not isinstance(record.get("message_ids"), list) or not isinstance(record.get("parts"), list):
                raise PublishError("发送记录异常，已停止发布，避免重复发送")
            if len(record["message_ids"]) > len(record["parts"]) or not record["parts"]:
                raise PublishError("发送进度异常，已停止发布，避免重复发送")
            # Previous releases kept the originally sent text in parts. Migrate
            # it before any current GitHub content replaces that desired text.
            if "sent_parts" not in record:
                record["sent_parts"] = list(record["parts"][:len(record["message_ids"])])
            if (not isinstance(record["sent_parts"], list)
                    or len(record["sent_parts"]) != len(record["message_ids"])
                    or any(not isinstance(part, str) for part in record["sent_parts"])):
                raise PublishError("正文同步进度异常，已停止发布，避免误改消息")
            media = record.get("media")
            if media is not None:
                if (not isinstance(media, dict) or media.get("type") != "photo"
                        or type(media.get("revision")) is not int or media.get("revision") != 1 or len(record["parts"]) != 1
                        or len(record["message_ids"]) > 1
                        or any(type(mid) is not int or mid <= 0 for mid in record["message_ids"])
                        or any(not isinstance(part, str) for part in record["parts"])
                        or (record.get("inflight") is not None and (type(record["inflight"]) is not int or record["inflight"] != 0))
                        or media.get("style", "poster") not in ("poster", "receipt")
                        or not re.fullmatch(r"[0-9a-f]{64}", str(media.get("digest", "")))
                        or not re.fullmatch(r"[0-9a-f]{64}" if record["message_ids"] else r"", str(media.get("sent_digest", "")))):
                    raise PublishError("海报发送记录异常，已停止发布，避免重复发送或误改消息")
        if migrating_repository and candidate.get("latest") is None and candidate["targets"]:
            raise PublishError("旧仓库发布记录缺少最新版本依据，已停止迁移，避免重复发送")
        if migrating_repository:
            # ETags belong to their original request URI. Preserve the latest-version
            # high-water mark and every delivery record, but fetch the new endpoints
            # unconditionally before sending or editing any announcement.
            candidate["repository"] = REPOSITORY
            candidate["etag"] = ""
            for page in pages.values():
                page["etag"] = ""
            latest = candidate.get("latest")
            if latest and (repository == LEGACY_REPOSITORY or legacy_latest.get("url") ==
                           LEGACY_RELEASES + "/tag/" + quote(latest["tag"], safe="")):
                # The new platform is a different GitHub repository. The same
                # version may therefore have a different release ID. Persist
                # this narrow provenance before fetching the new repository.
                candidate["repository_migration"] = {
                    "from": LEGACY_REPOSITORY, "to": REPOSITORY, "state": "pending",
                    "release_id": latest["id"], "tag": latest["tag"],
                }
        migration = candidate.get("repository_migration")
        if migration is not None:
            if (not isinstance(migration, dict) or migration.get("from") != LEGACY_REPOSITORY
                    or migration.get("to") != REPOSITORY
                    or migration.get("state") not in ("pending", "mapped", "superseded")
                    or type(migration.get("release_id")) is not int or migration["release_id"] <= 0
                    or not isinstance(migration.get("tag"), str) or not migration["tag"].strip()
                    or len(migration["tag"]) > 200):
                raise PublishError("仓库迁移来源记录异常，已停止发布，避免重复发送")
            if migration["state"] == "pending" and (not candidate.get("latest") or
                    candidate["latest"]["id"] != migration["release_id"] or
                    candidate["latest"]["tag"] != migration["tag"]):
                raise PublishError("待迁移版本与缓存不匹配，已停止发布，避免误改消息")
            if migration["state"] == "mapped" and (type(migration.get("new_release_id")) is not int
                    or migration["new_release_id"] <= 0):
                raise PublishError("仓库迁移结果记录异常，已停止发布，避免重复发送")
        self.state = candidate
        if migrating_repository:
            await self._save()

    async def _save(self):
        await self.ctx.storage.set(STATE_KEY, copy.deepcopy(self.state))

    async def _read(self, method, url, *, limit, **kwargs):
        async with self.ctx.http.stream(method, url, timeout=20, follow_redirects=False, **kwargs) as response:
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body) > limit:
                    raise PublishError("接口响应过大，已停止处理")
            return response.status_code, dict(response.headers), bytes(body)

    async def _github_page(self, url, etag=""):
        if time.time() < self.state.get("github_retry_at", 0):
            raise PublishError("GitHub 请求限流，等待冷却后再检查；不会发布旧缓存")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "AWBotHub-developer-assistant/0.0.8",
                   "X-GitHub-Api-Version": "2022-11-28"}
        if etag:
            headers["If-None-Match"] = etag
        try:
            status, response_headers, body = await self._read("GET", url, limit=2 * 1024 * 1024, headers=headers)
        except PublishError:
            raise
        except Exception as exc:
            raise PublishError("GitHub 请求失败（%s），请检查平台代理和网络；不会发布旧缓存" % type(exc).__name__) from None
        response_headers = {k.lower(): v for k, v in response_headers.items()}
        self.state["checked_at"] = _stamp()
        if status == 304:
            if not etag:
                raise PublishError("GitHub 返回 304 但没有对应类型的缓存，已停止发布")
            return status, response_headers, None
        if status in {403, 429}:
            try:
                reset = float(response_headers.get("x-ratelimit-reset", 0))
                retry = float(response_headers.get("retry-after", 900))
            except (ValueError, TypeError):
                reset, retry = 0, 900
            self.state["github_retry_at"] = max(time.time() + max(300, retry), reset)
            await self._save()
            raise PublishError("GitHub 返回 HTTP %s，可能请求限流；冷却后再检查，不会发布旧缓存" % status)
        if status != 200:
            raise PublishError("GitHub 版本接口返回 HTTP %s，已停止发布" % status)
        try:
            return status, response_headers, json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise PublishError("GitHub 返回的内容不是有效版本 JSON，已停止发布") from None

    async def _fetch_latest(self):
        include = bool(self.ctx.config.get("include_prereleases", False))
        if include:
            previous_pages, pages, candidates = self.state.get("list_pages", {}), {}, []
            for number in range(1, 11):
                key = str(number)
                cached = previous_pages.get(key, {})
                status, headers, data = await self._github_page(
                    LIST_API + f"?per_page=100&page={number}", cached.get("etag", ""))
                if status == 304:
                    if not cached:
                        raise PublishError("GitHub 预发行列表缺少对应分页缓存，已停止发布")
                    page = copy.deepcopy(cached)
                    if re.search(r'rel="next"', headers.get("link", "")):
                        page["has_next"] = True
                else:
                    if not isinstance(data, list):
                        raise PublishError("GitHub 发布列表格式异常，已停止发布")
                    eligible = [normalize_release(item, allow_prereleases=True) for item in data
                                if not isinstance(item, dict) or not item.get("draft")]
                    page = {"etag": headers.get("etag", ""),
                            "has_next": len(data) == 100 or bool(re.search(r'rel="next"', headers.get("link", ""))),
                            "candidate": max(eligible, key=lambda item: (item["timestamp"], item["id"])) if eligible else None}
                pages[key] = page
                if page["candidate"] is not None:
                    candidates.append(page["candidate"])
                if not page["has_next"]:
                    break
            else:
                raise PublishError("GitHub 发布列表已达到 1000 条扫描上限，无法确认完整性；已停止发布而非发送不完整结果")
            if not candidates:
                raise PublishError("GitHub 暂无可发布版本（草稿不会发送）")
            release = max(candidates, key=lambda item: (item["timestamp"], item["id"]))
            self.state["list_pages"] = pages
        else:
            matching_cache = self.state.get("etag_mode", "stable") == "stable" and self.state.get("latest") and not self.state["latest"].get("prerelease")
            status, headers, data = await self._github_page(API, self.state.get("etag", "") if matching_cache else "")
            release = self.state["latest"] if status == 304 else normalize_release(data)
        previous = self.state.get("latest")
        migration = self.state.get("repository_migration") or {}
        migrate_same_tag = (migration.get("state") == "pending" and previous is not None
                            and previous["id"] == migration["release_id"]
                            and previous["tag"] == release["tag"] == migration["tag"])
        if previous:
            before, after = _version(previous["tag"]), _version(release["tag"])
            older_number = before is not None and after is not None and after < before
            repeated_tag = release["id"] != previous["id"] and release["tag"] == previous["tag"]
            renamed_release = release["id"] == previous["id"] and release["tag"] != previous["tag"]
            older_publication = (release["timestamp"], release["id"]) < (previous["timestamp"], previous["id"])
            if older_number or renamed_release or ((older_publication or repeated_tag) and not migrate_same_tag):
                raise PublishError("GitHub 最新版本比本地记录更旧或版本号重复，已阻止回退发布（缓存 %s，接口 %s）" % (previous["tag"], release["tag"]))
        if migration.get("state") == "pending":
            if migrate_same_tag:
                if any(record.get("release_id") == migration["release_id"] and
                       record.get("tag") != migration["tag"] for record in self.state["targets"].values()):
                    raise PublishError("旧仓库目标版本记录不一致，已停止迁移，避免重复发送")
                for record in self.state["targets"].values():
                    if record.get("release_id") == migration["release_id"] and record.get("tag") == migration["tag"]:
                        record["release_id"] = release["id"]
                migration.update(state="mapped", new_release_id=release["id"])
            else:
                # A genuinely newer version must follow the normal new-release
                # path. Never reuse an older version's announcement as its anchor.
                migration["state"] = "superseded"
        self.state.update(latest=release, etag_mode="all" if include else "stable", github_retry_at=0)
        if not include and status != 304:
            self.state["etag"] = headers.get("etag", "")
        await self._save()
        return release

    async def _bot(self, token, method, payload, *, files=None):
        creates_message = method in {"sendMessage", "sendPhoto"}
        options = {"json": payload}
        if files is not None:
            # httpx encodes the upload through the platform's existing HTTP
            # client, keeping its configured proxy and transport ownership.
            options = {"data": {key: value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                                for key, value in payload.items()}, "files": files}
        try:
            status, _, body = await self._read("POST", "https://api.telegram.org/bot" + token + "/" + method,
                                             limit=256 * 1024, **options)
        except Exception as exc:
            raise BotError("Telegram %s 请求中断（%s）" % (method, type(exc).__name__),
                           uncertain=creates_message) from None
        try:
            data = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise BotError("Telegram %s 返回非 JSON（HTTP %s）" % (method, status),
                           uncertain=creates_message, http_status=status) from None
        if not isinstance(data, dict) or data.get("ok") is not True or status != 200:
            description = str(data.get("description") or "响应异常") if isinstance(data, dict) else "响应异常"
            description = description.replace(token, "***")[:220]
            if (method in {"editMessageText", "editMessageMedia", "editMessageCaption"} and status == 400 and isinstance(data, dict)
                    and data.get("ok") is False and data.get("error_code") == 400
                    and description.lower().startswith("bad request: message is not modified")):
                # The previous edit may have reached Telegram before a timeout
                # or restart. This is an acknowledgement, not a new send.
                return {"message_id": payload["message_id"]}
            parameters = data.get("parameters", {}) if isinstance(data, dict) else {}
            try:
                retry = int(parameters.get("retry_after", 0)) if isinstance(parameters, dict) else 0
            except (ValueError, TypeError):
                retry = 0
            explicit_rejection = isinstance(data, dict) and data.get("ok") is False and status < 500
            raise BotError("Telegram %s：%s" % (method, description),
                           uncertain=creates_message and not explicit_rejection, retry_after=retry,
                           error_code=data.get("error_code", 0) if isinstance(data, dict) else 0, http_status=status)
        return data.get("result")

    async def _bot_id(self, token):
        key = hashlib.sha256(token.encode()).hexdigest()
        if key != self.identity_key:
            me = await self._bot(token, "getMe", {})
            if not isinstance(me, dict) or me.get("is_bot") is not True or not isinstance(me.get("id"), int):
                raise PublishError("平台凭据不是有效 Telegram Bot，禁止使用用户账号发布")
            self.identity, self.identity_key = me["id"], key
        return self.identity

    async def _photo_bytes(self, release, *, style=None):
        caption = render_photo_content(release)[0]
        try:
            from ._poster import prepare_poster
            # Very long release names/URLs also take image rows. All retries
            # stay local and keep an explicit excerpt notice and original link.
            for source_limit, line_limit in ((POSTER_SOURCE_LIMIT, POSTER_LINE_LIMIT), (2400, 60), (1600, 40)):
                _, content, details = render_photo_content(release, source_limit=source_limit, line_limit=line_limit)
                try:
                    image, _ = await prepare_poster(
                        content, title="AWBotHub 版本发布", value=release["tag"],
                        details=details, theme="blue", style=_photo_style(self.ctx.config) if style is None else style,
                    )
                    break
                except ValueError:
                    if source_limit == 1600:
                        raise
            data = image.getvalue()
            if not data:
                raise ValueError("empty image")
        except Exception as exc:
            raise PublishError("发布海报未生成（%s），本轮未发送；请检查图片依赖、字体与说明长度" % type(exc).__name__) from None
        return data, caption

    async def _destination(self, token, bot_id, target):
        chat = await self._bot(token, "getChat", {"chat_id": int(target) if target.startswith("-") else target})
        if not isinstance(chat, dict) or chat.get("type") not in {"group", "supergroup", "channel"}:
            raise PublishError("目标不是群组或频道，不支持向用户私聊发布")
        chat_id = chat.get("id")
        if not isinstance(chat_id, int) or chat_id >= 0:
            raise PublishError("Telegram 返回的群组或频道 ID 无效")
        member = await self._bot(token, "getChatMember", {"chat_id": chat_id, "user_id": bot_id})
        if not isinstance(member, dict):
            raise PublishError("无法确认 Bot 的管理员权限")
        if member.get("status") != "creator":
            if member.get("status") != "administrator":
                raise PublishError("请将平台 Bot 设为目标群组或频道的管理员，并授予发消息和置顶权限")
            if chat["type"] == "channel":
                if not member.get("can_post_messages") or not member.get("can_edit_messages"):
                    raise PublishError("频道 Bot 缺少发布消息或编辑消息（置顶）权限")
            elif not member.get("can_pin_messages"):
                raise PublishError("群组 Bot 缺少置顶消息权限")
        key = f"{bot_id}:{chat_id}"
        self.state["aliases"][f"{bot_id}:{target}"] = key
        return key, chat_id, str(chat.get("title") or target)

    async def _outcome(self, ok, message):
        self.state["last_result"] = message
        await self._save()
        if self.ctx.config.get("last_result") != message:
            self.ctx.update_config({"last_result": message})
        return {"ok": ok, "message": message}

    async def _fetch_record_release(self, record):
        """Recover this announcement's source, never replace it with latest."""
        release_id, tag = record.get("release_id"), record.get("tag")
        if type(release_id) is not int or release_id <= 0 or not isinstance(tag, str) or not tag:
            raise PublishError("原公告缺少有效版本记录，未修改")
        migration = self.state.get("repository_migration") or {}
        if (migration.get("state") in {"pending", "superseded"}
                and release_id == migration.get("release_id") and tag == migration.get("tag")):
            raise PublishError("旧仓库公告尚未确认对应版本，未修改")
        latest = self.state.get("latest")
        if latest and latest["id"] == release_id and latest["tag"] == tag:
            return copy.deepcopy(latest)
        _, _, data = await self._github_page(LIST_API + "/" + str(release_id))
        release = normalize_release(data, allow_prereleases=True)
        if release["id"] != release_id or release["tag"] != tag:
            raise PublishError("GitHub 版本与原公告不一致，未修改")
        return release

    async def _save_reformat_record(self, key, **changes):
        record = self.state["targets"][key]
        before = copy.deepcopy(record)
        record.update(changes)
        try:
            await self._save()
        except BaseException:
            record.clear()
            record.update(before)
            raise

    async def reformat_existing(self):
        """An explicit edit-only action: no send, pin, delete or image upload."""
        if self.lock.locked():
            return {"ok": False, "message": "正在检查或更新公告，请稍候再试"}
        async with self.lock:
            try:
                await self.load()
                return await self._reformat_existing_locked()
            except Exception as exc:
                message = str(exc) if isinstance(exc, PublishError) else "原公告格式更新失败（%s），可稍后重试；不会重新发送" % type(exc).__name__
                self.ctx.log.warning(message)
                if self.state is not None:
                    try:
                        return await self._outcome(False, message)
                    except Exception:
                        pass
                return {"ok": False, "message": message}

    async def _reformat_existing_locked(self):
        targets = parse_targets(self.ctx.config.get("targets", ""))
        if time.time() < self.state.get("telegram_retry_at", 0):
            return await self._outcome(False, "Telegram 正在限流，冷却后再更新原公告；不会重新发送")
        token = _selected_token(self.ctx)
        bot_id = await self._bot_id(token)
        edited_count, unchanged, skipped = 0, 0, 0
        errors, seen, releases = [], set(), {}
        for target in targets:
            known = self.state["aliases"].get(f"{bot_id}:{target}")
            if known is None and target.startswith("-"):
                known = f"{bot_id}:{target}"
            if not isinstance(known, str) or not re.fullmatch(str(bot_id) + r":-\d+", known):
                skipped += 1
                continue
            if known in seen:
                continue
            seen.add(known)
            record = self.state["targets"].get(known)
            if not record or not record.get("message_ids"):
                skipped += 1
                continue
            try:
                if record.get("inflight") is not None:
                    raise PublishError("原公告发送结果待核对，未修改")
                if any(type(mid) is not int or mid <= 0 for mid in record["message_ids"]):
                    raise PublishError("原公告消息 ID 异常，未修改")
                key, chat_id, _ = await self._destination(token, bot_id, target)
                if key != known:
                    raise PublishError("目标已变化，与原公告群组或频道不一致，未修改")
                source_key = (record.get("release_id"), record.get("tag"))
                if source_key not in releases:
                    releases[source_key] = await self._fetch_record_release(record)
                release = releases[source_key]
                if release["id"] != record.get("release_id") or release["tag"] != record.get("tag"):
                    raise PublishError("发布来源与原公告版本不一致，未修改")
                desired = _target_parts(release, render_messages(release), record)
                if len(desired) > len(record["message_ids"]):
                    raise PublishError("更新说明需要更多续段，本操作只编辑原消息，未新增或修改")
                if desired == record["sent_parts"]:
                    if record["parts"] != desired:
                        await self._save_reformat_record(key, parts=desired)
                    unchanged += 1
                    continue
                await self._save_reformat_record(key, parts=desired)
                for index, part in enumerate(desired):
                    if record["sent_parts"][index] == part:
                        continue
                    if edited_count >= MESSAGE_BUDGET:
                        raise PublishError("本轮已达编辑上限，请再次点击继续；已更新的消息不会重复处理")
                    message_id = record["message_ids"][index]
                    if record.get("media"):
                        method, payload = "editMessageCaption", {"caption": part}
                    else:
                        method, payload = "editMessageText", {"text": part, "link_preview_options": {"is_disabled": True}}
                    edited = await self._bot(token, method, {
                        "chat_id": chat_id, "message_id": message_id, "parse_mode": "HTML", **payload,
                    })
                    if not isinstance(edited, dict) or type(edited.get("message_id")) is not int or edited["message_id"] != message_id:
                        raise BotError("Telegram 未确认原消息编辑，可稍后重试；不会重新发送")
                    sent_parts = list(record["sent_parts"])
                    sent_parts[index] = part
                    await self._save_reformat_record(key, sent_parts=sent_parts, updated_at=_stamp(), error="")
                    edited_count += 1
                    await asyncio.sleep(0.4)
            except (PublishError, BotError) as exc:
                errors.append(target + "：" + str(exc))
                if isinstance(exc, BotError) and exc.retry_after:
                    self.state["telegram_retry_at"] = time.time() + max(1, exc.retry_after)
                    await self._save()
                    break
                if edited_count >= MESSAGE_BUDGET:
                    break
        message = "原公告格式：已编辑 %s 条，无需更新 %s 个目标，跳过无记录 %s 个目标；未重发、未重新置顶" % (edited_count, unchanged, skipped)
        if errors:
            message += "\n" + "\n".join(errors)
        return await self._outcome(not errors, message)

    async def check(self):
        if self.lock.locked():
            return {"ok": False, "message": "正在检查或发布，请稍候；不会并行重复发送"}
        async with self.lock:
            try:
                await self.load()
                return await self._check_locked()
            except Exception as exc:
                message = str(exc) if isinstance(exc, PublishError) else "检查失败（%s），请检查网络或插件存储" % type(exc).__name__
                self.ctx.log.warning(message)
                if self.state is None:
                    return {"ok": False, "message": message}
                return await self._outcome(False, message)

    async def _check_locked(self):
        targets = parse_targets(self.ctx.config.get("targets", ""))
        release = await self._fetch_latest()
        release_parts = render_messages(release)
        photo_caption = render_photo_content(release)[0]
        photo_digest = _photo_digest(release)
        photo_style = _photo_style(self.ctx.config)
        photo_asset = None
        if time.time() < self.state.get("telegram_retry_at", 0):
            return await self._outcome(False, "Telegram 正在限流，冷却后再继续最新版本；不会重复已发送内容")
        token = _selected_token(self.ctx)
        bot_id = await self._bot_id(token)
        completed, errors, seen, used, edited_count = 0, [], set(), 0, 0
        for target in targets:
            known = self.state["aliases"].get(f"{bot_id}:{target}")
            previous = self.state["targets"].get(known, {})
            if target.startswith("-") and known in seen:
                continue
            if target.startswith("-") and _record_complete(previous, release, _target_parts(release, release_parts, previous), photo_style):
                seen.add(known)
                completed += 1
                continue
            try:
                key, chat_id, title = await self._destination(token, bot_id, target)
                if key in seen:
                    continue
                seen.add(key)
                record = self.state["targets"].get(key)
                if not record or record.get("release_id") != release["id"]:
                    record = {"release_id": release["id"], "tag": release["tag"], "title": title,
                              "parts": [photo_caption], "message_ids": [], "sent_parts": [], "inflight": None,
                              "pinned": False, "error": "",
                              "media": {"type": "photo", "revision": 1, "digest": photo_digest, "sent_digest": "", "style": photo_style}}
                    self.state["targets"][key] = record
                    await self._save()
                if record.get("inflight") is not None:
                    raise PublishError("上一条发送结果不明确，已暂停此目标以防重复；请先在群/频道核对")
                desired = _target_parts(release, release_parts, record)
                media = record.get("media")
                if record["parts"] != desired or (media and media["digest"] != photo_digest):
                    record["parts"] = desired
                    if media:
                        media["digest"] = photo_digest
                    await self._save()
                if _record_complete(record, release, desired, photo_style):
                    completed += 1
                    continue
                record["error"] = ""
                for part_index, part in enumerate(record["parts"]):
                    if part_index < len(record["message_ids"]):
                        if record["sent_parts"][part_index] == part and (not media or (
                                media["sent_digest"] == photo_digest and media.get("style", "poster") == photo_style)):
                            continue
                        if used >= MESSAGE_BUDGET:
                            break
                        message_id = record["message_ids"][part_index]
                        if media:
                            if photo_asset is None:
                                photo_asset = await self._photo_bytes(release, style=photo_style)
                            edited = await self._bot(token, "editMessageMedia", {
                                "chat_id": chat_id, "message_id": message_id,
                                "media": {"type": "photo", "media": "attach://photo", "caption": part, "parse_mode": "HTML"},
                            }, files={"photo": ("release-poster.png", photo_asset[0], "image/png")})
                        else:
                            edited = await self._bot(token, "editMessageText", {
                                "chat_id": chat_id, "message_id": message_id,
                                "text": part, "parse_mode": "HTML", "link_preview_options": {"is_disabled": True},
                            })
                        if not isinstance(edited, dict) or type(edited.get("message_id")) is not int or edited["message_id"] != message_id:
                            raise BotError("Telegram 未确认原消息编辑，下次将继续编辑，不会重发公告")
                        record["sent_parts"][part_index] = part
                        if media:
                            media["sent_digest"] = photo_digest
                            media["style"] = photo_style
                        record["updated_at"] = _stamp()
                        used += 1
                        edited_count += 1
                        await self._save()
                        await asyncio.sleep(0.4)
                        continue
                    if used >= MESSAGE_BUDGET:
                        break
                    if media and photo_asset is None:
                        photo_asset = await self._photo_bytes(release, style=photo_style)
                    record["inflight"] = part_index
                    await self._save()  # Write ahead: a restart must not blindly resend this part.
                    try:
                        if media:
                            sent = await self._bot(token, "sendPhoto", {
                                "chat_id": chat_id, "caption": part, "parse_mode": "HTML",
                            }, files={"photo": ("release-poster.png", photo_asset[0], "image/png")})
                        else:
                            sent = await self._bot(token, "sendMessage", {
                                "chat_id": chat_id, "text": part, "parse_mode": "HTML",
                                "link_preview_options": {"is_disabled": True},
                            })
                        if not isinstance(sent, dict) or type(sent.get("message_id")) is not int or sent["message_id"] <= 0:
                            raise BotError("Telegram 未返回有效消息 ID，发送结果需要核对", uncertain=True)
                    except BotError as exc:
                        if not exc.uncertain:
                            record["inflight"] = None
                        if exc.retry_after:
                            self.state["telegram_retry_at"] = time.time() + max(1, exc.retry_after)
                        await self._save()
                        raise
                    record["message_ids"].append(sent["message_id"])
                    record["sent_parts"].append(part)
                    if media:
                        media["sent_digest"] = photo_digest
                        media["style"] = photo_style
                    record["inflight"] = None
                    record["updated_at"] = _stamp()
                    used += 1
                    await self._save()
                    await asyncio.sleep(0.4)
                if (len(record["message_ids"]) != len(record["parts"]) or record["sent_parts"] != record["parts"]
                        or (media and (media["sent_digest"] != photo_digest or media.get("style", "poster") != photo_style))):
                    raise PublishError("更新内容较长，本轮已达处理上限；下次只继续尚未发送或编辑的部分")
                if not record["pinned"]:
                    pinned = await self._bot(token, "pinChatMessage", {
                        "chat_id": chat_id, "message_id": record["message_ids"][0], "disable_notification": True,
                    })
                    if pinned is not True:
                        raise PublishError("置顶未获确认；下次只重试置顶，不重发正文")
                    record["pinned"] = True
                    record["updated_at"] = _stamp()
                    await self._save()
                    self.ctx.log.info("%s 已发布并置顶：%s", title, release["tag"])
                completed += 1
            except (PublishError, BotError) as exc:
                safe = str(exc)
                errors.append(target + "：" + safe)
                known = self.state["aliases"].get(f"{bot_id}:{target}")
                record = self.state["targets"].get(known)
                if record and record.get("release_id") == release["id"]:
                    record["error"] = safe
                    await self._save()
                self.ctx.log.warning("%s：%s", target, safe)
                if isinstance(exc, BotError) and exc.retry_after:
                    self.state["telegram_retry_at"] = time.time() + max(1, exc.retry_after)
                    await self._save()
                    break
        message = "最新%s %s：已发布并置顶 %s 个目标%s" % (
            "预发行版" if release.get("prerelease") else "正式版", release["tag"],
            completed, "（本轮未重复发送）" if not used else "")
        if edited_count:
            message += "，本轮已编辑原消息 %s 段" % edited_count
        if errors:
            message += "\n" + "\n".join(errors)
        return await self._outcome(not errors, message)

    async def status(self):
        await self.load()
        latest = self.state.get("latest")
        lines = ["尚未检查 GitHub 最新版本" if not latest else "缓存最新%s：%s" % ("预发行版" if latest.get("prerelease") else "正式版", latest["tag"]),
                 "最近检查：" + self.state.get("checked_at", "尚未检查")]
        for record in self.state["targets"].values():
            if record.get("inflight") is not None:
                state = "发送结果待核对，已暂停"
            elif record.get("message_ids") and record.get("sent_parts") != record["parts"][:len(record["message_ids"])]:
                state = "正文更新未完成，下次继续编辑原消息"
            elif record.get("media") and (record["media"]["sent_digest"] != record["media"]["digest"]
                                          or record["media"].get("style", "poster") != _photo_style(self.ctx.config)):
                state = "海报更新未完成，下次继续编辑原消息"
            elif record.get("pinned") and len(record["message_ids"]) == len(record["parts"]):
                state = "已发送并置顶"
            elif len(record.get("message_ids", [])) == len(record.get("parts", [])):
                state = "已发送，等待置顶"
            else:
                state = "已发送 %d/%d 段" % (len(record.get("message_ids", [])), len(record.get("parts", [])))
            lines.append("%s · %s · %s%s" % (record.get("title", "-"), record.get("tag", "-"), state,
                         " · " + record["error"] if record.get("error") else ""))
        message = "\n".join(lines)
        if self.ctx.config.get("last_result") != message:
            self.ctx.update_config({"last_result": message})
        return {"ok": True, "message": message}

    async def retry_uncertain(self):
        if self.lock.locked():
            return {"ok": False, "message": "正在发布，请稍候再恢复"}
        async with self.lock:
            await self.load()
            targets = parse_targets(self.ctx.config.get("targets", ""))
            bot_id = await self._bot_id(_selected_token(self.ctx))
            latest = self.state.get("latest") or {}
            count = 0
            for target in targets:
                key = self.state["aliases"].get(f"{bot_id}:{target}")
                record = self.state["targets"].get(key, {})
                if record.get("release_id") == latest.get("id") and record.get("inflight") is not None:
                    record.update(inflight=None, error="")
                    count += 1
            await self._save()
        if not count:
            return await self._outcome(True, "没有需要恢复的异常发送记录；成功记录未清除")
        return await self.check()  # Always refresh latest before any resumed send.


def _retire_legacy_ai_config(ctx):
    # The public config API merges updates; clear obsolete standalone settings
    # rather than reaching into platform internals to remove keys. Their hidden
    # schema declarations must remain: even empty keys face strict save checks.
    # No secret is logged, migrated, or used for a fallback request.
    config = ctx.config
    retired = {key: "" for key in ("ai_base_url", "ai_api_key", "ai_model")
               if key in config and config[key] != ""}
    if retired:
        ctx.update_config(retired)


async def setup(ctx):
    from . import __plugin__
    from .interactions import DeveloperAssistant

    _retire_legacy_ai_config(ctx)
    defaults = {key: copy.deepcopy(field["default"]) for key, field in __plugin__["config_schema"].items()
                if "default" in field}
    missing = {k: v for k, v in defaults.items() if k not in ctx.config or ctx.config[k] is None}
    if missing:
        ctx.update_config(missing)
    publisher = ReleasePublisher(ctx)
    await publisher.load()
    from ._surfaces import register, timestamp
    async def dashboard_overview():
        state = publisher.state if isinstance(publisher.state, dict) else {}
        latest = state.get("latest") if isinstance(state.get("latest"), dict) else {}
        saved_targets = state.get("targets") if isinstance(state.get("targets"), dict) else {}
        targets = [row for row in saved_targets.values() if isinstance(row, dict)]
        completed = sum(bool(row.get("pinned")) and isinstance(row.get("parts"), list) and bool(row.get("parts"))
                        and row.get("sent_parts") == row.get("parts")
                        and isinstance(row.get("message_ids"), list)
                        and len(row.get("message_ids", [])) == len(row.get("parts", []))
                        and (not row.get("media") or (row["media"].get("sent_digest") == row["media"].get("digest")
                                                     and row["media"].get("style", "poster") == _photo_style(ctx.config)))
                        and row.get("inflight") is None for row in targets)
        return {"metrics": [{"label": "已同步并置顶", "value": completed, "unit": "个目标"},
                            {"label": "待同步或核对", "value": len(targets) - completed, "unit": "个目标"}],
                "rows": [{"label": "缓存最新版本", "value": str(latest.get("tag") or "尚未检查")[:80]},
                         {"label": "最近检查", "value": timestamp(state.get("checked_at"))}],
                "message": "读取现有发布缓存，不访问 GitHub、不发消息、不改配置；发布结果以目标消息为准。"}
    register(ctx, dashboard_overview, title="开发者助手发布状态")
    ctx.action("run_now", publisher.check)
    ctx.action("reformat_existing", publisher.reformat_existing)
    ctx.action("show_status", publisher.status)
    ctx.action("retry_uncertain", publisher.retry_uncertain)
    assistant = DeveloperAssistant(ctx, publisher)
    await assistant.load()
    ctx.action("refresh_wiki", assistant.refresh_wiki)
    if assistant.enabled:
        # The platform's event registration uses ctx.bot_id, not bot_routing.
        # Select the same Bot as Bot API delivery before registering the listener.
        ctx.bot_id = _selected_bot(ctx)[0]
        ctx.on_message(incoming=True, outgoing=False)(assistant.handle)
    if assistant.enabled or assistant.state["replies"]:
        assistant.start()
        ctx.add_cleanup(assistant.close)
    if ctx.config.get("auto_check", False):
        try:
            minutes = max(5, min(1440, int(ctx.config.get("check_interval", 15))))
        except (ValueError, TypeError):
            minutes = 15
        ctx.schedule_interval("开发者助手·检查最新版本", publisher.check, seconds=minutes * 60)
        ctx.log.info("已启用最新版本检查：每 %s 分钟；仅通过平台 Bot 发布并置顶", minutes)

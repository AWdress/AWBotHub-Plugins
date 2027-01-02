"""Bounded public reads. Relay endpoints and account identities are fixed in code."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class Source:
    name: str
    products: tuple
    url: str
    mode: str = "rss"
    floor: int = 5


OPENAI = ("chatgpt", "codex")
SOURCES = (
    Source("OpenAI", OPENAI, "https://openai.com/news/rss.xml"),
    Source("Codex", ("codex",), "https://learn.chatgpt.com/docs/changelog/rss.xml", floor=30),
    Source("Claude 帮助中心", ("claude",), "https://support.claude.com/sitemap.xml", "claude", 180),
    Source("Anthropic", ("claude",), "https://www.anthropic.com/news", "news", 30),
    Source("Gemini", ("gemini",), "https://blog.google/products-and-platforms/products/gemini/rss/"),
    Source("Grok", ("grok",), "https://docs.grok.com/developers/release-notes", "grok", 30),
    Source("Cursor", ("cursor",), "https://cursor.com/changelog/rss.xml"),
    Source("Copilot", ("copilot",), "https://blog.github.com/changelog/feed/"),
    Source("DeepSeek", ("deepseek",), "https://api-docs.deepseek.com/", "deepseek", 30),
    Source("OpenAI 状态", OPENAI, "https://status.openai.com/history.rss"),
    Source("Claude 状态", ("claude",), "https://status.claude.com/history.rss"),
    Source("Grok 状态", ("grok",), "https://status.x.ai/feed.xml"),
    Source("GitHub 状态", ("copilot",), "https://www.githubstatus.com/history.rss"),
)
ACCOUNTS = {
    "openai": OPENAI, "chatgptapp": ("chatgpt",), "openaidevs": OPENAI,
    "thsottiaux": OPENAI, "claudeai": ("claude",), "anthropicai": ("claude",),
    "bcherny": ("claude",), "geminiapp": ("gemini",), "googleaidevs": ("gemini",),
    "grok": ("grok",), "xai": ("grok",), "spacexsi": ("grok",), "cursor_ai": ("cursor",),
    "github": ("copilot",), "deepseek_ai": ("deepseek",),
}
X = Source("X", (), "https://api.x.com/2/tweets/search/recent", "x", 30)
HOSTS = {urlsplit(s.url).hostname for s in SOURCES} | {
    "developers.openai.com", "chatgpt.com", "github.blog", "docs.x.ai",
    "www.githubstatus.com", "status.anthropic.com", "x.com",
}
# Public RSS endpoints, not a scraper or an X API proxy. Do not add endpoints
# that require login, challenge bypass, or a user's account credentials.
RELAY_URLS = {
    "thsottiaux": ("https://fxtwitter.com/thsottiaux/feed.xml", "https://teapawt.org/thsottiaux/rss",
                   "https://rsshub.rssforever.com/twitter/user/thsottiaux"),
    "bcherny": ("https://fxtwitter.com/bcherny/feed.xml", "https://teapawt.org/bcherny/rss"),
}
RSS_SOURCES = tuple(Source("X RSS · @" + account, ACCOUNTS[account], urls[0], "x_rss", 30)
                    for account, urls in RELAY_URLS.items())


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def safe_url(url):
    try:
        u = urlsplit(url)
        return (len(url) < 700 and u.scheme == "https" and u.netloc in HOSTS
                and not re.search(r'[\s\\<>"\x00-\x1f]', url))
    except ValueError:
        return False


def relay_account(url):
    return next((account for account, urls in RELAY_URLS.items() if url in urls), "")


def original_post(url, account, relay_host):
    """A mirror may only link this account's posts, never arbitrary hosts/accounts."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc not in ("x.com", "twitter.com", relay_host):
            return ""
        match = re.fullmatch(r"/([a-zA-Z0-9_]{1,15})/status/([0-9]{1,25})/?", parsed.path)
        if not match or match[1].lower() != account:
            return ""
        return f"https://x.com/{account}/status/{match[2]}"
    except ValueError:
        return ""


def clean(value):
    return " ".join(value.split())


def plain(html):
    if "<" not in html:
        return clean(html)
    return clean(BeautifulSoup(html[:80000], "html.parser").get_text(" ", strip=True))


def stamp(value):
    try:
        dt = (datetime.fromisoformat(value.replace("Z", "+00:00")) if value[:1].isdigit()
              else parsedate_to_datetime(value))
        return int(dt.timestamp()) if dt.tzinfo else 0
    except (ValueError, TypeError, OverflowError):
        return 0


@dataclass
class Post:
    url: str
    title: str
    text: str = ""
    date: int = 0
    products: tuple = ()
    detail: bool = False
    context: tuple = ()

    @property
    def fingerprint(self):
        return digest(self.title + "\n" + self.text)


def parse(source, data):
    # HTML lists may contain the same story in both featured and normal sections.
    rows = {}
    if source.mode in ("rss", "x_rss"):
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            raise ValueError("XML")
        items = ET.fromstring(data).findall("channel/item")
        if not items:
            raise ValueError("RSS")
        for item in items[:120 if source.mode == "x_rss" else 35]:
            link = (item.findtext("link") or "").strip()
            account = relay_account(source.url) if source.mode == "x_rss" else ""
            if source.mode == "x_rss":
                if not account:
                    raise ValueError("RSS account")
                link = original_post(link, account, urlsplit(source.url).netloc)
            if not safe_url(link):
                continue
            title = clean(item.findtext("title") or "")
            body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or item.findtext("description") or ""
            if account:
                # Retweets are not an announcement by the monitored account.
                if re.match(r"(?i)^(?:RT\s+(?:by\b|@)|retweet\b)", title):
                    continue
                body, title = body or title, "@" + account
                # A quoted post is background, not a statement by this author.
                quoted = BeautifulSoup(body[:80000], "html.parser")
                for block in quoted.select("blockquote, .rsshub-quote"):
                    block.decompose()
                body = quoted.get_text(" ", strip=True)
            if source.products == ("copilot",) and "copilot" not in (title + body).lower():
                continue
            rows[link] = Post(link, title, plain(body)[:18000], stamp(item.findtext("pubDate") or ""),
                              ACCOUNTS[account] if account else (),
                              detail=source.name in ("OpenAI", "Gemini"))
    elif source.mode == "claude":
        # The multilingual sitemap is large. Only English campaign articles are candidates.
        links = re.findall(rb"<loc>(https://support\.claude\.com/en/articles/[\w-]+)</loc>", data)
        if not links:
            raise ValueError("sitemap")
        for value in links:
            link = value.decode()
            if re.search(r"why-is-a-coupon|what-is-a-limit-reset", link):
                continue
            if re.search(r"promot|holiday|bonus|double-|limit-reset|usage-reset|free-usage|temporary|limited-time|extra-usage", link):
                rows[link] = Post(link, link.rsplit("/", 1)[-1].replace("-", " "), detail=True)
    else:
        soup = BeautifulSoup(data, "html.parser", from_encoding="utf-8")
        if source.mode == "grok":
            for heading in soup.select("main h3[id]")[:25]:
                link = source.url + "#" + heading["id"]
                parts = []
                for node in heading.find_all_next(["h2", "h3", "p", "li"]):
                    if node.name in ("h2", "h3"):
                        break
                    if not node.find_parent("li"):
                        parts.append(node.get_text(" ", strip=True))
                rows[link] = Post(link, heading.get_text(strip=True), clean(" ".join(parts))[:12000])
        else:
            path = r"/news/news\d+/?$" if source.mode == "deepseek" else r"/news/[\w-]+/?$"
            for anchor in soup.select("a[href]"):
                href = anchor["href"]
                if not re.fullmatch(path, href) or href in ("/news/announcements", "/news/policy"):
                    continue
                link = urljoin(source.url, href)
                title = clean(anchor.get_text(" ", strip=True))
                if link not in rows or len(rows[link].title) < len(title):
                    rows[link] = Post(link, title or href, detail=True)
        if not rows:
            raise ValueError("HTML")
    return [p for p in rows.values() if safe_url(p.url)][:120 if source.mode == "x_rss" else 40]


def article(data):
    soup = BeautifulSoup(data, "html.parser", from_encoding="utf-8")
    body = soup.select_one("article") or soup.select_one("main")
    if not body:
        raise ValueError("article")
    for el in body.select("nav, footer, aside, style, script, button"):
        el.decompose()
    text = clean(body.get_text(" ", strip=True))
    if len(text) < 50:
        raise ValueError("article")
    return text[:24000]


def x_query(products):
    names = [name for name, tags in ACCOUNTS.items() if set(tags).intersection(products)]
    return ("(" + " OR ".join("from:" + n for n in names) +
            ') (reset OR limits OR credits OR free OR double OR 2x OR promotion OR discount OR usage OR bonus OR 重置 OR 翻倍 OR 免费) -is:retweet')


def parse_x(data):
    page = json.loads(data)
    if page.get("errors") or "meta" not in page:
        raise ValueError("X")
    authors = {user["id"]: user["username"].lower() for user in page.get("includes", {}).get("users", [])}
    posts = {}
    for item in page.get("data", []):
        name = authors.get(item.get("author_id"))
        if name not in ACCOUNTS or not re.fullmatch(r"\d+", item["id"]):
            continue
        original = (item.get("edit_history_tweet_ids") or [item["id"]])[0]
        if not re.fullmatch(r"\d+", original):
            continue
        url = f"https://x.com/{name}/status/{original}"
        body = item.get("note_tweet", {}).get("text") or item["text"]
        posts.setdefault(url, Post(url, "@" + name, clean(body)[:12000],
                                   stamp(item["created_at"]), ACCOUNTS[name]))
    return list(posts.values())


class FetchError(Exception):
    pass


async def read_timeline(ctx, source, cache, now):
    """Fail over within one logical account; caches never cross providers."""
    account = relay_account(source.url)
    if not account or source.mode != "x_rss":
        raise ValueError("RSS account")
    errors = []
    best = None
    combined = {}
    endpoints = RELAY_URLS[account]
    for index, url in enumerate(endpoints):
        provider = urlsplit(url).netloc
        cached = cache if cache.get("via") == provider else {}
        try:
            # Each endpoint has a reserved slice inside the RSS scan budget.
            # The primary feed includes history and can take over 10 seconds.
            async with asyncio.timeout((21, 12, 18)[index] if len(endpoints) == 3 else 18):
                data, headers = await read(ctx, url, cached, relay=True)
            if data is None:
                # Even 304 responses must not keep a stopped mirror looking healthy.
                if not cached.get("latest") or now - cached["latest"] > 7 * 86400:
                    raise FetchError("RSS 动态超过 7 天未更新")
                valid, latest = None, cached["latest"]
            else:
                endpoint = Source(source.name, source.products, url, "x_rss", source.floor)
                posts = await asyncio.to_thread(parse, endpoint, data)
                valid = [p for p in posts if p.date and p.date <= now + 300]
                if not valid:
                    raise FetchError("RSS 未包含目标账号的有效动态")
                latest = max(p.date for p in valid)
            if now - latest > 7 * 86400:
                raise FetchError("RSS 动态超过 7 天未更新")
            for post in valid or ():
                combined.setdefault(post.url, post)
            if best is None or latest > best[1]["latest"]:
                best = valid, dict(headers, via=provider, latest=latest)
            if now - latest <= 86400 and (valid is None or len(valid) > 5 or index > 0):
                break
        except Exception as exc:
            errors.append(str(exc) if isinstance(exc, FetchError) else type(exc).__name__)
    if best is not None:
        posts, meta = best
        if combined:
            combined.update({p.url: p for p in posts or ()})
            return sorted(combined.values(), key=lambda p: p.date, reverse=True), meta
        return best
    raise FetchError("RSS 来源不可用：" + " / ".join(dict.fromkeys(errors)))


async def read(ctx, url, cache, *, token="", params=None, relay=False):
    headers = {}
    if token:
        if url != X.url:
            raise ValueError("X")
        headers["Authorization"] = "Bearer " + token
    elif not (relay_account(url) if relay else safe_url(url)):
        raise ValueError("URL")
    elif cache.get("etag"):
        headers["If-None-Match"] = cache["etag"]
    elif cache.get("modified"):
        headers["If-Modified-Since"] = cache["modified"]
    limit = 16_000_000 if url.endswith("sitemap.xml") else 6_000_000
    async with asyncio.timeout(22 if relay else 18):
        for _ in range(4):
            async with ctx.http.stream("GET", url, params=params, headers=headers,
                                       timeout=20 if relay else 12, follow_redirects=False) as response:
                status = response.status_code
                if status == 304 and not token:
                    return None, {}
                if not token and status in (301, 302, 303, 307, 308):
                    if relay:
                        raise FetchError("RSS 地址已重定向，暂停该来源")
                    url = urljoin(url, response.headers["location"])
                    if not safe_url(url):
                        raise ValueError("redirect")
                    continue
                if status != 200:
                    raise FetchError(f"HTTP {status}")
                data = bytearray()
                async for block in response.aiter_bytes():
                    if len(data) + len(block) > limit:
                        raise FetchError("响应过大")
                    data.extend(block)
                return bytes(data), {"etag": response.headers.get("etag", "")[:256],
                                     "modified": response.headers.get("last-modified", "")[:128]}
    raise FetchError("重定向过多")

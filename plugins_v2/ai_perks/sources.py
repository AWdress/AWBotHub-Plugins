"""Bounded, conditional reads of public announcements. No user-supplied URLs."""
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
    "thsottiaux": ("codex",), "claudeai": ("claude",), "anthropicai": ("claude",),
    "bcherny": ("claude",), "geminiapp": ("gemini",), "googleaidevs": ("gemini",),
    "grok": ("grok",), "xai": ("grok",), "spacexsi": ("grok",), "cursor_ai": ("cursor",),
    "github": ("copilot",), "deepseek_ai": ("deepseek",),
}
X = Source("X", (), "https://api.x.com/2/tweets/search/recent", "x", 30)
HOSTS = {urlsplit(s.url).hostname for s in SOURCES} | {
    "developers.openai.com", "chatgpt.com", "github.blog", "docs.x.ai",
    "www.githubstatus.com", "status.anthropic.com", "x.com",
}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def safe_url(url):
    try:
        u = urlsplit(url)
        return (len(url) < 700 and u.scheme == "https" and u.netloc in HOSTS
                and not re.search(r'[\s\\<>"\x00-\x1f]', url))
    except ValueError:
        return False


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

    @property
    def fingerprint(self):
        return digest(self.title + "\n" + self.text)


def parse(source, data):
    # HTML lists may contain the same story in both featured and normal sections.
    rows = {}
    if source.mode == "rss":
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            raise ValueError("XML")
        items = ET.fromstring(data).findall("channel/item")
        if not items:
            raise ValueError("RSS")
        for item in items[:35]:
            link = (item.findtext("link") or "").strip()
            if not safe_url(link):
                continue
            title = clean(item.findtext("title") or "")
            body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or item.findtext("description") or ""
            if source.products == ("copilot",) and "copilot" not in (title + body).lower():
                continue
            rows[link] = Post(link, title, plain(body)[:18000], stamp(item.findtext("pubDate") or ""),
                              detail=source.name in ("OpenAI", "Gemini"))
    elif source.mode == "claude":
        # The multilingual sitemap is large. Only English campaign articles are candidates.
        links = re.findall(rb"<loc>(https://support\.claude\.com/en/articles/[\w-]+)</loc>", data)
        if not links:
            raise ValueError("sitemap")
        for value in links:
            link = value.decode()
            if re.search(r"promot|holiday|bonus|double-|limit-reset|free-usage|temporary|limited-time|extra-usage", link):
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
    return [p for p in rows.values() if safe_url(p.url)][:40]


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


async def read(ctx, url, cache, *, token="", params=None):
    headers = {}
    if token:
        if url != X.url:
            raise ValueError("X")
        headers["Authorization"] = "Bearer " + token
    elif not safe_url(url):
        raise ValueError("URL")
    elif cache.get("etag"):
        headers["If-None-Match"] = cache["etag"]
    elif cache.get("modified"):
        headers["If-Modified-Since"] = cache["modified"]
    limit = 16_000_000 if url.endswith("sitemap.xml") else 6_000_000
    async with asyncio.timeout(18):
        for _ in range(4):
            async with ctx.http.stream("GET", url, params=params, headers=headers,
                                       timeout=12, follow_redirects=False) as response:
                status = response.status_code
                if status == 304 and not token:
                    return None, {}
                if not token and status in (301, 302, 303, 307, 308):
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

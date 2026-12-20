"""外部资讯源适配：RSS 抓取与 GitHub Trending 页面解析。"""

from __future__ import annotations

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

from .models import GithubItem, RssItem

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
)

# 数据源（2026-12 实测）：AnyFeeder 转的 RSS 当天更新、带摘要；
# 微博/知乎热搜的 RSS 已不可用（503/404），GitHub Trending 无官方 RSS，仍直接解析页面
CHINA_HOT_FEED = "https://plink.anyfeeder.com/chouti/hot"
WORLD_HOT_FEED = "https://plink.anyfeeder.com/zaobao/realtime/world"
GITHUB_TRENDING = "https://github.com/trending"


def fetch(url: str, timeout: int = 12) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except OSError as exc:
        # 网络类故障是采集预期的边界情况，记录后按空结果继续
        print(f"⚠️ 抓取失败 {url}: {exc}", file=sys.stderr)
        return None


def clean(text: str, maxlen: int = 150) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"&?#\d+;", " ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return (text[:maxlen] + "…") if len(text) > maxlen else text


def parse_rss_items(raw: str, limit: int) -> list[RssItem]:
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []

    results: list[RssItem] = []
    entries = (root.findall(".//item") or root.findall(".//atom:entry", ns))[:limit]
    for entry in entries:
        title = (
            entry.findtext("title") or entry.findtext("atom:title", default="", namespaces=ns) or ""
        ).strip()
        link = entry.findtext("link") or entry.findtext("atom:link", default="", namespaces=ns) or ""
        if not link:
            node = entry.find("atom:link", ns)
            link = node.get("href", "") if node is not None else ""
        desc = entry.findtext("description") or entry.findtext("atom:summary", default="", namespaces=ns) or ""
        if title and link:
            summary = clean(desc, 120)
            # 抽屉热榜的 description 只有一张图和「评论」两个字，没有信息量
            if len(summary) < 8:
                summary = ""
            results.append(RssItem(title=title, url=link.strip(), desc=summary))
    return results


def _rss_top(url: str, n: int) -> list[RssItem]:
    raw = fetch(url, timeout=12)
    if not raw:
        return []
    return parse_rss_items(raw, n)


def get_china_hot(n: int = 8) -> list[RssItem]:
    return _rss_top(CHINA_HOT_FEED, n)


def get_world_hot(n: int = 6) -> list[RssItem]:
    return _rss_top(WORLD_HOT_FEED, n)


GITHUB_TITLE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.DOTALL)
GITHUB_REPO = re.compile(r'href="/([^"/]+/[^"/]+)"')
GITHUB_LANG = re.compile(r'itemprop="programmingLanguage">([^<]+)<')
GITHUB_DESC = re.compile(r'<p class="col-9 color-fg-muted my-1 pr-4">\s*(.*?)\s*</p>', re.DOTALL)
GITHUB_TODAY = re.compile(r"([\d,]+)\s*stars today")


def get_github_trending(n: int = 10) -> list[GithubItem]:
    raw = fetch(GITHUB_TRENDING, timeout=15)
    if not raw:
        return []

    items: list[GithubItem] = []
    for block in raw.split('<article class="Box-row">')[1:]:
        heading = GITHUB_TITLE.search(block)
        repo = GITHUB_REPO.search(heading.group(1)) if heading else None
        if not repo:
            continue
        lang = GITHUB_LANG.search(block)
        desc = GITHUB_DESC.search(block)
        today = GITHUB_TODAY.search(block)
        items.append(
            GithubItem(
                title=repo.group(1),
                url="https://github.com/" + repo.group(1),
                desc=clean(desc.group(1), 100) if desc else "",
                language=lang.group(1).strip() if lang else "其他",
                stars_today=today.group(1) if today else "",
            )
        )
        if len(items) >= n:
            break
    return items

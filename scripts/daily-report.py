#!/usr/bin/env python3
"""
每日简报：国内热点 / 国际热点 / GitHub 热门（按语言分类）

两段式：
  collect  抓取各源，写出待总结的 out/raw-YYYY-MM-DD.json
  （AI 把标题/摘要译成中文，写出 out/digest-YYYY-MM-DD.json）
  render   校验 JSON，渲染 md / svg / png

只用标准库；PNG 由单文件 SVG 经系统自带 sips 栅格化，不需要浏览器。
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
TODAY = datetime.now(CST).strftime("%Y-%m-%d")

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"

# 数据源（2026-12 实测）：AnyFeeder 转的 RSS 当天更新、带摘要；
# 微博/知乎热搜的 RSS 已不可用（503/404），GitHub Trending 无官方 RSS，仍直接解析页面
GITHUB_TRENDING = "https://github.com/trending"


def fetch(url: str, timeout: int = 12) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except OSError:
        return None


def clean(text: str, maxlen: int = 150) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"&?#\d+;", " ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return (text[:maxlen] + "…") if len(text) > maxlen else text


# ─── 数据模型 ──────────────────────────────────────────────────────
@dataclass
class Entry:
    title: str
    summary: str = ""
    url: str = ""
    meta: str = ""
    group: str = ""


@dataclass
class Report:
    date: str
    weekday: str
    updated: str
    entries: list[Entry] = field(default_factory=list)


# ─── 1. 国内热点 / 国际热点（AnyFeeder 转的 RSS）──────────────────
CHINA_HOT_FEED = "https://plink.anyfeeder.com/chouti/hot"
WORLD_HOT_FEED = "https://plink.anyfeeder.com/zaobao/realtime/world"


def parse_rss_items(raw: str, limit: int) -> list[dict]:
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []

    results = []
    for entry in (root.findall(".//item") or root.findall(".//atom:entry", ns))[:limit]:
        title = (entry.findtext("title") or entry.findtext("atom:title", default="", namespaces=ns) or "").strip()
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
            results.append({"title": title, "url": link.strip(), "desc": summary})
    return results


def _rss_top(url: str, n: int) -> list[dict]:
    raw = fetch(url, timeout=12)
    if not raw:
        return []
    return parse_rss_items(raw, n)


def get_china_hot(n: int = 8) -> list[dict]:
    return _rss_top(CHINA_HOT_FEED, n)


def get_world_hot(n: int = 6) -> list[dict]:
    return _rss_top(WORLD_HOT_FEED, n)


# ─── 4. GitHub 热门（按语言分类）──────────────────────────────────
GITHUB_TITLE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.DOTALL)
GITHUB_REPO = re.compile(r'href="/([^"/]+/[^"/]+)"')
GITHUB_LANG = re.compile(r'itemprop="programmingLanguage">([^<]+)<')
GITHUB_DESC = re.compile(r'<p class="col-9 color-fg-muted my-1 pr-4">\s*(.*?)\s*</p>', re.DOTALL)
GITHUB_TODAY = re.compile(r'([\d,]+)\s*stars today')


def get_github_trending(n: int = 10) -> list[dict]:
    raw = fetch(GITHUB_TRENDING, timeout=15)
    if not raw:
        return []

    items = []
    for block in raw.split('<article class="Box-row">')[1:]:
        heading = GITHUB_TITLE.search(block)
        repo = GITHUB_REPO.search(heading.group(1)) if heading else None
        if not repo:
            continue
        lang = GITHUB_LANG.search(block)
        desc = GITHUB_DESC.search(block)
        today = GITHUB_TODAY.search(block)
        items.append({
            "title": repo.group(1),
            "url": "https://github.com/" + repo.group(1),
            "desc": clean(desc.group(1), 100) if desc else "",
            "language": lang.group(1).strip() if lang else "其他",
            "stars_today": today.group(1) if today else "",
        })
        if len(items) >= n:
            break
    return items


# ─── 采集 ─────────────────────────────────────────────────────────
def collect() -> Report:
    print("⏳ 抓取 3 个源...", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=3) as pool:
        china_future = pool.submit(get_china_hot, 8)
        world_future = pool.submit(get_world_hot, 6)
        github_future = pool.submit(get_github_trending, 10)
        china, world, github = (f.result() for f in
                                (china_future, world_future, github_future))

    entries = []
    entries += [Entry(title=it["title"], summary=it["desc"], url=it["url"], group="国内热点")
                for it in china]
    entries += [Entry(title=it["title"], summary=it["desc"], url=it["url"], group="国际热点")
                for it in world]

    # 把 Trending 按语言聚成连续分组，保持各语言首次出现的顺序
    languages, by_language = [], {}
    for it in github:
        if it["language"] not in by_language:
            by_language[it["language"]] = []
            languages.append(it["language"])
        by_language[it["language"]].append(it)
    for language in languages:
        for it in by_language[language]:
            meta = f"今日 +{it['stars_today']} stars" if it["stars_today"] else ""
            entries.append(Entry(title=it["title"], summary=it["desc"], url=it["url"],
                                 meta=meta, group="GitHub · " + language))

    now = datetime.now(CST)
    return Report(date=TODAY, weekday="周" + "一二三四五六日"[now.weekday()],
                  updated=now.strftime("%H:%M"), entries=entries)


# ─── 报告的 JSON 交换（collect 输出 / render 输入）──────────────
def report_to_dict(report: Report) -> dict:
    return {
        "date": report.date,
        "weekday": report.weekday,
        "updated": report.updated,
        "entries": [
            {"title": e.title, "summary": e.summary, "url": e.url, "meta": e.meta, "group": e.group}
            for e in report.entries
        ],
    }


def report_from_dict(data) -> Report:
    """校验 AI 写回的 JSON（外部输入），不合约定的直接报错。"""
    if not isinstance(data, dict):
        raise TypeError("报告 JSON 顶层必须是对象")
    for key in ("date", "weekday", "updated"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"缺少字段 {key}（非空字符串）")

    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise TypeError("entries 必须是非空数组")

    entries = []
    for i, raw in enumerate(raw_entries, 1):
        if not isinstance(raw, dict):
            raise TypeError(f"第 {i} 条不是对象")
        title = _str_field(raw, "title", i)
        if not title:
            raise ValueError(f"第 {i} 条缺少 title")
        entries.append(Entry(title=title, summary=_str_field(raw, "summary", i),
                             url=_str_field(raw, "url", i), meta=_str_field(raw, "meta", i),
                             group=_str_field(raw, "group", i)))

    return Report(date=data["date"].strip(), weekday=data["weekday"].strip(),
                  updated=data["updated"].strip(), entries=entries)


def _str_field(raw: dict, key: str, index: int) -> str:
    value = raw.get(key) or ""
    if not isinstance(value, str):
        raise TypeError(f"第 {index} 条的 {key} 必须是字符串")
    return value.strip()


# ─── 渲染：Markdown ───────────────────────────────────────────────
def render_markdown(report: Report) -> str:
    out = [f"📅 **{report.date} 每日资讯**", ""]
    last_group = None
    for i, entry in enumerate(report.entries, 1):
        if entry.group and entry.group != last_group:
            out += [f"**{entry.group}**", ""]
            last_group = entry.group
        out.append(f"{i}. **{_md_link(entry.title, entry.url)}**")
        body = " · ".join(part for part in (entry.summary, entry.meta) if part)
        if body:
            out.append(f"> {body}")
        out.append("")
    out.append(f"_更新于 {report.updated} CST_")
    return "\n".join(out)


def _md_link(title: str, url: str) -> str:
    return f"[{title}]({url})" if url else title


# ─── 渲染：微信聊天文本（纯文本，直接发群）────────────────────
GROUP_ICONS = {
    "国内热点": "🔥",
    "国际热点": "🌍",
    "GitHub": "💻",
}


def render_chat(report: Report) -> str:
    """微信群聊里 HTML / Markdown 都不渲染，这里只产出纯文本。"""
    dt = datetime.strptime(report.date, "%Y-%m-%d")
    lines = [
        f"📅 {dt.month}月{dt.day}日 {report.weekday} · 每日简报",
        f"共 {len(report.entries)} 条 · {report.updated} 更新",
    ]

    last_group = None
    for i, entry in enumerate(report.entries, 1):
        if entry.group and entry.group != last_group:
            icon = GROUP_ICONS.get(entry.group.split(" · ")[0], "▍")
            if lines and lines[-1] != "":
                lines.append("")
            lines += [f"{icon} {entry.group}", ""]
            last_group = entry.group
        lines.append(f"{i}. {entry.title}")
        if entry.summary:
            lines.append(f"　{entry.summary}")
        if entry.meta:
            lines.append(f"　{entry.meta}")
        lines.append("")

    lines += ["— 完 —"]
    return "\n".join(lines)


# ─── 命令行 ───────────────────────────────────────────────────────
def write_outputs(report: Report, fmt: str, out_dir: str) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, "daily-report-" + report.date)

    if fmt == "md":
        path = base + ".md"
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_markdown(report) + "\n")
    else:
        path = base + ".txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_chat(report) + "\n")

    return [path]


def cmd_collect(out_dir: str) -> None:
    report = collect()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"raw-{report.date}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report_to_dict(report), f, ensure_ascii=False, indent=2)
    print(f"已采集 {len(report.entries)} 条；把标题/摘要总结成中文后运行 render", file=sys.stderr)
    print(os.path.abspath(path))


def cmd_render(json_path: str, fmt: str, out_dir: str) -> None:
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
    report = report_from_dict(data)

    for path in write_outputs(report, fmt, out_dir):
        print(os.path.abspath(path))


def main(argv=None):
    parser = argparse.ArgumentParser(description="每日简报：国内热点 / 国际热点 / GitHub 热门")
    sub = parser.add_subparsers(dest="command")

    p_collect = sub.add_parser("collect", help="抓取各资讯源，输出待总结的 JSON")
    p_collect.add_argument("--out-dir", default="out", help="输出目录（默认 out/）")

    p_render = sub.add_parser("render", help="用总结后的 JSON 渲染报告")
    p_render.add_argument("json", help="总结后的 JSON 路径")
    p_render.add_argument("-f", "--format", choices=("md", "wx"), default="wx",
                          help="md = Markdown 文件，wx = 微信群聊纯文本（默认）")
    p_render.add_argument("--out-dir", default="out", help="输出目录（默认 out/）")

    args = parser.parse_args(argv)
    if args.command == "collect":
        cmd_collect(args.out_dir)
    elif args.command == "render":
        try:
            cmd_render(args.json, args.format, args.out_dir)
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            print("❌ " + str(exc), file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

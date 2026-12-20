"""采集编排：并发抓取三个资讯源并聚合成 Report。"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from .models import Entry, GithubItem, Report
from .sources import get_china_hot, get_github_trending, get_world_hot

CST = timezone(timedelta(hours=8))


def collect() -> Report:
    print("⏳ 抓取 3 个源...", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=3) as pool:
        china_future = pool.submit(get_china_hot, 8)
        world_future = pool.submit(get_world_hot, 6)
        github_future = pool.submit(get_github_trending, 10)
        china = china_future.result()
        world = world_future.result()
        github = github_future.result()

    entries: list[Entry] = []
    entries += [Entry(title=it.title, summary=it.desc, url=it.url, group="国内热点") for it in china]
    entries += [Entry(title=it.title, summary=it.desc, url=it.url, group="国际热点") for it in world]

    # 把 Trending 按语言聚成连续分组，保持各语言首次出现的顺序
    languages: list[str] = []
    by_language: dict[str, list[GithubItem]] = {}
    for it in github:
        if it.language not in by_language:
            by_language[it.language] = []
            languages.append(it.language)
        by_language[it.language].append(it)
    for language in languages:
        for it in by_language[language]:
            meta = f"今日 +{it.stars_today} stars" if it.stars_today else ""
            entries.append(
                Entry(
                    title=it.title,
                    summary=it.desc,
                    url=it.url,
                    meta=meta,
                    group="GitHub · " + language,
                )
            )

    now = datetime.now(CST)
    return Report(
        date=now.strftime("%Y-%m-%d"),
        weekday="周" + "一二三四五六日"[now.weekday()],
        updated=now.strftime("%H:%M"),
        entries=entries,
    )

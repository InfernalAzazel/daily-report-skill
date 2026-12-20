"""公共数据模型与报告 JSON 契约（collect 输出 / render 输入）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast


@dataclass
class RssItem:
    title: str
    url: str
    desc: str = ""


@dataclass
class GithubItem:
    title: str
    url: str
    desc: str = ""
    language: str = "其他"
    stars_today: str = ""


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


def report_to_dict(report: Report) -> dict[str, object]:
    return {
        "date": report.date,
        "weekday": report.weekday,
        "updated": report.updated,
        "entries": [
            {
                "title": e.title,
                "summary": e.summary,
                "url": e.url,
                "meta": e.meta,
                "group": e.group,
            }
            for e in report.entries
        ],
    }


def report_from_dict(data: object) -> Report:
    """校验 AI 写回的 JSON（外部输入），不合约定的直接报错。"""
    if not isinstance(data, dict):
        raise TypeError("报告 JSON 顶层必须是对象")
    payload = cast(dict[str, object], data)

    date = _required_text(payload, "date")
    weekday = _required_text(payload, "weekday")
    updated = _required_text(payload, "updated")

    raw_entries = payload.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise TypeError("entries 必须是非空数组")

    entries: list[Entry] = []
    for i, raw in enumerate(raw_entries, 1):
        if not isinstance(raw, dict):
            raise TypeError(f"第 {i} 条不是对象")
        fields = cast(dict[str, object], raw)
        title = _str_field(fields, "title", i)
        if not title:
            raise ValueError(f"第 {i} 条缺少 title")
        entries.append(
            Entry(
                title=title,
                summary=_str_field(fields, "summary", i),
                url=_str_field(fields, "url", i),
                meta=_str_field(fields, "meta", i),
                group=_str_field(fields, "group", i),
            )
        )

    return Report(date=date, weekday=weekday, updated=updated, entries=entries)


def _required_text(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少字段 {key}（非空字符串）")
    return value.strip()


def _str_field(raw: dict[str, object], key: str, index: int) -> str:
    value = raw.get(key) or ""
    if not isinstance(value, str):
        raise TypeError(f"第 {index} 条的 {key} 必须是字符串")
    return value.strip()

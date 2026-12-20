"""渲染：Markdown 版日报。"""

from __future__ import annotations

from .models import Report


def render_markdown(report: Report) -> str:
    out = [f"📅 **{report.date} 每日资讯**", ""]
    last_group: str | None = None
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

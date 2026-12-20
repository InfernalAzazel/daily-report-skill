"""渲染：1080px 科技感 SVG 海报；PNG 由 Chromium 无头截图栅格化。"""

from __future__ import annotations

import hashlib
import html
import math
import re
from datetime import datetime
from urllib.parse import urlparse

from .models import Entry, Report
from .text_layout import (
    FONT_DISPLAY,
    FONT_MONO,
    FONT_SANS,
    baseline_offset,
    display_text,
    text_width,
    wrap,
)

SECTION_STYLES = {
    "国内热点": ("国内热点", "DOMESTIC FEED", "hot", "flame"),
    "国际热点": ("国际热点", "GLOBAL WIRE", "world", "globe"),
    "GitHub": ("GitHub Trending", "OPEN SOURCE PULSE", "code", "code"),
}
SECTION_ACCENTS = {
    "hot": "#e11d48",
    "world": "#0ea5e9",
    "code": "#7c3aed",
    "other": "#64748b",
}
SOURCE_LABELS = (
    ("weibo.", "WEIBO"),
    ("zhihu.", "ZHIHU"),
    ("163.com", "NETEASE"),
    ("cctv.", "CCTV"),
    ("gamersky.", "GAMERSKY"),
    ("theblockbeats.", "BLOCKBEATS"),
    ("zaobao.", "ZAOBAO"),
    ("github.", "GITHUB"),
)

PAGE_W = 1080
MARGIN = 68
CONTENT_W = PAGE_W - MARGIN * 2
BG = "#f2f6fb"
INK = "#0f172a"
MUTED = "#475569"
DIM = "#94a3b8"
LINE = "#64748b"
CYAN = "#0891b2"
VIOLET = "#7c3aed"
ROW_LEFT = 28
ROW_RIGHT = 34
ROW_TOP = 30
ROW_BOTTOM = 30
CONTENT_X_OFFSET = ROW_LEFT + 52 + 22
CONTENT_INSET_W = CONTENT_W - CONTENT_X_OFFSET - ROW_RIGHT


def _svg_text(
    x: float,
    y: float,
    text: str,
    *,
    size: float,
    fill: str,
    family: str = FONT_SANS,
    weight: str = "normal",
    anchor: str = "start",
    spacing: float | None = None,
    opacity: float | None = None,
    stroke: str | None = None,
    stroke_width: float | None = None,
    stroke_opacity: float | None = None,
) -> str:
    attrs = [
        f'x="{x:.1f}"',
        f'y="{y:.1f}"',
        f'font-family="{family}"',
        f'font-size="{size:g}"',
        f'fill="{fill}"',
    ]
    if weight == "bold":
        attrs.append('font-weight="bold"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if spacing is not None:
        attrs.append(f'letter-spacing="{spacing:g}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity:g}"')
    if stroke is not None:
        attrs.append(f'stroke="{stroke}"')
    if stroke_width is not None:
        attrs.append(f'stroke-width="{stroke_width:g}"')
    if stroke_opacity is not None:
        attrs.append(f'stroke-opacity="{stroke_opacity:g}"')
    return f'<text {" ".join(attrs)}>{html.escape(display_text(text))}</text>'


def _rect(
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str,
    rx: float = 0,
    stroke: str | None = None,
    stroke_width: float = 1,
    fill_opacity: float | None = None,
    stroke_opacity: float | None = None,
    opacity: float | None = None,
) -> str:
    attrs = [
        f'x="{x:.1f}"',
        f'y="{y:.1f}"',
        f'width="{w:.1f}"',
        f'height="{h:.1f}"',
        f'fill="{fill}"',
    ]
    if rx:
        attrs.append(f'rx="{rx:g}"')
    if stroke is not None:
        attrs.append(f'stroke="{stroke}"')
        attrs.append(f'stroke-width="{stroke_width:g}"')
    if fill_opacity is not None:
        attrs.append(f'fill-opacity="{fill_opacity:g}"')
    if stroke_opacity is not None:
        attrs.append(f'stroke-opacity="{stroke_opacity:g}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity:g}"')
    return f'<rect {" ".join(attrs)}/>'


def _line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    stroke: str = LINE,
    width: float = 1,
    opacity: float = 1.0,
    dash: str | None = None,
) -> str:
    attrs = [
        f'x1="{x1:.1f}"',
        f'y1="{y1:.1f}"',
        f'x2="{x2:.1f}"',
        f'y2="{y2:.1f}"',
        f'stroke="{stroke}"',
        f'stroke-width="{width:g}"',
        f'opacity="{opacity:g}"',
    ]
    if dash:
        attrs.append(f'stroke-dasharray="{dash}"')
    return f'<line {" ".join(attrs)}/>'


def _sparkle(cx: float, cy: float, r: float, fill: str, opacity: float = 1.0) -> str:
    inner = r * 0.34
    return (
        f'<path d="M{cx:.1f} {cy - r:.1f} L{cx + inner:.1f} {cy - inner:.1f} '
        f'L{cx + r:.1f} {cy:.1f} L{cx + inner:.1f} {cy + inner:.1f} '
        f'L{cx:.1f} {cy + r:.1f} L{cx - inner:.1f} {cy + inner:.1f} '
        f'L{cx - r:.1f} {cy:.1f} L{cx - inner:.1f} {cy - inner:.1f} Z" '
        f'fill="{fill}" opacity="{opacity:g}"/>'
    )


_ICON_PATHS = {
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5Z"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10Z"/>',
    "code": '<path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/>',
}


def _icon_svg(kind: str, x: float, y: float, accent: str) -> str:
    paths = _ICON_PATHS.get(kind, _ICON_PATHS["globe"])
    return (
        _rect(x, y, 46, 46, fill=accent, fill_opacity=.08, rx=13, stroke=accent, stroke_opacity=.30)
        + f'<g transform="translate({x + 12:.1f} {y + 12:.1f}) scale(.9167)" fill="none" '
        f'stroke="{accent}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round">{paths}</g>'
    )


def _source_label(url: str) -> str:
    host = urlparse(url).netloc.lower()
    for needle, label in SOURCE_LABELS:
        if needle in host:
            return label
    host = host.removeprefix("www.")
    return (host.split(".")[0] or "SOURCE").upper()


def _total_stars(entries: list[Entry]) -> int:
    total = 0
    for entry in entries:
        match = re.search(r"\+([\d,]+)", entry.meta)
        if match and "stars" in entry.meta.lower():
            total += int(match.group(1).replace(",", ""))
    return total


def _poster_sections(report: Report) -> list[tuple[str, list[tuple[int, Entry]]]]:
    """按栏目首段聚合，保持出现顺序；编号跨栏目连续。"""
    groups: list[tuple[str, list[tuple[int, Entry]]]] = []
    for index, entry in enumerate(report.entries, 1):
        base = entry.group.split(" · ")[0] if entry.group else "其他"
        if not groups or groups[-1][0] != base:
            groups.append((base, []))
        groups[-1][1].append((index, entry))
    return groups


def _row_svg(
    index: int, entry: Entry, base: str, accent: str, y: float, first: bool
) -> tuple[str, float]:
    is_repo = base == "GitHub"
    if is_repo:
        parts = entry.group.split(" · ", 1)
        chip_text = (parts[1] if len(parts) > 1 else "CODE").upper()
        chip_fill, chip_text_color = accent, accent
        chip_fill_opacity, chip_stroke_opacity = .08, .32
    else:
        chip_text = _source_label(entry.url)
        chip_fill, chip_text_color = LINE, "#64748b"
        chip_fill_opacity, chip_stroke_opacity = .05, .18

    title_family = FONT_MONO if is_repo else FONT_SANS
    title_size = 27 if is_repo else 31
    title_lh = title_size * 1.38
    chip_w = text_width(chip_text, FONT_MONO, 13, "bold", 1.2) + 18
    title_max = max(240.0, CONTENT_INSET_W - chip_w - 18)
    title_lines = wrap(entry.title, title_family, title_size, "bold", title_max)
    title_h = len(title_lines) * title_lh

    summary_lh = 24 * 1.62
    summary_lines = (
        wrap(entry.summary, FONT_SANS, 24, "normal", CONTENT_INSET_W) if entry.summary else []
    )
    summary_h = len(summary_lines) * summary_lh
    meta_h = 32 if entry.meta else 0
    content_h = title_h
    if summary_lines:
        content_h += 10 + summary_h
    if entry.meta:
        content_h += 14 + meta_h
    row_h = ROW_TOP + content_h + ROW_BOTTOM

    content_x = MARGIN + CONTENT_X_OFFSET
    content_right = MARGIN + CONTENT_W - ROW_RIGHT
    content_top = y + ROW_TOP
    parts_svg: list[str] = []
    if not first:
        parts_svg.append(_line(MARGIN, y, MARGIN + CONTENT_W, y, opacity=.10))

    badge_x = MARGIN + ROW_LEFT
    badge_y = content_top + 3
    parts_svg.append(
        _rect(
            badge_x,
            badge_y,
            48,
            48,
            fill=accent,
            fill_opacity=.08,
            rx=12,
            stroke=accent,
            stroke_opacity=.30,
        )
    )
    parts_svg.append(
        _svg_text(
            badge_x + 24,
            badge_y + 29,
            f"{index:02d}",
            size=16,
            fill=accent,
            family=FONT_MONO,
            weight="bold",
            anchor="middle",
        )
    )

    title_y = content_top + baseline_offset(title_family, title_size, "bold", title_lh)
    for line_index, line in enumerate(title_lines):
        parts_svg.append(
            _svg_text(
                content_x,
                title_y + line_index * title_lh,
                line,
                size=title_size,
                fill=INK,
                family=title_family,
                weight="bold",
            )
        )

    chip_x = content_right - chip_w
    chip_y = content_top + 7
    parts_svg.append(
        _rect(
            chip_x,
            chip_y,
            chip_w,
            26,
            fill=chip_fill,
            fill_opacity=chip_fill_opacity,
            rx=6,
            stroke=chip_fill,
            stroke_opacity=chip_stroke_opacity,
        )
    )
    parts_svg.append(
        _svg_text(
            chip_x + 9,
            chip_y + 18.5,
            chip_text,
            size=13,
            fill=chip_text_color,
            family=FONT_MONO,
            weight="bold",
            spacing=1.2,
        )
    )

    if summary_lines:
        summary_y = (
            content_top
            + title_h
            + 10
            + baseline_offset(FONT_SANS, 24, "normal", summary_lh)
        )
        for line_index, line in enumerate(summary_lines):
            parts_svg.append(
                _svg_text(
                    content_x,
                    summary_y + line_index * summary_lh,
                    line,
                    size=24,
                    fill=MUTED,
                )
            )

    if entry.meta:
        meta_y = content_top + title_h + (10 + summary_h if summary_lines else 0) + 14
        meta_w = text_width(entry.meta, FONT_SANS, 17, "bold") + 45
        parts_svg.append(
            _rect(
                content_x,
                meta_y,
                meta_w,
                32,
                fill=accent,
                fill_opacity=.08,
                rx=16,
                stroke=accent,
                stroke_opacity=.28,
            )
        )
        parts_svg.append(_sparkle(content_x + 18, meta_y + 16, 6, accent, .95))
        parts_svg.append(
            _svg_text(content_x + 32, meta_y + 22, entry.meta, size=17, fill=accent, weight="bold")
        )

    return "".join(parts_svg), row_h


def _panel_svg(y: float, height: float, accent: str) -> str:
    x = MARGIN
    return (
        _rect(x, y + 8, CONTENT_W, height, fill="#0f172a", fill_opacity=.035, rx=24)
        + _rect(x, y, CONTENT_W, height, fill="url(#panelSheen)", rx=24)
        + _rect(x, y, CONTENT_W, height, fill="none", rx=24, stroke=LINE, stroke_opacity=.16)
        + _rect(x + 1, y + 24, 2, height - 48, fill=accent, rx=1, opacity=.7)
    )


def _section_svg(
    number: int, base: str, items: list[tuple[int, Entry]], y: float
) -> tuple[str, float]:
    title, subtitle, key, icon = SECTION_STYLES.get(
        base, (base or "其他", "MORE SIGNALS", "other", "globe")
    )
    accent = SECTION_ACCENTS[key]
    parts = [
        _svg_text(
            MARGIN,
            y + 29,
            f"{number:02d}",
            size=13,
            fill=accent,
            family=FONT_MONO,
            weight="bold",
            spacing=2,
            opacity=.8,
        ),
        _icon_svg(icon, MARGIN + 34, y, accent),
    ]
    title_x = MARGIN + 34 + 46 + 16
    parts.append(_svg_text(title_x, y + 33, title, size=34, fill=INK, weight="bold"))
    sub_x = title_x + text_width(title, FONT_SANS, 34, "bold") + 14
    parts.append(
        _svg_text(sub_x, y + 33, subtitle, size=12, fill=DIM, family=FONT_MONO, spacing=2.4)
    )

    count_text = f"{len(items):02d} / ITEMS"
    count_w = text_width(count_text, FONT_MONO, 14, "bold", 1.8)
    count_x = MARGIN + CONTENT_W - count_w
    parts.append(
        _svg_text(
            count_x,
            y + 33,
            count_text,
            size=14,
            fill="#475569",
            family=FONT_MONO,
            weight="bold",
            spacing=1.8,
        )
    )

    rule_start = sub_x + text_width(subtitle, FONT_MONO, 12, "normal", 2.4) + 18
    rule_end = count_x - 18
    if rule_end > rule_start:
        parts.append(_line(rule_start, y + 22, rule_end, y + 22, stroke=accent, opacity=.22))

    panel_y = y + 62
    rows: list[str] = []
    row_y = panel_y
    for row_index, (index, entry) in enumerate(items):
        row_svg, row_h = _row_svg(index, entry, base, accent, row_y, first=(row_index == 0))
        rows.append(row_svg)
        row_y += row_h

    panel_h = row_y - panel_y
    return "".join(parts) + _panel_svg(panel_y, panel_h, accent) + "".join(rows), row_y


def _radar_svg(cx: float, cy: float, radius: float) -> str:
    parts = [f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{CYAN}" opacity=".04"/>']
    for frac, opacity, dash in (
        (1.0, .26, None),
        (.72, .18, None),
        (.36, .18, None),
        (.52, .26, "3 7"),
    ):
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius * frac:.1f}" fill="none" '
            f'stroke="{CYAN}" stroke-opacity="{opacity}" stroke-width="1"{dash_attr}/>'
        )
    parts.append(_line(cx - radius, cy, cx + radius, cy, stroke=CYAN, opacity=.16))
    parts.append(_line(cx, cy - radius, cx, cy + radius, stroke=CYAN, opacity=.16))

    def polar(degrees: float) -> tuple[float, float]:
        radians = math.radians(degrees)
        return cx + radius * math.cos(radians), cy + radius * math.sin(radians)

    def sector(start: float, end: float, opacity: float) -> str:
        x1, y1 = polar(start)
        x2, y2 = polar(end)
        return (
            f'<path d="M{cx:.1f} {cy:.1f} L{x1:.1f} {y1:.1f} A{radius} {radius} '
            f'0 0 1 {x2:.1f} {y2:.1f} Z" fill="{CYAN}" fill-opacity="{opacity}"/>'
        )

    parts.append(sector(200, 335, .05))
    parts.append(sector(275, 335, .07))
    parts.append(sector(318, 335, .14))
    x2, y2 = polar(335)
    parts.append(_line(cx, cy, x2, y2, stroke=CYAN, opacity=.35))

    for dx, dy, opacity in (
        (.38 * radius, -.34 * radius, 1),
        (-.42 * radius, .22 * radius, .75),
        (.46 * radius, .42 * radius, .55),
    ):
        parts.append(
            f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="3" '
            f'fill="{CYAN}" opacity="{opacity}"/>'
        )
        parts.append(
            f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="7" '
            f'fill="{CYAN}" opacity=".12"/>'
        )

    parts.append(f'<circle cx="{cx}" cy="{cy}" r="42" fill="{CYAN}" opacity=".06"/>')
    parts.append(
        _svg_text(
            cx,
            cy + 7,
            "LIVE",
            size=20,
            fill=INK,
            family=FONT_MONO,
            weight="bold",
            anchor="middle",
            spacing=5,
        )
    )
    parts.append(
        _svg_text(
            cx,
            cy + 28,
            "3 SOURCES",
            size=10,
            fill=DIM,
            family=FONT_MONO,
            anchor="middle",
            spacing=2.6,
        )
    )
    return "".join(parts)


def _header_svg(
    report: Report, sections: list[tuple[str, list[tuple[int, Entry]]]], total_stars: int
) -> str:
    dt = datetime.strptime(report.date, "%Y-%m-%d")
    parts: list[str] = ['<rect x="40" y="90" width="660" height="360" fill="url(#dateHalo)"/>']

    parts.append(f'<circle cx="72.5" cy="86" r="8" fill="{CYAN}" opacity=".10"/>')
    parts.append(f'<circle cx="72.5" cy="86" r="4.5" fill="{CYAN}"/>')
    brand_en = "DAILY INTEL //"
    parts.append(_svg_text(89, 91, brand_en, size=14, fill="#64748b", family=FONT_MONO, spacing=2.2))
    brand_cn_x = 89 + text_width(brand_en, FONT_MONO, 14, "normal", 2.2) + 10
    parts.append(_svg_text(brand_cn_x, 91, "每日简报", size=14, fill="#94a3b8", spacing=1.1))
    parts.append(
        _svg_text(
            MARGIN + CONTENT_W,
            91,
            f"CST {report.updated} / {report.weekday}",
            size=14,
            fill="#94a3b8",
            anchor="end",
            spacing=1.8,
        )
    )

    parts.append(_line(68, 145, 94, 145, stroke=CYAN, opacity=.45))
    parts.append(
        _svg_text(
            106, 149, "INTELLIGENCE BRIEFING", size=12, fill="#94a3b8", family=FONT_MONO, spacing=3.2
        )
    )

    date_text = dt.strftime("%m.%d")
    parts.append(
        _svg_text(
            68,
            345,
            date_text,
            size=206,
            fill="url(#dateGrad)",
            family=FONT_DISPLAY,
            weight="bold",
            spacing=-12,
            stroke=CYAN,
            stroke_width=1.2,
            stroke_opacity=.20,
        )
    )

    pill_y, pill_h = 365, 34
    x = MARGIN
    year_text = str(dt.year)
    w = text_width(year_text, FONT_MONO, 15, "normal", 1.4) + 24
    parts.append(
        _rect(
            x,
            pill_y,
            w,
            pill_h,
            fill=LINE,
            fill_opacity=.05,
            rx=8,
            stroke=LINE,
            stroke_opacity=.20,
        )
    )
    parts.append(
        _svg_text(
            x + 12, pill_y + 22, year_text, size=15, fill="#475569", family=FONT_MONO, spacing=1.4
        )
    )
    x += w + 12

    w = text_width(report.weekday, FONT_SANS, 15, "bold", 1.2) + 24
    parts.append(
        _rect(
            x,
            pill_y,
            w,
            pill_h,
            fill=CYAN,
            fill_opacity=.08,
            rx=8,
            stroke=CYAN,
            stroke_opacity=.28,
        )
    )
    parts.append(
        _svg_text(x + 12, pill_y + 22, report.weekday, size=15, fill=CYAN, weight="bold", spacing=1.2)
    )
    x += w + 14

    day_of_year = dt.timetuple().tm_yday
    days_in_year = dt.replace(month=12, day=31).timetuple().tm_yday
    day_text = f"DAY {day_of_year} / {days_in_year}"
    parts.append(
        _svg_text(
            x, pill_y + 22, day_text, size=15, fill="#94a3b8", family=FONT_MONO, spacing=1.4
        )
    )
    x += text_width(day_text, FONT_MONO, 15, "normal", 1.4) + 14
    parts.append(
        _svg_text(
            x,
            pill_y + 22,
            f"UPDATED {report.updated} CST",
            size=15,
            fill="#94a3b8",
            family=FONT_MONO,
            spacing=1.4,
        )
    )

    slash = "//"
    parts.append(_svg_text(68, 450, slash, size=21, fill="#cbd5e1", family=FONT_MONO, spacing=1.2))
    tag_x = 68 + text_width(slash, FONT_MONO, 21, "normal", 1.2) + 8
    tagline = f"{len(sections)} 大板块 · {len(report.entries)} 条要点 · 1 分钟扫完"
    parts.append(_svg_text(tag_x, 450, tagline, size=21, fill="#475569"))

    parts.append(_radar_svg(866, 268, 146))

    stats_y, stats_h = 484, 100
    parts.append(_rect(68, stats_y + 6, CONTENT_W, stats_h, fill="#0f172a", fill_opacity=.03, rx=20))
    parts.append(
        _rect(
            68,
            stats_y,
            CONTENT_W,
            stats_h,
            fill="url(#statsSheen)",
            rx=20,
            stroke=LINE,
            stroke_opacity=.16,
        )
    )
    parts.append(_line(92, stats_y, 212, stats_y, stroke=CYAN, opacity=.6))
    labels = ("ITEMS", "SECTIONS", "STARS / TODAY")
    values = (
        f"{len(report.entries):02d}",
        f"{len(sections):02d}",
        f"+{total_stars:,}" if total_stars else "—",
    )
    x = MARGIN
    for index, width in enumerate((160, 160, 200)):
        parts.append(
            _svg_text(
                x + 26,
                stats_y + 34,
                labels[index],
                size=12,
                fill="#64748b",
                family=FONT_MONO,
                spacing=2.2,
            )
        )
        parts.append(
            _svg_text(
                x + 26,
                stats_y + 78,
                values[index],
                size=34,
                fill=CYAN if index == 2 else INK,
                family=FONT_DISPLAY,
                weight="bold",
            )
        )
        x += width
        parts.append(
            _line(x, stats_y + 18, x, stats_y + stats_h - 18, stroke=LINE, opacity=.10)
        )

    parts.append(
        _svg_text(
            x + 26, stats_y + 34, "SIGNAL SOURCES", size=12, fill="#64748b", family=FONT_MONO, spacing=2.2
        )
    )
    parts.append(
        _svg_text(
            x + 26, stats_y + 66, "抽屉新热榜 · 联合早报 · GitHub Trending", size=15, fill="#475569"
        )
    )
    return "".join(parts)


def _footer_svg(report: Report, y: float) -> tuple[str, float]:
    parts = [
        _line(68, y, 1012, y, opacity=.14),
        _svg_text(
            68, y + 24, "END OF TRANSMISSION", size=14, fill="#94a3b8", family=FONT_MONO, spacing=2.2
        ),
        _svg_text(
            1012,
            y + 24,
            f"{report.date} / {report.updated} CST",
            size=14,
            fill="#94a3b8",
            family=FONT_MONO,
            spacing=1.6,
            anchor="end",
        ),
    ]

    seed = hashlib.sha256((report.date + report.updated).encode("utf-8")).digest()
    bars: list[str] = []
    x = 68
    index = 0
    while x < 1012:
        byte = seed[index % len(seed)]
        width = 1 + (byte % 3)
        gap = 1 + ((byte >> 2) % 4)
        opacity = .22 + ((byte >> 4) % 6) * .07
        if x + width > 1012:
            break
        bars.append(
            f'<rect x="{x:.1f}" y="{y + 44:.1f}" width="{width}" height="36" '
            f'fill="#334155" opacity="{opacity:.2f}"/>'
        )
        x += width + gap
        index += 1
    parts.append("".join(bars))

    parts.append(
        _svg_text(
            68,
            y + 112,
            "DAILY INTEL FEED · 国内热点 / 国际热点 / GITHUB TRENDING · GENERATED BY DAILY-REPORT-SKILL",
            size=12,
            fill="#94a3b8",
            spacing=1.4,
        )
    )
    return "".join(parts), y + 140


def _defs(page_h: int) -> str:
    return (
        "<defs>"
        '<linearGradient id="dateGrad" gradientUnits="userSpaceOnUse" x1="0" y1="180" x2="0" y2="345">'
        '<stop offset="0" stop-color="#0f172a"/><stop offset=".34" stop-color="#1e293b"/>'
        '<stop offset=".68" stop-color="#0e7490"/><stop offset="1" stop-color="#0891b2"/>'
        "</linearGradient>"
        '<linearGradient id="panelSheen" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#ffffff"/>'
        '<stop offset=".55" stop-color="#fbfdff"/>'
        '<stop offset="1" stop-color="#f3f7fc"/>'
        "</linearGradient>"
        '<linearGradient id="statsSheen" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#ffffff"/>'
        '<stop offset=".55" stop-color="#f8fbfe"/>'
        '<stop offset="1" stop-color="#eef7fb"/>'
        "</linearGradient>"
        '<radialGradient id="auroraViolet" gradientUnits="userSpaceOnUse" cx="1080" cy="-180" r="820">'
        '<stop offset="0" stop-color="#7c3aed" stop-opacity=".10"/>'
        '<stop offset="1" stop-color="#7c3aed" stop-opacity="0"/>'
        "</radialGradient>"
        '<radialGradient id="auroraCyan" gradientUnits="userSpaceOnUse" cx="-260" cy="520" r="760">'
        '<stop offset="0" stop-color="#06b6d4" stop-opacity=".12"/>'
        '<stop offset="1" stop-color="#06b6d4" stop-opacity="0"/>'
        "</radialGradient>"
        f'<radialGradient id="auroraBlue" gradientUnits="userSpaceOnUse" cx="540" cy="{page_h + 160}" r="900">'
        '<stop offset="0" stop-color="#3b82f6" stop-opacity=".07"/>'
        '<stop offset="1" stop-color="#3b82f6" stop-opacity="0"/>'
        "</radialGradient>"
        '<radialGradient id="dateHalo" gradientUnits="userSpaceOnUse" cx="320" cy="270" r="360">'
        '<stop offset="0" stop-color="#22d3ee" stop-opacity=".14"/>'
        '<stop offset="1" stop-color="#22d3ee" stop-opacity="0"/>'
        "</radialGradient>"
        '<pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">'
        '<path d="M48 0H0V48" fill="none" stroke="#64748b" stroke-opacity=".055" stroke-width="1"/>'
        "</pattern>"
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#334155" fill-opacity=".03"/>'
        "</pattern>"
        '<linearGradient id="topFade" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
        "</linearGradient>"
        '<mask id="topFadeMask"><rect width="1080" height="620" fill="url(#topFade)"/></mask>'
        "</defs>"
    )


def _frame_svg(page_h: int) -> str:
    return (
        _rect(22, 22, PAGE_W - 44, page_h - 44, fill="none", stroke=LINE, stroke_opacity=.10)
        + f'<path d="M22 46V22h24" fill="none" stroke="{CYAN}" stroke-opacity=".55" stroke-width="2"/>'
        + f'<path d="M1058 {page_h - 46}v24h-24" fill="none" stroke="{VIOLET}" '
        f'stroke-opacity=".55" stroke-width="2"/>'
    )


def render_poster_svg(report: Report) -> str:
    sections = _poster_sections(report)
    total_stars = _total_stars(report.entries)
    header = _header_svg(report, sections, total_stars)

    body: list[str] = []
    y = 646.0
    for index, (base, items) in enumerate(sections):
        if index:
            y += 62
        section_svg, y = _section_svg(index + 1, base, items, y)
        body.append(section_svg)

    footer, page_h = _footer_svg(report, y + 54)
    page_h_int = round(page_h)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}" height="{page_h_int}" '
        f'viewBox="0 0 {PAGE_W} {page_h_int}">'
        + _defs(page_h_int)
        + f'<rect width="{PAGE_W}" height="{page_h_int}" fill="{BG}"/>'
        + f'<rect width="{PAGE_W}" height="{page_h_int}" fill="url(#auroraViolet)"/>'
        + f'<rect width="{PAGE_W}" height="{page_h_int}" fill="url(#auroraCyan)"/>'
        + f'<rect width="{PAGE_W}" height="{page_h_int}" fill="url(#auroraBlue)"/>'
        + f'<rect width="{PAGE_W}" height="{page_h_int}" fill="url(#grid)"/>'
        + f'<rect width="{PAGE_W}" height="620" fill="url(#scan)" mask="url(#topFadeMask)"/>'
        + _frame_svg(page_h_int)
        + header
        + "".join(body)
        + footer
        + "</svg>"
    )

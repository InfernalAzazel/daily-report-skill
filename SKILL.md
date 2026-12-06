---
name: daily-report
description: Daily briefing for Chinese readers. Pulls domestic hot topics (抽屉新热榜), international hot news (联合早报·国际) and GitHub Trending grouped by language over RSS, has the AI summarize every item in Chinese, then outputs a light tech-style 1080px PNG poster generated as SVG and rasterized with CairoSVG (the default, ready to post in a WeChat group) or Markdown. Use when the user asks for a 每日简报/每日资讯/早报, 国内热点, 国际热点, a GitHub trending digest, an image to post in a WeChat group, or a 日报海报/PNG 长图. Triggers on "每日资讯", "每日简报", "早报", "国内热点", "国际热点", "GitHub 热门", "发群里", "日报海报", "生成 PNG".
---

# Daily Report Skill

Three steps: **collect → AI summarizes into Chinese → output**. The default output is a light tech-style PNG poster generated as SVG and rasterized with CairoSVG; collect and Markdown use only the Python standard library.

## Quick Start

```bash
# 1. Collect 3 sources into raw JSON
python3 scripts/daily-report.py collect
# -> out/raw-YYYY-MM-DD.json

# 2. AI step: read the raw JSON, write out/digest-YYYY-MM-DD.json (schema below)

# 3. Output
python3 scripts/daily-report.py render out/digest-YYYY-MM-DD.json        # 1080px tech poster (default)
python3 scripts/daily-report.py render out/digest-YYYY-MM-DD.json -f png # same
python3 scripts/daily-report.py render out/digest-YYYY-MM-DD.json -f md  # Markdown
```

Install the PNG dependency once: `python3 -m pip install -r requirements.txt` (cairosvg), plus `brew install cairo` on macOS. The command writes `out/daily-report-YYYY-MM-DD.png` and keeps the intermediate `out/daily-report-YYYY-MM-DD.svg`.

## The summarize step (agent contract)

Read `out/raw-YYYY-MM-DD.json`, keep `date` / `weekday` / `updated`, and rewrite each entry's `title` and `summary` in Chinese. Write the result to `out/digest-YYYY-MM-DD.json`:

```json
{
  "date": "2026-12-06",
  "weekday": "周日",
  "updated": "11:59",
  "entries": [
    {
      "title": "中文标题",
      "summary": "一句话中文摘要",
      "url": "https://…",
      "meta": "今日 +499 stars",
      "group": "国内热点"
    }
  ]
}
```

Rules:

- **Translate and condense, don't invent.** If the raw item has no summary, leave `summary` empty rather than guessing.
- **Keep identifiers literal.** GitHub `owner/repo` titles stay unchanged.
- **Never rewrite `url` / `meta` / `group`, never reorder or drop entries.** `group` drives the section headings, so copy it verbatim.
- Keep summaries to roughly 30–60 Chinese characters.
- The renderer validates the JSON and fails loudly on a missing `title`, a non-string field, or an empty `entries` array.

## Sources

| Section | Source | Method |
|---|---|---|
| 国内热点 | `plink.anyfeeder.com/chouti/hot` | 抽屉新热榜 RSS, ~25 items/day, title carries the content |
| 国际热点 | `plink.anyfeeder.com/zaobao/realtime/world` | 联合早报·国际 RSS, same-day, items carry summaries |
| GitHub · <语言> | `github.com/trending` | parse repo / description / language / stars-today, grouped by language |

> 微博热搜 / 知乎热榜的 RSS 实测不可用（503 / 404）；人民网、中新网直连 RSS 停在 2025-06。GitHub Trending 无官方 RSS，直接解析页面（语言取自 `programmingLanguage` 标记，无 API 限流）。

## Output

- **`png`** — `out/daily-report-YYYY-MM-DD.png` (default), a 1080px-wide light tech poster ready to post in a WeChat group: dark gradient date on a soft light background, radar, grid background, white glass cards, per-section accent colors (国内 rose / 国际 sky / GitHub violet), numbered rows, source or language chips, total stars, and a barcode footer. The intermediate SVG at the same path is kept for style inspection. CairoSVG rasterizes the SVG to PNG; no browser is involved.
- **`md`** — `out/daily-report-YYYY-MM-DD.md`, flat numbered list with section headings, titles linked to the original articles.

## Script Details

**File:** `scripts/daily-report.py`

- Standard library only for collect + Markdown — no pip install, no venv
- Default PNG path: `render_poster_svg()` builds the SVG (text measured with cairo for exact wrapping), then CairoSVG rasterizes it; fails loudly if cairosvg or libcairo is missing
- `collect()` builds a typed `Report`; `report_to_dict()` / `report_from_dict()` handle the JSON boundary and validate agent-written input
- 3 sources fetched concurrently, ~1–3 s; SVG generation is string concatenation; CairoSVG rasterizes in about a second

## Customization

```python
china  = get_china_hot(8)             # 抽屉新热榜
world  = get_world_hot(6)             # 联合早报·国际
github = get_github_trending(10)
```

- `CHINA_HOT_FEED` / `WORLD_HOT_FEED` — any RSS URL on AnyFeeder; swap them to change sources
- Markdown shape lives in `render_markdown()`
- Poster layout lives in `render_poster_svg()` and its `_header_svg` / `_row_svg` / `_panel_svg` helpers; accent colors in `SECTION_ACCENTS`, icons in `_ICON_PATHS`

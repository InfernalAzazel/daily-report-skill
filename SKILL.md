---
name: daily-report
description: Daily briefing for Chinese readers. Pulls domestic hot topics (抽屉新热榜), international hot news (联合早报·国际) and GitHub Trending grouped by language over RSS, has the AI summarize every item in Chinese, then outputs a light tech-style 1080px PNG poster generated as SVG and rasterized by the host callback — the default, ready to post in a WeChat group — or Markdown. Use when the user asks for a 每日简报/每日资讯/早报, 国内热点, 国际热点, a GitHub trending digest, an image to post in a WeChat group, or a 日报海报/PNG 长图. Triggers on "每日资讯", "每日简报", "早报", "国内热点", "国际热点", "GitHub 热门", "发群里", "日报海报", "生成 PNG".
---

# Daily Report Skill

Three steps: **collect → AI summarizes into Chinese → output**. The default output is a light tech-style PNG poster generated as SVG; in wxpilot it is rasterized by the host `sb_render_poster` callback and sent as a WeChat image. Collect, SVG generation, and Markdown use only the Python standard library and run in stdlib-only sandboxes.

## Quick Start

```bash
# 1. Collect 3 sources into raw JSON
python3 scripts/daily-report.py collect
# -> out/raw-YYYY-MM-DD.json

# 2. AI step: read the raw JSON, write out/digest-YYYY-MM-DD.json (schema below)

# 3. Output inside wxpilot (PNG uses the host sb_render_poster callback)
python3 scripts/daily-report.py render '<digest JSON>'
python3 scripts/daily-report.py render '<digest JSON>' -f md --stdout
```

PNG output is rendered by the host that provides the `sb_render_poster` callback (wxpilot); no third-party Python package is needed. The skill only generates SVG text plus Markdown/JSON with the standard library.

## Running in a sandbox (stdlib only, read-only skill dir)

Sandboxed runtimes such as wxpilot's eryx Python sandbox have CPython stdlib only: no pip, no `site-packages`, no native libcairo. wxpilot injects an async host callback `sb_render_poster(svg, name)` that rasterizes SVG and sends the PNG through its WeChat flow; the script detects it automatically, so no third-party package or writable output directory is needed:

```bash
# 1. Collect 3 sources, print raw JSON to stdout (no files written)
python3 scripts/daily-report.py collect --stdout

# 2. AI step: summarize into the digest JSON string (same schema as below)

# 3. Render: default png calls the host sb_render_poster callback and prints JSON metadata
python3 scripts/daily-report.py render '<digest JSON string>'
# or Markdown to stdout
python3 scripts/daily-report.py render '<digest JSON string>' -f md --stdout
```

`render` accepts a file path or an inline JSON string. PNG is rendered by the host `sb_render_poster` callback and sent as an image, and the callback result is printed as JSON (`name/width/height/bytes`). `--stdout` is only for `-f md`.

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

- **`png`** — 1080px-wide light tech poster ready to post in a WeChat group: dark gradient date on a soft light background, radar, grid background, white glass cards, per-section accent colors (国内 rose / 国际 sky / GitHub violet), numbered rows, source or language chips, total stars, and a barcode footer. The host rasterizes the SVG to PNG and sends it; no browser is involved.
- **`md`** — `out/daily-report-YYYY-MM-DD.md`, flat numbered list with section headings, titles linked to the original articles. With `--stdout` it prints the Markdown directly and writes no file.

## Script Details

**Entry:** `scripts/daily-report.py`（只调用 `daily_report.main`）

- Implementation lives in the `scripts/daily_report/` package, split by role: `models.py` (dataclasses + JSON contract), `sources.py` (RSS / GitHub scraping), `collect.py` (concurrent orchestration), `markdown_report.py`, `text_layout.py` (pure-Python width approximation / wrapping), `poster.py` (SVG layout), `cli.py`
- Standard library only for collect + SVG generation + Markdown — no pip install, no venv
- Default PNG path: `render_poster_svg()` builds the SVG with pure-Python width approximation, then the wxpilot host `sb_render_poster` callback rasterizes and sends it
- `collect()` builds a typed `Report`; `report_to_dict()` / `report_from_dict()` handle the JSON boundary and validate agent-written input
- 3 sources fetched concurrently, ~1–3 s; SVG generation is string concatenation; host rasterization takes about a second

## Customization

```python
china  = get_china_hot(8)             # 抽屉新热榜
world  = get_world_hot(6)             # 联合早报·国际
github = get_github_trending(10)
```

- `CHINA_HOT_FEED` / `WORLD_HOT_FEED` in `scripts/daily_report/sources.py` — any RSS URL on AnyFeeder; swap them to change sources
- Markdown shape lives in `render_markdown()` (`markdown_report.py`)
- Poster layout lives in `render_poster_svg()` (`poster.py`) and its `_header_svg` / `_row_svg` / `_panel_svg` helpers; accent colors in `SECTION_ACCENTS`, icons in `_ICON_PATHS`
- Data models and the digest JSON contract live in `models.py`

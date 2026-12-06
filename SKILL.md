---
name: daily-report
description: Daily briefing for Chinese readers. Pulls domestic hot topics (抽屉新热榜), international hot news (联合早报·国际) and GitHub Trending grouped by language over RSS, has the AI summarize every item in Chinese, then outputs Markdown or a plain-text digest formatted for WeChat group chats. Use when the user asks for a 每日简报/每日资讯/早报, 国内热点, 国际热点, a GitHub trending digest, or a message to paste into a WeChat group. Triggers on "每日资讯", "每日简报", "早报", "国内热点", "国际热点", "GitHub 热门", "发群里".
---

# Daily Report Skill

Three steps: **collect → AI summarizes into Chinese → output**. The script never calls an LLM or translation API, and has no third-party dependencies.

## Quick Start

```bash
# 1. Collect 4 sources into raw JSON
python3 scripts/daily-report.py collect
# -> out/raw-YYYY-MM-DD.json

# 2. AI step: read the raw JSON, write out/digest-YYYY-MM-DD.json (schema below)

# 3. Output
python3 scripts/daily-report.py render out/digest-YYYY-MM-DD.json        # WeChat group text (default)
python3 scripts/daily-report.py render out/digest-YYYY-MM-DD.json -f md  # Markdown
```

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

- **`wx`** — `out/daily-report-YYYY-MM-DD.txt`, plain text for a WeChat **group chat** (WeChat renders neither HTML nor Markdown): emoji section headers (🔥/📜/💬/💻), continuous 1…N numbering, summaries indented with a full-width space, one blank line between items, no links. Around 1,400–2,500 characters for 32 items — fits in a single message.
- **`md`** — `out/daily-report-YYYY-MM-DD.md`, flat numbered list with section headings, titles linked to the original articles.

## Script Details

**File:** `scripts/daily-report.py`

- Standard library only — no pip install, no venv, no browser
- `collect()` builds a typed `Report`; `report_to_dict()` / `report_from_dict()` handle the JSON boundary and validate agent-written input
- 4 sources fetched concurrently, ~1–3 s; rendering is string concatenation

## Customization

```python
china  = get_china_hot(8)             # 抽屉新热榜
world  = get_world_hot(6)             # 联合早报·国际
github = get_github_trending(10)
```

- `CHINA_HOT_FEED` / `WORLD_HOT_FEED` — any RSS URL on AnyFeeder; swap them to change sources
- Group-chat layout lives in `render_chat()`; section emoji are in `GROUP_ICONS` (🔥/🌍/💻)
- Markdown shape lives in `render_markdown()`

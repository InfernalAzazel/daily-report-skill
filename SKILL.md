---
name: daily-report
description: 面向中文读者的每日简报。抓取国内热点、国际热点和按语言分组的 GitHub Trending，由 AI 把每条总结成中文，默认输出 1080px PNG 海报（可直接发微信群），也可输出 Markdown。当用户需要 每日简报/每日资讯/早报、国内热点、国际热点、GitHub 热门、发到群里的图片、日报海报/PNG 长图时使用。触发词：每日资讯、每日简报、早报、国内热点、国际热点、GitHub 热门、发群里、日报海报、生成 PNG。
---

# 每日简报

三步：**采集 → AI 总结成中文 → 输出**。脚本入口：`scripts/daily-report.py`。

## 流程

1. 采集：运行 `collect --stdout`，原始 JSON 打印到 stdout。
2. 总结：按下方约定把原始 JSON 改写为 digest JSON 字符串。
3. 输出：运行 `render '<digest JSON>'`，默认生成 PNG 并自动发给用户；只要 Markdown 文本时运行 `render '<digest JSON>' -f md --stdout`。

中间数据直接放在参数或 stdout 中，不要写进技能目录。

## 怎么读、怎么写 digest JSON

- `collect --stdout` 的标准输出就是 digest 的底稿：保留 `date` / `weekday` / `updated`，以及每条除 `title`、`summary` 外的所有字段；**不要改写 `url` / `meta` / `group`，不要增删或重排条目**。
- 只把每条 `title` 和 `summary` 改写成中文：摘要约 30–60 字，不要编造（原文没有摘要就留空），GitHub `owner/repo` 标题保持原样。
- 结果结构如下，`render` 接受这段 JSON 字符串或文件路径：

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

- 默认 `-f png` 生成海报；只要文字时用 `-f md --stdout`，不会生成附件。

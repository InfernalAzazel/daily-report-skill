# 📅 每日简报（Daily Report Skill）

抓 3 类内容 → AI 总结成中文 → 输出一张**科技感 PNG 日报海报**（默认，直接发微信群），或 **Markdown** 归档。

- **国内热点**：抽屉新热榜（RSS）
- **国际热点**：联合早报·国际（RSS）
- **GitHub 热门**：Trending 按语言分类

脚本负责采集和输出；**总结与翻译由运行该技能的 AI 完成**，脚本不调用任何大模型接口。采集与 Markdown 只用标准库，PNG 由程序生成 SVG 后经 CairoSVG 栅格化。

## 效果预览

默认输出（`render`）是 1080px 浅色科技感 PNG，直接发微信群：

- 浅色 HUD 风格：白卡、渐变日期、扫描雷达、网格底纹、栏目配色、编号卡片、页脚条码
- 国内热点用玫红、国际热点用天蓝、GitHub 用紫色；GitHub 条目按语言打标签
- 同时保留 `out/daily-report-YYYY-MM-DD.svg`，可直接用浏览器或矢量工具打开调样式

Markdown（`-f md`）：

```
📅 **2026-12-06 每日资讯**

**国内热点**

1. **[马航 MH370 重启搜寻](https://…)**
> 马来西亚政府与搜寻公司签 7000 万美元对赌协议，找到残片才付费。
```

## 资讯源

| 板块 | 来源 | 说明 |
|---|---|---|
| 国内热点 | `plink.anyfeeder.com/chouti/hot` | 抽屉新热榜，当天 25 条左右；标题即内容，无独立摘要 |
| 国际热点 | `plink.anyfeeder.com/zaobao/realtime/world` | 联合早报·国际，当天更新，条目带摘要 |
| GitHub · 语言 | `github.com/trending` | 仓库、简介、语言、今日新增 star，按语言分组；无官方 RSS，直接解析页面 |

> 微博热搜 / 知乎热榜的 RSS 实测已不可用（503 / 404）；人民网、中新网直连 RSS 停在 2025-06，因此不用。

## 目录结构

```
daily-report-skill/
├── SKILL.md                 # 技能定义：流程 + AI 总结契约
├── README.md                # 本文件
├── requirements.txt         # cairosvg（PNG 依赖）
├── docs/project-facts.md    # 项目事实：命令、门禁、环境
├── scripts/daily-report.py  # 采集 / 校验 / Markdown / SVG 海报 / CairoSVG
└── out/                     # 生成物（raw / digest / md / svg / png），git 忽略
```

## 使用方式

三步：**采集 → AI 总结 → 输出**。

### 1. 采集

```bash
python3 scripts/daily-report.py collect
# -> out/raw-2026-12-06.json（约 24 条，原语言）
```

### 2. 交给 AI 总结

把 `raw-*.json` 每条 `title` / `summary` 译成中文并压缩成一句，其余字段（`url`、`meta`、`group`）原样保留，存成 `digest-YYYY-MM-DD.json`。约束见 `SKILL.md`。

### 3. 输出

```bash
python3 scripts/daily-report.py render out/digest-2026-12-06.json          # 科技感 PNG（默认）
python3 scripts/daily-report.py render out/digest-2026-12-06.json -f png   # 同上
python3 scripts/daily-report.py render out/digest-2026-12-06.json -f md    # Markdown
```

- `png` → `out/daily-report-2026-12-06.png`：1080px 宽的全页长图，直接发微信群；同目录保留同名 `.svg`，方便调样式或重新栅格化。
- `md` → `out/daily-report-2026-12-06.md`：通用 Markdown，可推到其他渠道或存档。

`render` 也接受 `raw-*.json`，用于跳过 AI 步骤做样式自检。

### 定时运行（每天 08:00，东八区）

```bash
0 8 * * * cd /path/to/daily-report-skill && python3 scripts/daily-report.py collect
```

采集后由 agent 读 `out/raw-*.json` 写 `out/digest-*.json`，再执行 `render …`（默认输出 PNG）。

## 运行要求

- Python 3.9+
- `collect` / `-f md` 只用标准库
- 默认的 PNG 输出需要 [CairoSVG](https://cairosvg.org/) 与系统 libcairo：

```bash
python3 -m pip install -r requirements.txt   # cairosvg
brew install cairo                           # macOS 需要 libcairo
```

如果 Python 是系统/uv 管理环境，建议先建虚拟环境：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/daily-report.py render out/digest-2026-12-06.json
```

脚本会自动探测 macOS 上 Homebrew 的 libcairo；不需要浏览器或 Node.js。

- 需要一个 AI（agent）做第 2 步的总结/翻译

## 性能

- 采集 3 个源并发进行，约 1~3 秒
- SVG 生成是纯字符串拼接，毫秒级
- CairoSVG 栅格化约 1 秒
- 一天 24~32 条的长图为 1080×约 5100px

## 自定义

各板块条数在 `collect()` 里改：

```python
china  = get_china_hot(8)             # 国内热点
world  = get_world_hot(6)             # 国际热点
github = get_github_trending(10)      # GitHub 热门
```

- 换源：改 `CHINA_HOT_FEED` / `WORLD_HOT_FEED`（AnyFeeder 上任意 RSS 地址）
- Markdown 版式：`render_markdown()`
- 海报版式：`render_poster_svg()` 及各 `_header_svg` / `_row_svg` / `_panel_svg`；栏目配色在 `SECTION_ACCENTS`，图标在 `_ICON_PATHS`

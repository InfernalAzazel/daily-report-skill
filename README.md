# 📅 每日简报（Daily Report Skill）

抓 3 类内容 → AI 总结成中文 → 输出一张**科技感 PNG 日报海报**（默认，直接发微信群），或 **Markdown** 归档。

- **国内热点**：抽屉新热榜（RSS）
- **国际热点**：联合早报·国际（RSS）
- **GitHub 热门**：Trending 按语言分类

脚本负责采集和输出；**总结与翻译由运行该技能的 AI 完成**，脚本不调用任何大模型接口。采集与 Markdown 只用标准库，PNG 由程序生成 SVG 后调用 Chromium 无头截图得到。

## 效果预览

默认输出（`render`）是 1080px 浅色科技感 PNG，直接发微信群：

- 浅色 HUD 风格：白卡、渐变日期、扫描雷达、网格底纹、栏目配色、编号卡片、页脚条码
- 国内热点用玫红、国际热点用天蓝、GitHub 用紫色；GitHub 条目按语言打标签
- PNG 默认写入 `output/daily-report-YYYY-MM-DD.png`；在 wxpilot 沙盒中会自动作为附件发送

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
├── ruff.toml                # lint 配置
├── pyrightconfig.json       # 类型检查配置
├── docs/project-facts.md    # 项目事实：命令、门禁、环境
├── scripts/
│   ├── daily-report.py      # 命令行入口
│   └── daily_report/        # 实现包：models / sources / collect / markdown_report / text_layout / poster / cli
└── output/                  # render 产物（png / md），git 忽略
```

## 使用方式

三步：**采集 → AI 总结 → 输出**。

### 1. 采集

```bash
python3 scripts/daily-report.py collect
# 原始 JSON 写到系统临时目录 daily-report/raw-YYYY-MM-DD.json，并打印路径（也可加 --stdout 直接打印）
```

### 2. 交给 AI 总结

把 `raw-*.json` 每条 `title` / `summary` 译成中文并压缩成一句，其余字段（`url`、`meta`、`group`）原样保留，存成 `digest-YYYY-MM-DD.json`。约束见 `SKILL.md`。

### 3. 输出

```bash
# 本机运行（默认 PNG，写入 output/）
python3 scripts/daily-report.py render '<digest JSON>'
# 或输出 Markdown 到 stdout
python3 scripts/daily-report.py render '<digest JSON>' -f md --stdout
```

- `png` → 用 Chromium 无头截图成 1080px 长图，默认写入 `output/`；在 wxpilot 沙盒里会自动作为附件发送。
- `md` → 可通过 `--stdout` 打印 Markdown，也可用 `-f md` 写入 `output/` 下的文件。

`render` 也接受 `raw-*.json`，用于跳过 AI 步骤做样式自检。

### 在沙盒里运行（完整 Python + Chromium、技能目录只读）

wxpilot 的 Docker 沙盒自带完整的 Python 3.12 和 Chromium。工作目录是 `/workspace`，技能目录只读挂载在 `/skills/daily-report`（环境变量 `WXPILOT_SKILL_DIR`）；`collect` 的中间文件默认写到临时目录，`render` 的产物默认写到 `output/`，运行结束后 `output/` 里的普通文件会自动作为附件发送：

```bash
# 1. 采集，raw JSON 直接打到 stdout（不写文件）
python3 "$WXPILOT_SKILL_DIR/scripts/daily-report.py" collect --stdout

# 2. AI 总结出 digest JSON 字符串

# 3. 默认渲染 PNG：写入 output/，运行结束后自动作为附件发送
python3 "$WXPILOT_SKILL_DIR/scripts/daily-report.py" render '<digest JSON>'

# 或直接输出 Markdown 到 stdout（json 参数支持文件路径或 { 开头的 JSON 文本）
python3 "$WXPILOT_SKILL_DIR/scripts/daily-report.py" render '<digest JSON>' -f md --stdout
```

在 wxpilot 里也可以用 `run_skill_script` 运行 `scripts/daily-report.py`（`args` 传子命令参数）。PNG 输出依赖 Chromium（`chromium` / `chromium-browser` / `google-chrome` 任一命令）；`--stdout` 只支持 `-f md`。

### 定时运行（每天 08:00，东八区）

```bash
0 8 * * * cd /path/to/daily-report-skill && python3 scripts/daily-report.py collect
```

采集后由 agent 读 `raw-*.json`（`collect` 打印的临时路径），生成 digest JSON（可存临时文件或直接内联），再执行 `render …`（默认输出 PNG 到 `output/`）。

## 运行要求

- Python 3.9+
- `collect` / SVG 生成 / `-f md` 只用标准库
- PNG 输出需要 Chromium（wxpilot 沙盒镜像已自带）
- 需要一个 AI（agent）做第 2 步的总结/翻译

## 性能

- 采集 3 个源并发进行，约 1~3 秒
- SVG 生成是纯字符串拼接，毫秒级
- Chromium 无头截图约 1 秒
- 一天 24~32 条的长图为 1080×约 5100px

## 自定义

各板块条数在 `scripts/daily_report/collect.py` 的 `collect()` 里改：

```python
china  = get_china_hot(8)             # 国内热点
world  = get_world_hot(6)             # 国际热点
github = get_github_trending(10)      # GitHub 热门
```

- 换源：改 `scripts/daily_report/sources.py` 里的 `CHINA_HOT_FEED` / `WORLD_HOT_FEED`（AnyFeeder 上任意 RSS 地址）
- Markdown 版式：`scripts/daily_report/markdown_report.py` 的 `render_markdown()`
- 海报版式：`scripts/daily_report/poster.py` 的 `render_poster_svg()` 及各 `_header_svg` / `_row_svg` / `_panel_svg`；栏目配色在 `SECTION_ACCENTS`，图标在 `_ICON_PATHS`
- 数据模型与 JSON 契约：`scripts/daily_report/models.py`

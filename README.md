# 📅 每日简报（Daily Report Skill）

抓 3 类内容 → AI 总结成中文 → 输出 **Markdown** 或 **适合微信群聊的纯文本**。

- **国内热点**：抽屉新热榜（RSS）
- **国际热点**：联合早报·国际（RSS）
- **GitHub 热门**：Trending 按语言分类

脚本负责采集和输出；**总结与翻译由运行该技能的 AI 完成**，脚本不调用任何大模型接口，也不需要任何第三方包。

## 效果预览

微信群聊文本（`-f wx`，默认）：

```
📅 12月6日 周日 · 每日简报
共 24 条 · 13:23 更新

🔥 国内热点

1. 中国电科公开车载高能微波武器
　维和涂装的 8×8 底盘，可高机动部署高能微波武器系统。

2. 马航 MH370 重启搜寻
　马来西亚政府与搜寻公司签 7000 万美元对赌协议，找到残片才付费。

🌍 国际热点

9. 美中情局局长：普京短期内无意就俄乌战争寻求外交解决方案
　拉特克利夫认为普京至少要等到明年春季才可能考虑外交途径。

💻 GitHub · TypeScript

15. Infisical/infisical
　开源密钥与配置管理平台。
　今日 +499 stars
```

Markdown（`-f md`）：

```
📅 **2026-12-06 每日资讯**

**国内热点**

1. **[马航 MH370 重启搜寻](https://…)**
> 马来西亚政府与搜寻公司签 7000 万美元对赌协议，找到残片才付费。
```

微信群聊里 HTML 和 Markdown 都不会渲染，所以 `wx` 只输出纯文本：栏目用 emoji 开头，摘要用全角空格缩进，条目间空一行。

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
├── docs/project-facts.md    # 项目事实：命令、门禁、环境
├── scripts/daily-report.py  # 全部实现（仅标准库）
└── out/                     # 生成物（raw / digest / md / html），git 忽略
```

## 使用方式

三步：**采集 → AI 总结 → 输出**。

### 1. 采集

```bash
python3 scripts/daily-report.py collect
# -> out/raw-2026-12-06.json（32 条，原语言）
```

### 2. 交给 AI 总结

把 `raw-*.json` 每条 `title` / `summary` 译成中文并压缩成一句，其余字段（`url`、`meta`、`group`）原样保留，存成 `digest-YYYY-MM-DD.json`。约束见 `SKILL.md`。

### 3. 输出

```bash
python3 scripts/daily-report.py render out/digest-2026-12-06.json          # 微信群聊文本（默认）
python3 scripts/daily-report.py render out/digest-2026-12-06.json -f wx    # 同上
python3 scripts/daily-report.py render out/digest-2026-12-06.json -f md    # Markdown
```

- `wx` → `out/daily-report-2026-12-06.txt`：纯文本，直接复制到微信群发送；不带链接、不带 Markdown 符号。
- `md` → `out/daily-report-2026-12-06.md`：通用 Markdown，可推到其他渠道或存档。

`render` 也接受 `raw-*.json`，用于跳过 AI 步骤做样式自检。

### 定时运行（每天 08:00，东八区）

```bash
0 8 * * * cd /path/to/daily-report-skill && python3 scripts/daily-report.py collect
```

采集后由 agent 读 `out/raw-*.json` 写 `out/digest-*.json`，再执行 `render … -f wx`。

## 运行要求

- Python 3.9+
- **零第三方依赖** —— 只用标准库
- 需要一个 AI（agent）做第 2 步的总结/翻译

## 性能

- 采集 4 个源并发进行，约 1~3 秒
- 渲染是纯字符串拼接，毫秒级
- 一天 32 条的群聊文本约 1400~2500 字，一条消息发得完

## 自定义

各板块条数在 `collect()` 里改：

```python
china  = get_china_hot(8)             # 国内热点
world  = get_world_hot(6)             # 国际热点
github = get_github_trending(10)      # GitHub 热门
```

- 换源：改 `CHINA_HOT_FEED` / `WORLD_HOT_FEED`（AnyFeeder 上任意 RSS 地址）
- 群聊版式：`render_chat()`；栏目 emoji 在 `GROUP_ICONS`（🔥/🌍/💻）
- Markdown 版式：`render_markdown()`

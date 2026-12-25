# 图文卡片渲染与视觉质检引擎（v2 · 零依赖 HTML/CSS）

把 JSON 卡片规格或 HTML/CSS 确定性渲染成 **1080×1440** 小红书图文卡，同时输出 **DOM 溢出/重叠体检报告（`qa.json`）** 与 **全局总览联系表（`contact_sheet.png`）**。

- **100% Python 3 stdlib + 本机无头 Chrome/Chromium**，零 `pip` 依赖（不需要 Pillow / Playwright）。
- **中文像素级精确、零错字、可复现**；支持先出快速 CSS 原型与文案同审，再决定是否叠接 AI 无字底图。

## 快速开始（v2 JSON 规格模式）

直接用内置示例规格试跑：

```bash
python3 assets/card-template/build_cards.py \
  --spec assets/card-template/sample_spec.json \
  --out /tmp/danqing-cards \
  --title-off
```

运行后在输出目录生成：
- `P1-cover.png` … `P4-takeaway.png`：1080×1440 成品卡
- `P1-cover-title-off.png`：开启 `--title-off` 时额外生成的无字封面（隐藏文案层，保留底图/标识）
- `qa.json`：每张卡的真实像素尺寸与 DOM 体检结果（`overflow_y`、`overflow_x`、`badge_overlap`、`content_bottom`、`badge_top`）
- `contact_sheet.png`：纯 HTML→Chrome 拼出的多列总览联系表，每张缩略图标注文件名与 `PASS` / `OVERFLOW` 状态

## 完整 CLI 参数

```bash
python3 assets/card-template/build_cards.py \
  --spec cards.json \
  [--out ./cards] \
  [--theme editorial] \
  [--only P1,P3] \
  [--title-off] \
  [--no-contact-sheet] \
  [--allow-overflow] \
  [--chrome /path/to/chrome] \
  [--dry-run]
```

| 参数 | 说明 |
|---|---|
| `--spec <path>` | JSON 卡片规格文件（不传时回退到文件内 `THEME`/`BADGE`/`CARDS` 向后兼容模式） |
| `--out <dir>` | 输出目录（默认与 `--spec` 同目录） |
| `--theme <name>` | 覆盖 spec 中的主题（`editorial` \| `vintage` \| `receipt` \| `matrix` \| `bulletin` \| `paper` \| `mechanical-manuscript`） |
| `--only P1,P3` | 仅重绘指定卡片，支持前缀（`P1` 命中 `P1-cover`）或完整 ID |
| `--title-off` | 为 `role: "cover"` 或标记 `title_off: true` 的卡片额外渲染 `<id>-title-off.png` |
| `--no-contact-sheet` | 跳过 `contact_sheet.png` 生成 |
| `--allow-overflow` | 即使 `qa.json` 检出溢出/角标重叠也返回退出码 `0`（默认有失败项时返回 `1`） |
| `--chrome <path>` | 显式指定 Chrome/Chromium 路径（也支持环境变量 `DANQING_CHROME` / `CHROME_BIN`） |
| `--dry-run` | 离线校验 JSON 规格与 HTML 组装，不启动 Chrome、不写磁盘 |

## JSON 规格结构（参见 `sample_spec.json`）

```json
{
  "theme": "editorial",
  "badge": "寻 e-acc.ai · 手搓skill #1",
  "width": 1080,
  "height": 1440,
  "scale": 2,
  "cards": [
    {
      "id": "P1-cover",
      "role": "cover",
      "bg_image": null,
      "bg_overlay": "linear-gradient(180deg, rgba(251,251,253,0.90) 0%, rgba(251,251,253,0.35) 55%, rgba(251,251,253,0.92) 100%)",
      "logo_image": null,
      "kicker": "手搓SKILL · #01",
      "title": "标题主句<br><span class='red'>关键词强调</span>",
      "subtitle": "副标题说明读者能直接带走什么",
      "footnote": ""
    },
    {
      "id": "P2-insight",
      "role": "content",
      "html": "<div class='main'><div class='tag'>01 / 核心机制</div><h2>一张卡讲清一件事</h2><div class='body-md'>正文说明，支持 <span class='hl'>高亮</span> 与 <span class='red'>强调</span>。</div></div>"
    }
  ]
}
```

- **自动角标**：当卡片 `html` 未手写 `.badge` 且顶层 `badge` 非空时自动注入；也支持单卡 `"badge": ""` 局部覆盖。
- **P1 合成器**：当 `role: "cover"` 使用结构化字段时，支持叠接 `bg_image`（支持相对路径/绝对路径/`file://`/`data:`）+ `bg_overlay` + `logo_image`，配合 `--title-off` 可一键输出无字封面版。

## 主题与共享 Class 词汇表

6 套内置主题（预览见 `previews/`）+ 1 套手稿扩展主题：
- `editorial`：Apple / Swiss 现代浅色编辑风（Skill / AI 工具 / 产品拆解，默认推荐）
- `receipt`：收银小票（价格 / 成本 / 账单）
- `vintage`：仿古版画（系列深帖）
- `matrix`：CRT 磷光绿数字雨（极客 / CLI / Agent）
- `bulletin`：黑底红白号外（热点事件 / 情绪贴）
- `paper`：浅米引纸（轻教程 / 清单 / 语录）
- `mechanical-manuscript`：机械手稿（本地仓自动加载 `assets/card-themes/mechanical-manuscript/`；公开瘦身镜像无大底图时自动降级为纯 CSS 仿古手稿）

所有主题共用同一套 class 词汇表：
- 基础：`tag` / `h1` / `h2` / `kicker` / `body-md` / `strong` / `red`（主题强调色）/ `hl`（主题高亮）/ `sub` / `quote-block` / `note-sm` / `list` / `decide` / `cta` / `badge`
- v2 扩展：`panel` / `row` / `grid-2` / `line` / `source` / `footnote` / `cover-bg` / `cover-overlay` / `cover-logo` / `title-off`

主题路由规则与 P1 构图种子见 [`THEMES.md`](THEMES.md)。

## 向后兼容模式（无 `--spec`）

旧版拷贝脚本直接改内联 `THEME` / `BADGE` / `CARDS` 的用法继续保留：

```bash
cp -r assets/card-template posts/<你的笔记>/cards
python3 posts/<你的笔记>/cards/build_cards.py
```

## 依赖

本机安装任意版本的 Google Chrome、Chromium 或 Microsoft Edge。脚本会自动探测常见 macOS / Linux / Windows 安装路径，也可通过 `--chrome` 或环境变量 `DANQING_CHROME` / `CHROME_BIN` 指定。

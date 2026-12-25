# 卡片主题库 · 写笔记时自动选主题

做卡片前（方案 B 渲染，或给图像模型写 P1 prompt 前）先过这张路由表，把结果写进 `note.md`：
`theme: <name>` + 一句选择理由。同一篇笔记 P1→Pn 只用一个主题。

## 路由规则（按优先级从上到下，命中即停）

1. **系列一致性**：属于已有系列的笔记沿用该系列既定主题——【AI前沿速递】= `vintage`，【手搓skill】/ 现代产品工具 = `editorial`。
   搜索号的识别度长在搜索结果页里，系列内不轻易换肤；确要换须在 `note.md` 写明理由。
2. **题材关键词**（单篇、无系列约束时）：

   | 主题 | 命中关键词 |
   |---|---|
   | `editorial` | Skill 手搓 / 现代产品 / AI 工具工作流 / 提示词模板 / 效率方法论 / 清爽教程拆解（Apple / Swiss 浅色编辑风） |
   | `receipt` | 价格 / 涨价降价 / 成本 / 账单 / token 计价 / 订阅费 / 省钱——凡是“要算账”的题材 |
   | `matrix` | 终端 / CLI / Codex / API / agent / 开源权重 / 算力 / 黑客 / 安全 / 泄漏 / 极客文化 |
   | `bulletin` | 官宣 / 发布会 / 撕逼 / 站队 / 下架 / 塌房 / 里程碑事件——情绪贴（推荐引擎） |
   | `mechanical-manuscript` | 机械原理 / 硬件结构 / 技术史 / 历史考据 / 科学长文剖面手稿 |
   | `vintage` | 新模型深度解读 / 机制拆解 / 避坑指南——搜索深帖 |
   | `paper` | 轻教程 / 清单 / 语录 / 个人思考——调性轻的内容 |

3'. **反重复检查（2026-08-06 加）**：路由选定后，回看最近 2 篇的 `theme`。若与上一篇相同**且题材也相近**（例如连着两篇都是涨价），换用次优主题——主页 grid 上连续两张同款封面会被读成重复发文。系列一致性让位于此。

3. **引擎兜底**（关键词都不明显时）：要评论和情绪冲击（推荐引擎）→ `bulletin`；
   要收藏和长尾（搜索引擎）→ `editorial`、`vintage` 或 `paper`。

## 主题一览（6 + 1）

| name | 视觉 | `.red` / `.hl` 落到 | P1 主视觉画法（CSS / AI 底图种子） |
|---|---|---|---|
| `editorial` | 白→浅灰渐变（#ffffff→#f5f5f7）+ 顶部钴蓝细线 + 瑞士极简排版 + 圆角 `.panel` | 钴蓝 #0071e3 / 柔蓝高亮 #e6f0ff | 现代苹果/瑞士编辑风：高留白浅色网格、克制钴蓝主标、清晰数据行与 `.panel` 卡片；配合 `--title-off` 可无缝叠接无字 AI 封面底图 |
| `receipt` | 暗色台面 + 白色小票（撕口锯齿、虚线、条形码、等宽字） | 收银红 #c8352b / 荧光黄 | 小票化：店头 + 品牌图标 + 账目行 + TOTAL 反白 + 斜盖红章；EP 编号做成 `NO. n` 单号 |
| `vintage` | 仿古纸 + 方格 + 宋体版画 | 砖红 #b33a24 / 加深纸底 | 版画器物：天平、价目牌、钤印，SVG 细线绘制 |
| `matrix` | CRT 磷光绿终端 + 数字雨 + 扫描线 | 琥珀 #ffb347 / 磷光绿高亮 | CRT 终端辉光、磷光绿数字雨、暗室、黑客帝国、像素等宽字 |
| `bulletin` | 黑底 + 红条 + 特大白字号外 | 警报红 #ff453a / 荧光黄 | 高对比新闻号外、红黑大字、印刷网点、突发感 |
| `paper` | 浅米 + 左上大引号 + 大留白 | 朱红 #d63a2c / 明黄 | 浅米纸面、极简速写、大留白 |
| `mechanical-manuscript` | 旧纸技术手稿 + 机械剖面底图 + 宋体/黑体混排（公开瘦身镜像下自动降级为纯 CSS 仿古手稿） | 锈红 #a43c22 / 淡锈底 | 精密机械剖面、活字排版机、墨蓝线稿、旧纸留白；本地仓库自动加载 `assets/card-themes/mechanical-manuscript/`，精简分发包自动启用纯 CSS 降级 |

色板出处：`editorial` 取自 Apple / Swiss 现代技术编辑规范（#ffffff / #f5f5f7 / #1d1d1f / #6e6e73 / #0071e3 / #e6f0ff）；
`matrix` 采用高对比 CRT 磷光绿暗色终端色板（#030806 / #33ff66 / #a4ffc0 / #ffb347），灵感来自黑客帝国数字雨；
`vintage` 取自 2026-07/08 系列卡实测视觉（#f2e5c8 / #142624 / #b33a24）；
`mechanical-manuscript` 取自 `assets/card-themes/mechanical-manuscript/` 原创手稿资产（#e9d8b6 / #182523 / #a43c22）。

## 用法（v2 数据驱动推荐）

```bash
# 1. 快速原型 + DOM 溢出体检 + 总览联系表 + 无字封面
python3 assets/card-template/build_cards.py \
  --spec posts/<你的笔记>/cards/cards.json \
  --out posts/<你的笔记>/cards \
  --title-off

# 2. 一键换肤复审（不改内容 JSON）
python3 assets/card-template/build_cards.py \
  --spec assets/card-template/sample_spec.json \
  --theme editorial \
  --out /tmp/preview-cards
```

- 主题只换 CSS，class 词汇表不变：同一份 `cards.json` 换 `--theme` 即整套换肤。
- `.red` 语义是“主题强调色”（`editorial` 下是钴蓝，`matrix` 下是琥珀，`mechanical-manuscript` 下是锈红），`.hl` 是“主题高亮”，写卡面时照常用。
- **快速原型门禁**：先用本模板出 CSS 原型、`qa.json` 与 `contact_sheet.png`，把文案、断行与构图一起过审；确认后再决定是否为 P1 补 AI 无字底图（通过 `bg_image` + `bg_overlay` 合成，并用 `--title-off` 输出纯图版）。
- 加新主题：`themes/<name>.css`（复刻 class 词汇表）+ 可选 `themes/<name>.decor.html`（卡内装饰层，渲染时自动注入）+ `previews/<name>.png` + 本文件路由表加一行。

预览图见 `previews/`（六套内置主题以同一通用封面渲染，直观对比）。

# 图片笔记与快速视觉原型（S5 · 模态 A）

本文件适用于 S2 路由确定的**模态 A：`图片笔记`（3:4 Carousel 多图翻页）**。若展示的是可玩 WebApp、交互界面或动效前后对比，请改走 [`video-demo.md`](video-demo.md)；若是 1500–3000 字严肃深度长文，请改走 [`long-article.md`](long-article.md)。

## 一、适用场景与动态卡片结构

**什么时候选图片笔记**：Skill / 提示词直接抄作业、框架拆解、清单避坑、工具横评对照。收藏是小红书知识类的核心行为，图文 carousel 收藏率与长尾搜索复利最高（对多数技术/知识号而言，可复用 Skill/清单图文的收藏率与长尾涨粉效率通常显著高于一次性娱乐/梗图内容；具体仍以账号自身数据为准）。

**张数由内容密度决定（通常 5–10 张，不是硬配额）**：
- `P1 封面`：信息流点击入口——强主体、强对比、缩略图一眼能懂。
- `P2 痛点 / 反差`（按需）：让读者对号入座或先看前后对比，引出解法。
- `P3..Pn 核心单元`：严格**一卡一个要点**，带序号、短行、留白足；复杂技术系统命中预检时预留 1 张横向无字概念总览图。
- `P(末) 收尾`：一句话结论 + 利他交付物清单/出处 + 合规关注与接话引子。

信息少就少做，信息多就拆页，不为凑数造废页，也不把三个观点硬塞进一页。

---

## 二、快速视觉原型门禁（Fast Visual Prototype Gate · v2 核心升级）

> **取代旧版“必须先逐字锁死全部卡片文案才能出图”的串行阻塞。** 纯文字阶段根本看不出断行、留白和视觉重心；先零成本渲出 CSS 原型 + 联系表，让文案与排版一起迭代，效率高一倍。

标准执行节奏：
1. **先过 S4 文本预检**：确认 `python3 scripts/note_lint.py posts/<slug>/note.md` 返回 `0`。
2. **写规格 JSON 并立刻渲 CSS 原型**：在 `posts/<slug>/cards/cards.json` 填好主题、角标和卡片内容，直接运行 `build_cards.py --spec ... --title-off`（耗时几秒、零模型费用）。
3. **自动产出三件套**：
   - `P1-*.png … Pn-*.png`（1080×1440）及 `P1-*-title-off.png`（去标题识别测试版）；
   - `qa.json`（无头 Chrome DOM 自动测量高度溢出、横向溢出、角标重叠与像素尺寸）；
   - `contact_sheet.png`（全套缩略图总览表，自带绿色 `PASS` / 红色 `OVERFLOW` 标签）。
4. **图文并轨审阅**：把 `contact_sheet.png` + `qa.json` 异常项 + `note.md` 文案一次呈给用户，同时改文案和改版式；只要发现溢出或断行丑，改 `cards.json` 秒级重跑。
5. **付费 / 耗时 AI 封面单独确认**：只有当 P1 需要调用付费/耗时的 AI 图像模型（方案 A 底图）或绘制 `infographic-diagram` 横向母图时，在真正出图前做 **1 轮简短构图确认**，避免没对准构图就烧额度。用户回复“确认 / 可以 / 继续 / 生成 / 做图”后立刻出图并合成终版。

---

## 三、`build_cards.py` v2 与 6+1 主题系统

仓库内置零依赖（纯 Python 3 stdlib + 无头 Chrome/Chromium）数据驱动渲染器 `assets/card-template/build_cards.py`，**不要再为每篇笔记从零复制改写渲染脚本**。

### 1. 标准命令

```bash
python3 assets/card-template/build_cards.py \
  --spec posts/<slug>/cards/cards.json \
  --out posts/<slug>/cards \
  --title-off
```

常用参数：
- `--spec <cards.json>`：JSON 卡片规格文件（格式参考 `assets/card-template/sample_spec.json`；不传 `--spec` 时兼容旧版内联 `CARDS` 用法）。
- `--out <dir>`：成图、HTML、`qa.json` 与 `contact_sheet.png` 输出目录。
- `--theme <name>`：临时覆盖规格中的主题，方便一键换肤比稿。
- `--only P1,P3`：仅重渲指定卡片 ID，局部改字不必全套重跑。
- `--title-off`：额外渲染隐藏全部标题/副标题/标签的 `<id>-title-off.png`，直接服务“去标题识别测试”。
- `--no-contact-sheet`：跳过生成 `contact_sheet.png`。
- `--allow-overflow`：仅用于调试；**默认任何卡片存在垂直/水平溢出、角标重叠或尺寸非 1080×1440 时，脚本退出码 `1` 阻断发布**。
- `--chrome <path>`：显式指定 Chrome/Chromium 路径（也支持 `DANQING_CHROME` / `CHROME_BIN` 环境变量）。
- `--dry-run`：仅生成 HTML 检查模板，不启动浏览器截图。

### 2. JSON 规格关键字段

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
      "subtitle": "一句话说清读者能直接带走什么",
      "footnote": ""
    },
    {
      "id": "P2-step",
      "role": "content",
      "html": "<div class='main'><div class='tag'>01 / 核心步骤</div><h2>一张卡只讲清一件事</h2><div class='body-md'>短句说明，支持 <span class='hl'>高亮</span> 与 <span class='red'>强调</span>。</div></div>"
    }
  ]
}
```

### 3. 主题路由（6 个公共主题 + 1 个本地主题）

先读 `assets/card-template/THEMES.md` 按优先级自动选肤（系列一致性 > 题材关键词 > 反重复检查 > 引擎兜底），并把 `theme: <name>` 与一句理由写入 `note.md`：

| 主题名 | 视觉气质 | 典型适用题材 |
|---|---|---|
| **`editorial`** *(v2 新增)* | Apple / Swiss 现代轻编辑风（白灰底 + 钴蓝强调 + 紧致黑体） | Skill 实操教程、工程方法论、工具对比、清新干货 |
| **`vintage`** | 仿古纸 + 方格 + 宋体版画 + 砖红强调 | 新模型深度解读、机制拆解、【AI前沿速递】系列 |
| **`receipt`** | 暗色台面 + 白色购物小票 + 锯齿撕口 + 条形码 | 价格/涨降价/成本核算/token 计价/订阅账单 |
| **`matrix`** | CRT 磷光绿终端 + 数字雨 + 琥珀强调 | CLI / Agent / 开源权重 / 算力 / 安全 / 极客工具 |
| **`bulletin`** | 黑底 + 警报红条 + 特大号外白字 | 官宣/发布会/突发事件/站队情绪贴（推荐引擎） |
| **`paper`** | 浅米纸面 + 左上大引号 + 大留白 | 轻教程、清单、个人洞察、语录 |
| **`mechanical-manuscript`** | 原创旧纸机械手稿（`assets/card-themes/mechanical-manuscript/`） | 精密机制/原理科普；无本地大图底图时 `build_cards.py` 自动平滑降级为 CSS 仿古纸 |

> **🔴 卡面品牌署名硬红线**：所有卡片页脚/角标（`badge`）必须写作者真实账号署名（例如 **`寻 e-acc.ai`**，使用者替换为自己的账号名）。**任何卡片、角标、页脚中严禁出现 `丹青` / `danqing`**（`danqing` 仅为仓库名，绝不上画面；`scripts/note_lint.py` 会以 `E_BRAND_SIGNATURE` 硬拦截）。

---

## 四、P1 封面决策：AI 视觉底图 vs 纯 CSS 封面（含 AI 声明权衡）

P1 是信息流与搜索结果页的点击开关（封面点击率跌破 15% 必须优先优化封面）。选择生成路线前，先做 **AI 声明权衡**：

| 路线 | 做法 | 优势 | 实测权衡（AI 声明与成本） |
|---|---|---|---|
| **方案 A + B 合成（AI 无字底图 + CSS 叠字）** | 用当前环境原生图像工具（如 `imagegen`）或图像 API 画无字/少字高冲击底图，再填进 `cards.json` 的 `bg_image` 由 `build_cards.py` 精确叠加中文标题与官方 Logo | 强视觉主体与氛围，适合品牌/产品/人物新闻、高审美封面拉 CTR | **AI 声明权衡**：实测 AI 封面图容易触发小红书平台图片识别并要求逐篇勾选「AI 声明」（属笔记级合规标识，非账号级处罚，但可能与发文频次叠加影响初始推荐）。同时有生图成本，动图前须先确认构图 |
| **纯方案 B（全 HTML/CSS 确定性渲染）** | 直接用 `editorial` / `receipt` / `matrix` 等主题渲染 P1，配真实产品截图或官方矢量图标 | 零错字、秒级迭代、**不触发平台 AI 图片声明** | 适合 Skill 抄作业、账单对比、终端实操、清单框架等本身靠信息排版和真截图赢点击的题材 |

**切换与生图纪律**：
- 方案 A 优先调用当前 agent 环境自带的原生图像工具（如 `imagegen`）并直接落盘到 `posts/<slug>/cards/`，不绕浏览器；无原生工具时才用已登录的图像页面或 API。
- 方案 A 连续失败 2–3 次立刻切回纯方案 B，不死磕。
- 严禁让图像模型凭记忆画中文大段文字或伪造官方 Logo；中文与品牌标识一律通过 `build_cards.py` HTML/CSS 确定性叠加。
- 若从浏览器下载图片，直接下载原图文件并用 `ls` 核对，**绝不用 `canvas.toDataURL` 把 1MB+ base64 塞回上下文**。

### 品牌 / 产品 / 人物新闻：去标题识别测试（Title-Off Recognition Test）

涉及具体品牌、模型、产品或人物的 P1 封面，绝不能只画“延期、涨价、发布”的抽象隐喻。使用 `build_cards.py --title-off` 生成 `P1-*-title-off.png`，缩到信息流缩略图大小只看画面不读字：

1. 画面必须包含 **≥ 2 个相互独立的主题信号**，且至少 **1 个是主体专属信号**（可核验的官方标识、准确品牌视觉、真实产品界面、产品外形、人物肖像或其他标志性主体）。
2. 通用的科技粒子、服务器、时钟、日历、箭头、手机或背影只能表达“事件”，不能单独充当主体信号。
3. 若盖掉标题后，这张图能套给 3 个不同品牌，直接判不通过——补充主体信号或重画。
4. 品牌准确性高于“像某品牌”的氛围：Logo 与界面优先用官方素材或真实一手截图；品牌色仅作辅助；无可靠官方素材时绝不凭空编造，改用真实界面并在 `note.md` 注明素材来源。
5. **双版同审**：完整封面看点击欲与排版，`-title-off.png` 看主题识别，两版都过才算完成。

---

## 五、`infographic_check`：复杂技术概念总览图预检

只要内容涉及知识 / 框架 / 技术概念 / 系统机制，开工前必做这张预检表。命中任一条，必须在卡片序列中预留 1 张“复杂概念总览图”，并读取 [`infographic-diagram-prompt.md`](infographic-diagram-prompt.md) 填写变量：

| 触发项 | 判断标准 | 命中示例 |
|---|---|---|
| 组成部分多 | 同一主题要解释 3 个以上核心组件 | memory、tools、loop、eval、ops |
| 关系复杂 | 组件间存在流程、依赖、层级、对照任一关系 | 输入到输出的系统链路 |
| 有反馈回路 | 结果会反过来修改前面的配置、策略或数据 | eval 结果回写 prompt / retrieval |
| 读者需要总览 | 单页术语只能看懂局部，看不懂整体架构 | agent harness、LLM Ops、RAG pipeline |

执行与归档约束：
- **无论是否触发，都必须在 `note.md` 的 `# 视觉与制作` 下写明 `## infographic_check`**，包含 `triggered`、`reason`；触发时补齐 `SUBJECT`、`NUMBER`（3–7 个主要科学形式）、`CONTENT CATEGORIES`（互斥同层级）、`RELATIONSHIP`。未触发须说明为何普通卡片足够，不要为了显得高级硬启用。
- 有风格参考图时只提取材质、线条、色彩和图解气质，**禁止复刻参考图的对象、图标或布局**。
- 先生成**无可读正文的横向母图**，再裁切或嵌入 3:4 卡片并用 HTML/CSS 叠加确认过的中文。

---

## 六、红线与完成判据

- **真实性与出处**：转载/提炼他人演讲或仓库内容必须在卡片收尾页和正文标明出处与原链接；卡片上的举例与用法必须真实，不编造“亲测”。
- **完成判据**：
  1. `note.md` 的 `# 视觉与制作` 包含 `theme` 选择理由与 `## infographic_check` 记录。
  2. 全套 `P1-*.png … Pn-*.png` 已落盘 `posts/<slug>/cards/`，`qa.json` 显示 `failed == 0`（全部 1080×1440、无溢出、无角标重叠），且卡片中零 `丹青` 字样（写作者真实账号署名，例如 `寻 e-acc.ai`）。
  3. 已通过 `contact_sheet.png` 整体复核断行、留白与顺序；涉及品牌/产品/人物新闻的 P1 已通过 `P1-*-title-off.png` 去标题识别测试。

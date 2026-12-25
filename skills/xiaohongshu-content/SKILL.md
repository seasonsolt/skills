---
name: xiaohongshu-content
description: >-
  做小红书（RED）内容时使用——账号数据诊断、主页四件套与简介/置顶优化、利他选题与非共识拆解、三槽位钩子封装、
  图片笔记卡片原型、演示视频与互动Demo、长文单源编译、确定性预检、建草稿或发布，任意一环都算。
  当用户提到小红书 / 小红书笔记 / 涨粉 / 低转化 / 爆款 / 选题 / 账号诊断 / 图文卡片 / 演示视频 / 互动Demo / 长文 / 主页简介 / 置顶评论，
  建草稿 / 发布 / Chrome，或想把某个话题（一篇播客、一个 Skill/工具、一个技术框架、一篇文章、一个热点消息）做成小红书笔记时，都应主动使用——
  即使只说"帮我发个小红书""我小红书数据不好"而没点名要走完整流程。
---

# 丹青 v2 · 小红书「他媒体」利他转化与多模态创作全流程

一条经过实证迭代的工程化创作链路：**S0 诊断定位 → S1 利他价值与非共识拆解 → S2 三模态形态路由 → S3 双引擎文案与三槽位钩子 → S4 确定性预检门禁 → S5 多模态快速原型与视觉质检 → S6 平台入稿 → S7 发布、置顶与复盘闭环**。

核心铁律：
1. **先价值与利他，后选形态与排版**：先证明读者能带走什么真实交付物（过「他媒体」与双冲动门禁），再决定做成图片笔记、演示视频/互动 Demo 还是长文。
2. **数据与一手源说话，代码门禁兜底**：关键数字走 `混合检索路由` 且 `2 个独立来源`（含 ≥1 个一手来源）；定稿必须过确定性预检 `scripts/note_lint.py`，不靠主观印象放行。
3. **合规与真实高于流量**：严守境外软件/跨区红线，**严禁任何关注/私信诱导及拼音规避（如 `先关注` / `guan zhu` / `关柱`）**，且**严禁在小红书可发布文案、卡片与置顶评论中放置原始外链（`http(s)://`/`www.`/`github.com`）或导流去 GitHub/Gitee 搜索下载（如 `GitHub 搜…`、`某Hub搜`）**；Skill 交付物默认优先通过小红书原生 **`RED Skill` 组件挂载**（`#REDSkill`）实现站内闭环直取。

## 路径解析与协同依赖

先确定当前 `SKILL.md` 所在目录作为 `<skill-root>`；文中所有 `scripts/...`、`assets/...`、`examples/...` 与 `references/...` 均从 `<skill-root>` 解析（例如 `python3 "<skill-root>/scripts/note_lint.py" ...`），不假设当前工作目录（CWD）位于本 skill 目录。
同发行包中的协同技能位于同级目录：去 AI 味精修使用 [`../humanizer-zh/SKILL.md`](../humanizer-zh/SKILL.md)（若单独复制本 skill，请一并复制 `humanizer-zh` 或直接按 [`references/去AI味-工具与提示词.md`](references/去AI味-工具与提示词.md) 执行）；演示视频与互动 Demo 动效编排联动 [`../rn-motion-director/SKILL.md`](../rn-motion-director/SKILL.md)（未一并安装时可直接按 [`references/video-demo.md`](references/video-demo.md) 内置门禁执行）。

---

## 全流程阶段索引（S0 → S7）

用户可从任意阶段切入；每阶段对应的唯一参考文件、自动化脚本与人类确认点如下：

| 阶段 | 核心目标 | 参考文档（14 份全索引） | 自动化工具 | 人工确认点 |
|---|---|---|---|---|
| **S0 诊断定位** | 定位漏斗/主页卡点，锁定账号赛道与主页四件套 | [`references/diagnose.md`](references/diagnose.md)、[`references/positioning.md`](references/positioning.md) | `scripts/note_lint.py --audit-posts` | 后台登录；手机 App 粘贴简介 |
| **S1 利他选题** | 合规+寿命筛查、双冲动门禁、7层漏斗、对标拆解、双源核验 | [`references/altruism-funnel.md`](references/altruism-funnel.md)、[`references/non-consensus.md`](references/non-consensus.md)、[`references/接话空间.md`](references/接话空间.md) | Tavily / WebSearch / 浏览器 MCP | 确认现成交付物（`ready: true/false`） |
| **S2 三模态路由** | 基于 S1 交付物选定最优内容形态 | 本文件「S2 三模态路由」 | — | 若未指定形态，1 轮确认 |
| **S3 文案与钩子** | 双标题引擎、三槽位钩子封装、三档声线 + 针对性去 AI 味 | [`references/copywriting.md`](references/copywriting.md)、[`references/hook-packaging.md`](references/hook-packaging.md)、[`references/接话空间.md`](references/接话空间.md)、[`references/去AI味-工具与提示词.md`](references/去AI味-工具与提示词.md) | `humanizer-zh`（按声线精修） | 审定事实、立场与三槽位 |
| **S4 确定性门禁** | 硬阻断 schema、字数、合规、反诱导、未就绪承诺、AI 水词 | 本文件「S4」与本目录 [`AGENTS.md`](AGENTS.md) | **`scripts/note_lint.py`**（必须 exit 0） | 修复全部 `E_*` 阻塞项 |
| **S5 快速原型质检** | 按三模态出成品/原型与自动化视觉质检 | [`references/image-cards.md`](references/image-cards.md)、[`references/infographic-diagram-prompt.md`](references/infographic-diagram-prompt.md)、[`references/video-demo.md`](references/video-demo.md)、[`references/long-article.md`](references/long-article.md) | `build_cards.py` v2、`build_article.py`、`rn-motion-director` | 联审 `contact_sheet.png` 与文案；付费 AI 底图前简短确认 |
| **S6 平台入稿** | 浏览器预检、按形态入稿并存草稿、输出置顶评论 | [`references/draft.md`](references/draft.md)、[`references/long-article.md`](references/long-article.md)、[`references/video-demo.md`](references/video-demo.md) | 浏览器 MCP + `chunks.json` | 若 `file_upload` 被拒则手动拖图 |
| **S7 发布与复盘** | 核验发布、立刻置顶评论、48h 互动、回填指标闭环 | [`references/publish.md`](references/publish.md) | `scripts/note_lint.py --audit-posts` | 用户点最终发布并置顶评论 |

---

## 入口路由：什么时候走哪几步

先判断用户卡在哪，只执行真正需要的阶段：

- **"数据不好 / 低转化 / 涨粉慢 / 盘点历史笔记"** → 从 **S0** 开始（先跑 `note_lint.py --audit-posts posts/`，再拉后台算漏斗与主页转粉率）。
- **"改简介 / 主页没人关注 / 置顶怎么选 / 定位"** → **S0**（读 `references/positioning.md`，先定 `产品服务号` vs `博主号` 赛道）。
- **"找选题 / 拆爆款标题 / 这个话题能做吗"** → **S1**（先过合规、时间词删除测试与双冲动门禁，再做非共识双源核验与标题痛点拆解）。
- **"把这个工具/Skill/文章/播客/热点做成小红书"** → 从 **S1** 起步（先确认利他交付物与证据），再过 **S2 三模态路由**，直推 **S3 → S4 → S5**；若要求建草稿/发布，继续 **S6 → S7**。
- **"做图 / 渲染卡片 / 看版面"** → 确保已过 S4 预检后进 **S5**（用 `build_cards.py --spec` 快速出 CSS 原型 + `qa.json` + `contact_sheet.png`）。
- **"做演示视频 / 互动 Demo / 参加 #TECHIRL"** → **S2 锁定 `演示视频与互动Demo`**，进 **S3 → S4 → S5**（衔接 `rn-motion-director` 与 `references/video-demo.md`）。
- **"建草稿 / 发布 / 用 Chrome"** → 先确保 `note.md` 已过 `scripts/note_lint.py` 且对应模态素材已就绪，再做浏览器预检与入稿（**S6 → S7**）。

---

## 归档与私有打法优先原则

1. **每次开工先检查 `posts/PLAYBOOK.md`（若存在）**：里面记录该账号已实测验证的流量结构、双引擎样板与硬规则，优先级高于通用直觉。
2. **统一归档路径**：所有创作均按 `examples/note.template.md`（v2 Schema）归档到 `posts/<YYYY-MM-DD>-<slug>/note.md`：
   - `图片笔记`：卡片 JSON spec、PNG、`qa.json`、`contact_sheet.png` 放 `cards/`（按 `P1-…` 至 `Pn-…` 命名）。
   - `演示视频与互动Demo`：分镜/Beat Graph、关键帧联系表与成片放 `video/` 或指定动效工程目录。
   - `长文`：证据截图放 `article/assets/`，由 `scripts/build_article.py` 生成的 `article.html`、`semantic.html`、`chunks.json` 放 `article/`。
3. **私密隔离**：`posts/` 与 `.env` 属使用者私人内容，**绝不进任何公开仓库、不外发**。

---

## 阶段执行细则

### S0. 账号诊断与主页转化基建 → `references/diagnose.md` / `references/positioning.md`
- **诊断**：先运行 `python3 scripts/note_lint.py --audit-posts posts/` 检查本地指标回填与结构健康，再用浏览器 MCP 拉取 `creator.xiaohongshu.com` 近 7/30 日总览与单篇数据。重点计算**主页转粉率（净涨粉 ÷ 主页访客）**，对比可复用交付物（Skill / 模板 / 互动 Demo）与过时快讯/梗图的 ROI，并按账号阶段区分节奏（冷启动测试号可短期轻量化 1–2 篇/天；成熟号坚持 ≤1 篇/天）。
- **定位**：开工先锁 Day-1 赛道（`产品服务号` vs `博主号`），补齐**主页四件套 + 3 篇置顶笔记矩阵**（结果背书 / 高收藏硬核实操 / 转化承接），用 Prompt #4 生成 60–110 字三行简介。⚠️ 简介只能在**手机 App** 修改，输出可直接粘贴的纯文本。
- **完成判据**：一句数据归因结论 + 2–3 个可执行动作；或 60–110 字合规三行简介 + 3 篇置顶位清单。

### S1. 利他价值与非共识拆解（默认创作起点） → `references/altruism-funnel.md` / `references/non-consensus.md`
在选形态之前，必须依次过完 4 道价值门禁：
1. **合规与资产寿命**：过合规红线，再跑「时间词删除测试」——删掉"刚刚/昨天/新发布"就失效的 48h 速朽新闻不做重投入；要借节点必须走「节点 + 旧爆款翻新」挂钩长期交付物。
2. **「他媒体」双冲动与交付物盘点**：明确触发 **「想要」** 或 **「想做」**（或双重），诚实登记 `deliverable`（`type`、`ready: true/false`、`summary`）；没做出来的绝不虚构承诺。
3. **3 阶 7 层漏斗与官方活动扫描**：从 `L1_审美` 到 `L7_合规涨粉或追更钩子` 选配 2–5 层，优先评估平台原生 **`RED Skill` 组件挂载**（`#REDSkill`，Skill 交付物首选站内入口）与 **`小红书小工具`**，并扫描 `#TECHIRL #Demo @科技薯`、季节节点，对对标/草拟标题运行 Prompt #2 完成 `## 正文兑现审计`。
4. **非共识与双源核验**：按 `references/non-consensus.md` 的 **`混合检索路由`**（Tavily / Codex-WebSearch / 浏览器自动回退）挖真实争议与一手数据；**每个关键数字至少 `2 个独立来源` 且含至少 1 个一手来源**，不拿检索器 AI 摘要当最终出处，反共识观点挂权威背书（研究 + 专家 + 热帖）。
- **完成判据**：`note.md` 的 `# 选题与利他体检`（`## 非共识与双源依据` + `## 正文兑现审计`）与核心 YAML 字段（`deliverable`、`dual_impulse`、`funnel_layers`、`source`）已落盘。

### S2. 三模态形态路由（先价值，后形态）
基于 S1 的交付物性质，向用户推荐最匹配的一种形态并一键确认（用户开场已指定形态则直接采用，不重复提问；不再把所有内容默认成图片卡片）：

1. **`图片笔记`**：以 3:4 carousel 卡片为主体（通常 5–10 张，按信息密度拆分），适合 Skill/提示词抄作业、框架拆解、清单与避坑对照。
2. **`演示视频与互动Demo`**：15–60s 竖屏或横屏演示视频，适合可交互 WebApp、软件/工具实演、前后动态对比、或参与 `#TECHIRL #Demo @科技薯` 与 `小红书小工具` 展示；动效编排交给 `rn-motion-director`（详见 `references/video-demo.md`）。
3. **`长文`**：1500–3000 字结构化深度文章，适合严肃叙事、公司/行业一手复盘与长周期观点沉淀；在小红书「写长文」编辑器通过单源编译脚本分块入稿（详见 `references/long-article.md`）。

### S3. 双引擎文案与三槽位钩子封装 → `references/copywriting.md` / `references/hook-packaging.md` / `references/接话空间.md` / `references/去AI味-工具与提示词.md`
- **双标题引擎**（标题 ≤20 字）：
  - 推荐流破圈：`惊艳度 ÷ 获得门槛`（压低读者复现门槛，**严禁伪造"文科生/零基础"虚假作者身份**）。
  - 搜索流高转化：`精确产品词 + 专业颗粒度`（主动筛选高意图受众）。
- **三槽位联动交付**（写入 `# 三槽位钩子封装`）：
  1. `## 标题与开头`（前两行 = 信息流摘要，立即兑现痛点与交付物）
  2. `## 正文结尾钩子`（合乎声线的软/硬钩子 + 至少 1 处过"非本领域一句话能接"护栏的 `接话空间`）
  3. `## 评论区置顶文案`（发布后立刻置顶的合规纯文本：透明给到提示词、笔记下方 **`RED Skill` 原生组件** / **`小红书小工具`** 直取指引与低门槛追问；**严禁 `先关注`/`guan zhu`/`关柱` 诱导，也严禁贴原始 URL 或导流去 GitHub/Gitee 搜索下载**）
- **三档声线 + 针对性 `humanizer-zh` 精修**（写入 `voice_profile`）：
  - **`实操利他体`**（图片笔记 / 视频 Demo 常用）：口语自然、短段落，行首可选轻量 emoji（单行 ≤1，正文总计 ≤8），`——` ≤3。
  - **`同行洞察体`**（冷静拆解）：**0 emoji、0 感叹号**，`——` ≤1，先承认再转折，条件句收尾，不求关注。
  - **`严肃叙事体`**（长文）：**0 emoji**（硬拦截），一手信源与具象案例驱动，保留反方视角，`——` ≤4。
  - **去 AI 味方式**：结合选定声线调用 `humanizer-zh` 做针对性精修，清掉 24 项 AI 痕迹与中文套话（如 `综上所述`、`赋能`、`底层逻辑`、频繁 `**小标题**：` 列表腔），**不改事实、数字、出处，不编造亲测经历**；客观质量交由 S4 `note_lint.py` 机械把关，不再依赖主观 `≥40/50` 自我打分。
- **字数硬线**：`图片笔记` 与 `演示视频与互动Demo` 的 `# 正文` + 末尾 `#标签` 总计 **≤ 1000 字**（规划 ≤ 950 字留余量）；`长文` 须附 80–200 字纯文本 `# 发布说明`（0 emoji）。

### S4. 确定性预检门禁（强制，零豁免）
进入 S5 渲染/制作或 S6 浏览器入稿前，**必须**对目标 `note.md` 运行：

```bash
python3 scripts/note_lint.py posts/<slug>/note.md
# 推荐追求零告警：
python3 scripts/note_lint.py posts/<slug>/note.md --strict
```

- **退出码必须为 `0`** 才可继续；任何 `E_*` 错误（schema 缺漏或枚举错误、标题 >20、图文正文+标签 >1000、境外/翻墙词、诱导关注/`guan zhu`/`关柱`、**站外外链与 GitHub/Gitee/某Hub 导流（`E_COMPLIANCE_OFFPLATFORM`）**、卡面出现 `丹青`、残留 `[[check]]`/`TODO`/`TBD`、`deliverable.ready: false` 却承诺即领、`严肃叙事体` 含 emoji）一律硬阻塞，先修再跑。
- 告警（`W_*`：AI 水词、标点超标、近字数上限、标签数量异常等）应逐项审阅并清理后再往下推。

### S5. 多模态快速原型与视觉质检（快速原型门禁）
根据 S2 确认的模态分流执行，防止停在半成品文字稿：

- **模态 A · `图片笔记`** → `references/image-cards.md` + `references/infographic-diagram-prompt.md`
  - **infographic 触发预检**：涉及复杂系统/机制/框架时，在 `# 视觉与制作` 记录 `## infographic_check`（触发则预留 1 张横向无字母信息图并填好变量表；不触发写一句原因）。
  - **快速原型门禁**（取代旧版"逐字锁死文案再出图"）：直接生成 `cards/cards.json` 并调用 `python3 assets/card-template/build_cards.py --spec cards/cards.json --out cards --title-off` 渲染 1080×1440 CSS 原型、`qa.json`（自动检测溢出与角标遮挡）与 `contact_sheet.png` 总览表，让用户把**文案和视觉版面放在一起一次性审改**。
  - **AI 图像模型确认点**：P1 封面需要高冲击视觉底图或复杂无字母图时，**在调用付费/高耗时图像生成模型之前**向用户简短确认构图与主体方向，再把生成的底图接入 `build_cards.py` 的 `bg_image` 叠中文标题；品牌/产品/人物封面须通过 `--title-off`「去标题识别测试」。
  - **署名铁律**：卡面角标/页脚使用账号自身标识，**严禁出现 `丹青` / `danqing`**。
- **模态 B · `演示视频与互动Demo`** → `references/video-demo.md`（联动同级协同技能 [`../rn-motion-director/SKILL.md`](../rn-motion-director/SKILL.md)；若单独安装未配该目录，按 `references/video-demo.md` 内置门禁执行）
  - 先按 `rn-motion-director`（或 `references/video-demo.md` 内置门禁）产出 Motion Thesis、Beat Graph 与 Anti-PPT 检查（禁止把图文硬做成 PPT 翻页视频）；套用 `#TECHIRL #Demo` 三拍结构（做了什么 → 演示怎么用 → 想听什么反馈）。
  - 录屏必做隐私脱敏（密钥/账号/通知弹窗），合成控制响度 `-14 LUFS`，交付关键帧联系表与成片。
- **模态 C · `长文`** → `references/long-article.md`
  - 禁止手工另写一份与 `note.md` 脱节的 HTML；运行单源编译：
    ```bash
    python3 scripts/build_article.py posts/<slug>/note.md
    ```
  - 自动输出 `article/article.html`（本地预览）、`article/semantic.html`（纯净 ProseMirror 安全标签，零 `style=`/`class=`/`<table>`/`<img>`）与 `article/chunks.json`（含顺序图文入稿步骤与素材存在性核验）。不额外生成一套 P1→Pn 卡片脚本，除非用户另要。

### S6. 平台入稿与草稿构建 → `references/draft.md` / `references/long-article.md` / `references/video-demo.md`
- **前置门禁**：先确认 `note_lint.py` 已通过且该模态成品（卡片 PNG / 视频 MP4 / 长文 `chunks.json` 与证据图）已落盘，再动浏览器。
- **浏览器预检**：用户显式要求 Chrome / 浏览器 / 现有登录态时，先做对应浏览器能力预检；不可用时直接报告具体阻塞点（未登录、扩展未启用、profile 不对等），**绝不静默切换后端**。
- **按模态入稿**：
  - `图片笔记`：`creator.xiaohongshu.com/publish/publish?target=image`，上传 P1→Pn，填标题、正文+标签（Skill 交付物须先上传小红书 `RED Skill` 并在编辑页挂载原生组件、配 `#REDSkill`），点「暂存离开」。
  - `演示视频与互动Demo`：视频上传入口，上传成片与精选封面，挂载 **`RED Skill`** 组件 / **`小红书小工具`** 或活动标签（如有），填标题、正文+标签并暂存。
  - `长文`：「发布笔记 → 写长文 → 新的创作」，严格按 `chunks.json` 分块写入语义 HTML 并逐张插图、一键排版与填写 `# 发布说明`。
- **诚实回退**：浏览器 `file_upload` 受安全白名单拦截时，如实标记"草稿未完成"并给用户最短手动拖图清单，**绝不绕过安全边界**。
- **同步交付**：把已通过预检的 **`## 评论区置顶文案`** 单独附在回复末尾，方便用户发布后一键复制置顶。

### S7. 发布、置顶承接与复盘闭环 → `references/publish.md`
- 核对预览（图片顺序 / 视频音画与封面 / 长文排版与插图）后由用户确认发布；**仅以成功页、笔记管理记录或已发布链接作为发布完成证据**。
- **发布后黄金动作**：
  1. **立刻发出并置顶 `评论区置顶文案`**（合规透明，无任何诱导词）。
  2. **48 小时内回复全部有效评论**，激活算法二次推流并把高频提问回收进下一轮 S1 选题池。
  3. **回填复盘**：把 `status: published`、`published_at`、`cover_click_rate` 与 `metrics` 回填进 `note.md`，定期执行 `python3 scripts/note_lint.py --audit-posts posts/` 闭环迭代。

---

## 贯穿全程的最高红线

1. **合规优先（境外与跨区禁区）**：小红书明令禁止展示/交易境外软件与网站、提供境外账号、教翻墙/下载境外软件、跨区礼品卡充值教程。同题材只讲公开机制、工作流与选型，绝不教如何获取境外账号或翻墙。
2. **反诱导、反拼音规避与反站外导流红线**：严禁任何形式的强制关注、互动诱导与站外导流——包括但不限于 **`先关注`、`先 guan zhu`、`关柱`、`关主`、`gz`、`关注后才发`、`评论区扣1私信领`、`加微/vx/wx`、`互关`**，以及在小红书公开文案、卡片画面与置顶评论中放置原始外链（`http(s)://`、`www.`、`github.com/...`、`gitee.com/...`）或引导去站外代码托管平台搜索下载（`GitHub 搜…`、`去 GitHub 下载`、`某Hub搜`）。Skill 交付物统一优先上传并挂载平台原生 **`RED Skill` 组件（`#REDSkill`）**站内闭环直取；互动工具走「小红书小工具」；其余内容用正文/置顶透明直给纯文本或具象下期预告承接。GitHub 仅作为代码真源与非小红书渠道分发，不写进小红书发布区。
3. **真实性与反虚构**：
   - 文案里的"亲测/我的用法/真实数据"必须为真；不伪造"文科生/零基础"虚假人设；
   - `deliverable.ready: false` 时严禁承诺立即领取；
   - 转载或参考海外内容必须标明原始出处，并补上本地实测或二次整合，绝不洗稿装原创；
   - 商用变现（付费小工具/店铺/课程）严禁使用受版权保护的商业 IP。
4. **确定性门禁不可跳过**：任何待发布 `note.md` 必须通过 `python3 scripts/note_lint.py`（exit 0）；去 AI 味精修期间严禁改动事实、数字与出处。
5. **不绕安全边界**：`file_upload` 传不了就诚实交回用户手动上传，绝不把文件塞进扩展目录或篡改工具校验。
6. **已发布笔记慎改**：修改已发布笔记会触发重新审核并带来限流风险；非必要不改，要改只做最小增量微调。

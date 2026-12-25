# AGENTS.md — 丹青 v2 · 小红书 AI 写作与多模态工程操作系统

本 skill 把小红书「从账号诊断、利他选题、多模态制作到确定性预检与发布复盘」的方法论固化成一套可复用的创作规范与纯标准库工程工具链。
**任何 AI 写作/编码 agent（Claude Code、Codex、Antigravity、Cursor、Windsurf…）使用本 skill 做小红书创作或维护本目录工具链时，都应遵循本文件。**

---

## 一、入口与核心链路（S0 → S7）

- **核心编排 skill**：[`SKILL.md`](SKILL.md) + 同目录 14 份 `references/*.md`（所有 `scripts/...`、`assets/...`、`examples/...` 路径均从本目录 `<skill-root>` 解析，不假设用户 CWD 位于本目录）
- **协同 skill**：同发行包同级目录的 [`../humanizer-zh/SKILL.md`](../humanizer-zh/SKILL.md)（去 AI 味精修，vendored MIT；单独复制本 skill 时建议一并复制，或直接按 [`references/去AI味-工具与提示词.md`](references/去AI味-工具与提示词.md) 精修）与 [`../rn-motion-director/SKILL.md`](../rn-motion-director/SKILL.md)（动效导演元技能，供演示视频与互动 Demo 使用；未一并安装时可直接按 [`references/video-demo.md`](references/video-demo.md) 内置门禁执行）
- **术语定义**：[`CONTEXT.md`](CONTEXT.md)；**标准归档模板**：[`examples/note.template.md`](examples/note.template.md) 与黄金样例 [`examples/note.v2-sample.md`](examples/note.v2-sample.md)

**做任何小红书任务，先读 `SKILL.md`，按 S0 → S7 链路推进（可按需切入任意阶段）：**

**S0 诊断定位 → S1 利他价值与非共识拆解 → S2 三模态路由 → S3 双引擎文案与三槽位钩子 → S4 确定性预检 → S5 快速原型与质检 → S6 入稿 → S7 发布、置顶与复盘**

- **先价值，后形态**：创作任务默认从 **S1** 开始（合规 + 时间词删除测试 + `想要/想做` 双冲动门禁 + 现成交付物盘点 + 双源核验），再进入 **S2 三模态路由**：**`图片笔记`** / **`演示视频与互动Demo`** / **`长文`**。
- **私有打法优先**：若用户工作区存在 `posts/PLAYBOOK.md`，每次开工先读它，优先级高于通用直觉。

---

## 二、🔴 强制质量门禁：三档声线精修 + `scripts/note_lint.py`

丹青 v2 用**「声线定向精修 + 确定性代码门禁」**取代旧版无差别自评打分，任何要发布的 `note.md` 在进入 S5 视觉渲染或 S6 入稿前**必须同时完成两步**：

1. **按 `voice_profile` 针对性过一遍 `humanizer-zh`**：
   - 在 `实操利他体` / `同行洞察体` / `严肃叙事体` 三档声线中选定其一，按 [`references/copywriting.md`](references/copywriting.md) 与 [`references/去AI味-工具与提示词.md`](references/去AI味-工具与提示词.md) 清除 AI 套话与结构腔（Claude Code 可用 `/humanizer-zh`，其它 agent 读同一发行包内的 [`../humanizer-zh/SKILL.md`](../humanizer-zh/SKILL.md) 执行）。
   - 精修红线：**事实、数字、出处一律不许改，不许编造第一人称"亲测"经历或虚假身份**。
2. **必跑确定性预检门禁（退出码必须为 `0`）**：
   ```bash
   python3 scripts/note_lint.py posts/<slug>/note.md
   # 严格模式（警告也视为失败）：
   python3 scripts/note_lint.py posts/<slug>/note.md --strict
   ```
   硬拦截范围：v2 schema 字段与枚举、标题 ≤20 字、图文/视频正文+标签 ≤1000 字（长文 `# 发布说明` ≤200 字）、三槽位齐全、境外账号/翻墙/跨区红线、**反诱导关注及拼音规避（禁 `先关注` / `guan zhu` / `关柱` / `私信领` / `互关`）**、**反站外导流与外链（`E_COMPLIANCE_OFFPLATFORM`：发布区禁原始 URL 及 `GitHub 搜…` / `去 GitHub` / `某Hub搜`，Skill 类走站内原生 `RED Skill` 组件）**、卡面禁出现 `丹青`、无 `[[check]]`/`TODO`/`TBD` 占位、`deliverable.ready: false` 禁承诺即领、`严肃叙事体` 零 emoji、以及 AI 水词/标点告警。

---

## 三、本地确定性工具链（100% Python 3 标准库，零 pip 依赖）

| 工具 | 用途 | 常用命令 |
|---|---|---|
| `scripts/note_lint.py` | S4 预检门禁 & S0/S7 全量归档体检 | `python3 scripts/note_lint.py <note.md> [--strict] [--json]`<br>`python3 scripts/note_lint.py --audit-posts posts/ [--json]` |
| `assets/card-template/build_cards.py` | S5 图片笔记快速原型渲染（支持 `--spec` JSON、`editorial` 等 6+1 主题、`--title-off` 去标题测试、自动 DOM 溢出 `qa.json` 与 `contact_sheet.png`） | `python3 assets/card-template/build_cards.py --spec cards.json --out cards --title-off` |
| `scripts/build_article.py` | S5 长文单源编译器（`note.md` → `article.html` + 纯净 ProseMirror `semantic.html` + 分块入稿 `chunks.json`） | `python3 scripts/build_article.py posts/<slug>/note.md [--preview-png]` |

---

## 四、环境依赖与无浏览器 Agent 分工

| 阶段 | 工具依赖 | 无浏览器 agent 能否独立完成 |
|---|---|---|
| **S0 诊断 / S6 入稿 / S7 发布** | 浏览器自动化（登录 `creator.xiaohongshu.com`）；S0 本地归档体检仅需 `note_lint.py` | 本地体检与文案 ✅；创作者后台读写需浏览器 MCP 或交回用户 |
| **S1 利他选题与双源核验** | 混合联网检索（Tavily 可选 + WebSearch/浏览器自动回退） | ✅ 有联网即可（2 个独立来源含 ≥1 一手来源） |
| **S2 路由 / S3 文案与三槽位 / S4 预检** | 纯文本 + Python 3（`scripts/note_lint.py`） | ✅ 完全独立完成 |
| **S5 多模态制作** | 图片笔记：`build_cards.py` v2 + 本地 Chrome（快速原型纯本地）；付费 AI 底图需原生图像模型。长文：`build_article.py` 纯本地。视频 Demo：`rn-motion-director` + Remotion/ffmpeg | ✅ 图片原型与长文编译纯本地；缺少图像/视频渲染器时明确说明，不假装完成 |

**没有浏览器工具时**：高质量完成 S1 → S5（含 `note_lint.py` 通过、卡片原型/长文编译包、可直接复制的置顶评论），把 S0 后台拉数与 S6/S7 明确交回用户，绝不伪造已入稿/已发布。

---

## 五、不可突破的红线（与 `SKILL.md` 一致）

- **合规红线 1（境外与跨区）**：不做境外软件订阅/跨区礼品卡/境外账号获取/翻墙教程（小红书明令禁止，会直接下架或处罚）。
- **合规红线 2（反诱导关注与反站外导流）**：严禁 `先关注`、`先 guan zhu`、`关柱`、`关主`、`gz`、`关注后才发`、`评论区扣1私信领`、`加微/vx/wx`、`互关必回`；同时**严禁在小红书可发布文案、卡片与置顶评论中放置原始外链（`http(s)://`、`www.`、`github.com/...`、`gitee.com/...`）或引导去 GitHub/Gitee 搜索下载（`GitHub 搜…`、`去 GitHub 克隆`、`某Hub搜`）**。Skill 类交付物优先上传并挂载小红书原生 **`RED Skill` 组件（`#REDSkill`）**站内闭环直取，互动工具走「小红书小工具」，其余内容用正文/置顶透明直给纯文本或具象下期预告替代；GitHub 仅作为代码真源与非小红书渠道分发。
- **真实性与反虚构**：亲测/数据必须真实；不伪造"文科生/零基础"虚假人设；`deliverable.ready: false` 严禁承诺立即领取；转载或参考海外内容必标出处并补本地实测；商用变现不用受版权保护的商业 IP。
- **隐私与公开边界**：账号信息走 `.env`（永不入库、永不硬编码）；`posts/` 为私人归档，**绝不进任何公开仓库、不外发**，改写前先读别乱删。
- **卡面署名**：卡片角标与页脚绝不出现 `丹青` / `danqing`。

---

## 六、提交约定与公开协作

- 默认在分支上改；`.env` 永不提交，`posts/` 绝不进任何公开仓库；commit 说明用中文、讲清价值。
- `../humanizer-zh/` 为 vendored（op7418/Humanizer-zh，MIT），保留其 LICENSE 与出处。
- 本目录是 **[seasonsolt/skills](https://github.com/seasonsolt/skills)** 中可直接安装、测试与贡献的公开发行源码，自包含 `SKILL.md`、14 份 `references/`、`scripts/`（`note_lint.py`、`build_article.py`）、`assets/card-template/`、`examples/`、`tests/`、`AGENTS.md` 与 `CONTEXT.md`；提交改进时请保持各目录及 `../humanizer-zh/`、`../rn-motion-director/` 的相对路径自洽，`posts/`、`.env`、`assets/card-themes/` 等私人或大体积资产永不外发。

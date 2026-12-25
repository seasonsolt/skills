# 小红书长文：单源编译、ProseMirror 入稿到发布（S5 / S6 · 模态 C）

## 一、适用场景与风格铁律

长文适合严肃叙事、公司故事、事件复盘和需要完整证据链的深度分析。目标是在小红书原生「写长文」编辑器中得到可阅读、可重排的图文长文，**绝不是把文章截成一张超长图片上传**。

- **声线绑定**：长文默认锁定 `voice_profile: 严肃叙事体`（`format: 长文`、`cards: 0`），**正文与发布说明严格 0 emoji**（`scripts/note_lint.py` 以 `E_VOICE_EMOJI` 硬拦截）。
- **双源核验与证据分层**：事实、日期、金额与出处必须双源核验含一手来源；AI 生成插图只用来表达概念，**事实证据必须使用实时截图并在图注中写明来源与截取日期**。

---

## 二、单一真源编译链路（`scripts/build_article.py`）

> **v2 核心升级**：**`posts/<日期>-<slug>/note.md` 是唯一真源**，彻底消除旧版手动双写 `note.md` 与 `article/article.html` 造成的内容漂移。所有 HTML 与分块入稿数据一律由零依赖编译器 `scripts/build_article.py` 自动生成。

### 1. 正文写作规范（`note.md`）

- `# 正文` 建议 **1500–3000 字** Markdown：导语 → 4–6 个 `##` 二级标题 → `>` 关键引用/数据 → 列表与实证展开 → 结论与接话问题 → 资料与口径说明。标题仍严格 **≤ 20 字**。
- 编译器支持的 Markdown 语法：
  - `## 二级标题` → `<h2>`（`###` 自动降级为 `<p><strong>...</strong></p>` 以保 ProseMirror 安全）
  - `> 引用` → `<blockquote><p>...</p></blockquote>`
  - `- ` / `* ` 与 `1. ` → `<ul>` / `<ol>`
  - `**强调**` → `<strong>`（自动转义特殊 HTML 字符，清理 `---` 分隔线）
  - **配图分块标记**（编译器会在此处自动切分 ProseMirror 入稿块）：
    - `【配图1：cover.jpg — 图注与来源日期】` 或 `【配图1：assets/cover.jpg】`
    - 标准 Markdown 图片语法：`!` 后接 `[图注与来源日期]` 与 `(assets/fig2.png)`
- `# 发布说明`：**80–200 字**纯文本摘要（0 emoji），只写核心冲突、关键发现与读者能得到什么，不复述全文。
- `# 视觉与制作`：列出 `article/assets/` 全部插图与实时截图的来源清单、版权/实拍说明与截取日期。

### 2. 先过 S4 预检，再跑单源编译

```bash
# 1) S4 确定性门禁（必须退出码 0）
python3 scripts/note_lint.py posts/<日期>-<slug>/note.md

# 2) S5 单源编译（默认输出到 posts/<日期>-<slug>/article/）
python3 scripts/build_article.py posts/<日期>-<slug>/note.md \
  [--out-dir posts/<日期>-<slug>/article] \
  [--preview-png] \
  [--allow-missing-assets]
```

**素材完整性保护**：若正文中引用的图片在 `article/assets/` 中缺失，编译器默认返回退出码 **`1`** 报错；仅在做纯文案早期排版预览时才允许显式加 `--allow-missing-assets`。

### 3. 自动生成的交付物（`posts/<日期>-<slug>/article/`）

| 文件 | 用途 | 注意事项 |
|---|---|---|
| `article.html` | 带排版样式的本地完整视觉预览页 | 自动编译生成，**不要手改**；改内容永远改 `note.md` 后重编 |
| `semantic.html` | 纯净 ProseMirror 语义片段 | **仅含** `p`、`h2`、`blockquote`、`ul`、`ol`、`li`、`strong`、`br` 与 `<!-- IMAGE: ... -->` 注释；**零** `<style>`、`<script>`、`<table>`、`<img>`、`class=`、`style=` |
| `chunks.json` | 按图文交错切分好的有序步骤数组 | 含 `title`、`publish_note`、`tags`、`missing_assets` 与 `steps[]`（`html_chunk` 与 `upload_image` 交替），**直接驱动 S6 编辑器分块入稿** |
| `article-preview.png` | 可选（`--preview-png` 生成）本地视觉审阅图 | **严禁**把整张长预览图当作文章图片上传 |

---

## 三、ProseMirror 编辑器分块入稿（保留全部实战排坑）

1. 进入创作者平台 **「发布笔记 → 写长文 → 新的创作」**。编辑器底层为 ProseMirror / Tiptap 的 `contenteditable`，不会保留任意 CSS，也不会随 HTML 上传本地图片路径或 data URL。
2. 单独填入 `chunks.json` 中的 `title`。
3. **严格按 `chunks.json` 的 `steps` 顺序分块入稿**（不要事后往已粘贴完的全文中间硬插图片）：
   - 遇到 **`type == "html_chunk"`**：通过剪贴板**同时写入 `text/html`（`step.html`）和 `text/plain`（`step.plain`）**，再粘贴到正文区——这样才能稳定保留 `h2`、引用与列表结构。
   - 遇到 **`type == "upload_image"`**：在当前文末的**普通空段落**上传 `step.abs_path`。
4. **🔴 图片按钮禁用陷阱**：在 `h2` 标题、引用块（`blockquote`）或有序/无序列表中，编辑器的图片上传按钮常处于禁用状态。遇到禁用，先把光标切到新的**普通空段落**，关闭激活的 H2 / 列表 / 引用格式，再点图片按钮。
5. **文件选择与安全边界**：自动上传时先等待 `filechooser`，再点击图片按钮并传入 `step.abs_path`。若当前浏览器安全策略拒绝本地路径，**立刻停下并诚实交回用户按 `chunks.json` 步骤手动拖入，绝不绕过安全校验**。
6. **逐图核验**：每张图上传后，必须实查编辑器内的**图片总数、前后衔接正文以及自动保存时间戳**，不要仅凭工具返回成功就默认落点正确。
7. 若极端情况下只能一次性粘贴 `semantic.html`，不要指望“点击 `【配图1】` 占位段落”能精准定位光标（在部分 ProseMirror 实例里极不可靠）；优先清空并按 `chunks.json` 分块重建，或把图片放在相邻章节末尾并如实核对。

---

## 四、一键排版与发布页检查

正文与全部插图核对无误后，点 **「一键排版」**（平台据此生成可滑动长文页，属小红书原生重排，不等同保留本地 CSS）：

1. 严肃商业 / 科技长文优先试用「杂志先锋」「理性现代」「黑白极简」类克制模板。
2. 逐页检查：总页数、封面标题断行、章节是否被拦腰折断、图片与图注是否错位、文末资料说明是否完整。**切换模板常会改变页数，每次换模板后必须重新逐页检查**。
3. 平台生成的封面与正文插图是两件事：封面负责点击识别，正文证据截图仍须保留清晰来源与截取日期。

点击 **「下一步」** 进入发布页：
1. 等待所有长文图片渲染完毕，再次核对标题、封面与总页数。
2. 填入 `note.md` 的 `# 发布说明`（`chunks.json` 的 `publish_note`，严格 80–200 字、0 emoji）。
3. 添加 4–6 个相关标签（不蹭无关热门话题、不使用 emoji）。
4. 按事实真实性选择原创声明；依赖外部报道或编译整理时如实标注资料来源，绝不包装成独家或亲历。
5. 点击发布后，**只有出现成功页、跳转笔记管理或列表中出现新笔记，才算发布成功**；停留在编辑页不算成功，需排查报错、验证码或安全校验。

---

## 五、完成判据

- `note.md` 通过 `scripts/note_lint.py` 且经 `scripts/build_article.py` 干净编译（`missing_assets` 为空）。
- 编辑器中标题、H2、引用、列表与插图全部就位且顺序与 `chunks.json` 一致；正文无占位符、无 emoji、无残留本地路径；实时截图与概念插图来源清晰。
- 一键排版已逐页预览，发布说明（80–200 字）与标签齐全。
- 发布后立刻粘贴并置顶合规的 `## 评论区置顶文案`（详见 [`publish.md`](publish.md)），随后回填 `note.md` 的 `status`、`published_at`、`cover_click_rate` 与 `metrics`。

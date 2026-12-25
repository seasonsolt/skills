# Seasonsolt Skills

一组**可验证、边界清晰、可移植**的 Agent Skills（当前包含 **7 个可安装 skill**），覆盖内容创作、知识工作与软件工程。每个 skill 都把触发条件、工作流、依赖与安全边界写在自身目录里；脚本型能力配备确定性检查或自动化测试，写作训练方法同时保留可复查的对照实验与失败案例。

> **English summary:** A curated collection of 7 verifiable, boundary-aware, portable agent skills across creation, knowledge work, and software engineering (compatible with Codex, Antigravity, Claude Code, and generic `SKILL.md` agents). Chinese is the canonical documentation language; English issues and contributions are welcome.

## 目录

- [为什么是这个仓库](#为什么是这个仓库)
- [Skill 目录](#skill-目录)
- [核心亮点与真实验证证据](#核心亮点与真实验证证据)
- [安装指南](#安装指南)
- [兼容性矩阵](#兼容性矩阵)
- [调用与本地验证](#调用与本地验证)
- [安全、隐私与贡献](#安全隐私与贡献)
- [许可证状态](#许可证状态)

## 为什么是这个仓库

- **可验证**：脚本型 skill 提供可运行测试与确定性门禁（`scripts/check.py` 在 CI 统一执行）；`writing-skill-trainer` 公开完整 A/B 实验、原始结果与失败案例。
- **边界清晰**：涉及授权、隐私、生产代码修改、账号操作或平台合规红线时，skill 明确写清触发/非触发条件、写入范围与停止条件。
- **可移植**：每个 skill 从自身目录解析 `scripts/`、`references/` 和 `assets/`，不依赖维护者机器的私有绝对路径。

## Skill 目录

图例：`First-party` 为维护者原创（其中 `xiaohongshu-content` 与 `rn-motion-director` 由上游创作仓同步公开镜像）；`Vendored` 为保留上游来源与独立许可证的第三方内容。成熟度分为 `Beta`（具备可运行自动化测试或确定性门禁）、`Preview`（契约与规范已建立，自动化覆盖持续补齐）与 `Upstream`（跟随上游）。当前没有标为 `Stable` 的 skill。

### Create

| Skill | 用途 | 核心脚本 / 验证 | 来源 | 成熟度 |
|---|---|---|---|---|
| [`writing-skill-trainer`](skills/writing-skill-trainer/) | 从授权文章或日常红笔改稿中提炼、盲评并进化可复用 Writing Skill（v2.1 `Ego -> Super-Ego` 三层架构 + 红笔差分） | `precheck.py` / 7 tests + [v1 DeepSeek 对照实验](marketing/writing-skill-trainer/) | First-party | Beta |
| [`xiaohongshu-content`](skills/xiaohongshu-content/) | 小红书 v2 全链路（S0→S7 利他漏斗、图片/视频Demo/长文三模态、原生 `RED Skill` 规范）；搭配 [`humanizer-zh`](skills/humanizer-zh/)，视频 Demo 可选配 [`rn-motion-director`](skills/rn-motion-director/) | `note_lint.py` / `build_cards.py` / `build_article.py` + 便携单测（纯 stdlib） | First-party | Beta |
| [`humanizer-zh`](skills/humanizer-zh/) | 识别 24 类中文 AI 写作痕迹并自然改写（MIT） | 规则驱动（零脚本依赖） | Vendored | Upstream |
| [`rn-motion-director`](skills/rn-motion-director/) | 动效优先的 AI 视频导演元 Skill，打破 PPT 式解说；可单独用或衔接小红书视频 Demo 链路 | Anti-PPT 门禁 + `evals.json` | First-party | Preview |

### Work

| Skill | 用途 | 核心脚本 / 验证 | 来源 | 成熟度 |
|---|---|---|---|---|
| [`write-daily-report`](skills/write-daily-report/) | 从用户材料或获准目录内的 Codex、Claude Code、Pi Agent 会话生成日报 | 4 个会话采集脚本 / 14 tests + `evals.json` | First-party | Beta |

### Engineer

| Skill | 用途 | 核心脚本 / 验证 | 来源 | 成熟度 |
|---|---|---|---|---|
| [`java-unit-test-hardening`](skills/java-unit-test-hardening/) | 为既有 Java/Maven 服务建立行为测试安全网与可复验证据（**仅显式调用**） | 7 个编排/校验脚本 / 10 pytest 套件 + `evals.json` | First-party | Beta |
| [`build-domain-wiki`](skills/build-domain-wiki/) | 建立有证据、分层深度和质量门禁的 DDD 领域知识库（**仅显式调用**） | `validate_domain_wiki.rb`（CI 跑 `ruby -c` 校验） | First-party | Preview |

说明：

- `build-domain-wiki` 与 `java-unit-test-hardening` 只接受显式调用。后者要求 Python 3.10+、Git 和 macOS/Linux（Maven、JDK、Docker 与数据库工具按目标测试层需要），且**不包含在根 MIT 许可范围内**（见[许可证状态](#许可证状态)）。
- `write-daily-report` 只读取用户显式批准的工作范围，支持可重复的 `--work-root` 或按操作系统路径分隔符设置的 `DAILY_REPORT_WORK_ROOTS`。
- `xiaohongshu-content` 联动同级 [`humanizer-zh`](skills/humanizer-zh/) 执行去 AI 味精修，视频 Demo 模态可衔接同级 [`rn-motion-director`](skills/rn-motion-director/)；手动拷贝安装时建议一并复制。
- 单样本暂定校准案例 [`marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/`](marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/) 仅作脱敏方法论展示，**不属于**可安装 `skills/`。

## 核心亮点与真实验证证据

### 1. `writing-skill-trainer`：v2.1 `Ego -> Super-Ego` 与诚实对照实验

- **v2.1 升级**：新增 `Ego -> Super-Ego` 三层架构（`L1 Spine` 保留底骨 / `L2 Anti-Ego` 戒掉旧文短板 / `L3 Aspirational Delta` 单点借刀）、基于 `(Skill 初稿, 实发终稿)` 的日常红笔差分进化、硬预算控制（核心机制 ≤ 8 条、风格档案 ≤ 120 行）与 `precheck.py` 机械预检。
- **2026-08-12 对照实验（v1 基线）**：[`marketing/writing-skill-trainer/`](marketing/writing-skill-trainer/) 在同一模型、同一参数下对比直接生成与加载训练后 Skill（**注：该实验测于 2026-08-12，对应 v2.1 `Ego -> Super-Ego` 升级前的 v1 版本**）。匿名质量偏好为 **7/9 对 2/9**，连续来源重合警报为 **0/18**；加入长度、事实与复制硬约束后，训练后胜 3、直接胜 2、双方均未通过 4。仓库完整保留失败结果、固定代表稿、原始 JSON、来源许可与复现脚本，不把偏好分数包装成最终通过率。
- **单样本校准案例**：[`marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/`](marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/) 演示不足 3 篇样本时的隔离校准与脱敏流程（非可安装 skill）。

### 2. `xiaohongshu-content` v2：三模态零依赖本地工具链

除 S0→S7 利他漏斗、三档声线与站内原生 `RED Skill` 合规规范外，`xiaohongshu-content` v2 自带 3 个 **100% Python 3 标准库（零 pip 依赖）** 工具与便携单测：

- `scripts/note_lint.py`：确定性预检门禁（schema、标题/正文字数、三槽位、反诱导关注、反站外导流 `E_COMPLIANCE_OFFPLATFORM` 等）与归档批量体检。
- `assets/card-template/build_cards.py`：图片笔记卡片原型渲染（6+1 主题、`--title-off` 去标题测试、`--dry-run`、DOM 溢出 `qa.json` 与 `contact_sheet.png`）。
- `scripts/build_article.py`：长文单源编译（输出 `article.html`、纯净 ProseMirror `semantic.html` 与分块入稿 `chunks.json`）。

零依赖本地快速试跑：

```bash
python3 skills/xiaohongshu-content/scripts/note_lint.py \
  skills/xiaohongshu-content/examples/note.template.md \
  skills/xiaohongshu-content/examples/note.v2-sample.md --strict

python3 skills/xiaohongshu-content/assets/card-template/build_cards.py \
  --spec skills/xiaohongshu-content/assets/card-template/sample_spec.json --dry-run
```

## 安装指南

本仓附带最小 Codex plugin manifest（[`.codex-plugin/plugin.json`](.codex-plugin/plugin.json)），目前未发布 Marketplace 安装源，也不提供一键 installer。复制完整 skill 目录是最直接、可审计的最小安装方式。

> **重要**：请复制**整个** skill 目录，不要只复制 `SKILL.md`，否则其引用的 `scripts/`、`references/`、`assets/` 和模板会缺失。

先浅克隆仓库：

```bash
git clone --depth 1 https://github.com/seasonsolt/skills.git seasonsolt-skills
```

### (a) Codex / Antigravity / 通用 `.agents/skills`

个人全局目录为 `~/.agents/skills`，项目共享目录为仓库内 `.agents/skills`（Codex 规范参见 [Build skills](https://learn.chatgpt.com/docs/build-skills) 与 [Plugin packaging](https://developers.openai.com/plugins/build/plugins)）。

安装单个 skill（以 `writing-skill-trainer` 为例）：

```bash
mkdir -p ~/.agents/skills
cp -R seasonsolt-skills/skills/writing-skill-trainer ~/.agents/skills/
test -f ~/.agents/skills/writing-skill-trainer/SKILL.md
```

联动安装小红书工作流（推荐将 `xiaohongshu-content` 与 `humanizer-zh` 一并复制；需要视频 Demo 时加装 `rn-motion-director`）：

```bash
mkdir -p ~/.agents/skills
cp -R seasonsolt-skills/skills/xiaohongshu-content \
      seasonsolt-skills/skills/humanizer-zh \
      seasonsolt-skills/skills/rn-motion-director \
      ~/.agents/skills/
```

仅对当前项目启用时，将目标目录复制到项目根的 `.agents/skills/`：

```bash
mkdir -p .agents/skills
cp -R /absolute/path/to/seasonsolt-skills/skills/write-daily-report .agents/skills/
test -f .agents/skills/write-daily-report/SKILL.md
```

### (b) Claude Code

Claude Code 从 `~/.claude/skills/`（个人全局）或 `.claude/skills/`（项目级）加载 skill（手动可用，当前未纳入仓库 CI）：

```bash
mkdir -p ~/.claude/skills
cp -R seasonsolt-skills/skills/xiaohongshu-content \
      seasonsolt-skills/skills/humanizer-zh \
      ~/.claude/skills/
```

安装后可在 Claude Code 中通过 `/xiaohongshu-content`、`/humanizer-zh` 或 `/writing-skill-trainer` 触发。

### (c) 其他支持 `SKILL.md` 的 Agent

将完整 skill 目录复制到对应客户端的 skills 发现路径，保持目录内相对结构不变；启用前先核对 `SKILL.md` 中的工具、网络、文件写入与外部动作边界。

## 兼容性矩阵

| 客户端 / 表面 | 状态 | 说明 |
|---|---|---|
| Codex plugin / `.agents/skills` | **CI 已验证** | `skills/` 下全部 **7 个可安装 skill** 均带 `agents/openai.yaml`，CI 在 Python 3.10 上强制校验目录契约、plugin manifest、卫生门禁与脚本测试。 |
| Antigravity / 通用 `.agents/skills` | 目录约定兼容，未跑专属端到端 CI | 与 `.agents/skills` / `SKILL.md` 及纯 stdlib 脚本天然兼容，可按上文直接复制使用。 |
| Claude Code | 预期可手动使用，未纳入 CI | 复制完整目录到 `~/.claude/skills/` 或 `.claude/skills/`；部分工具名与斜杠命令按客户端约定调整。 |
| 其他支持 `SKILL.md` 的 Agent | 预期可移植，未逐一验证 | 复制完整目录并先核查工具权限、路径解析与安全边界。 |

## 调用与本地验证

显式调用最可预测（Claude Code 可将 `$skill-name` 替换为 `/skill-name`）：

```text
$writing-skill-trainer 请从这些已获授权的文章中提炼一个 Super-Ego Writing Skill，并做盲评验证。
$xiaohongshu-content 请围绕这个主题走 S1→S5 产出小红书图文笔记并运行 note_lint.py 预检。
$rn-motion-director 请把这个技术原理做成动效优先的演示视频分镜与 Anti-PPT 质检方案。
$write-daily-report 请只扫描 /path/to/approved/work-root，生成今天的日报。
$java-unit-test-hardening 请为 /path/to/clean-maven-worktree 建立测试加固计划。
$build-domain-wiki 请基于当前代码库建立带证据链的 DDD 领域知识库。
```

除两个显式限定 skill（`java-unit-test-hardening`、`build-domain-wiki`）外，支持自动路由的客户端也可能按 `description` 触发；首次使用建议显式点名并确认已读取目标 `SKILL.md`。

### 仓库级统一检查

要求 Python 3.10+（CI 固定使用 Python 3.10）：

```bash
# 快速检查：目录契约、plugin manifest、元数据、链接、卫生门禁、Ruby 语法与 Python stdlib 单测
python3 scripts/check.py --quick

# 完整检查（另需 PyYAML、pytest 和 Ruby，额外运行 java-unit-test-hardening 全部 pytest 套件）
python3 scripts/check.py
```

### 按 Skill 独立快速冒烟

```bash
# xiaohongshu-content（零 pip 依赖）
python3 skills/xiaohongshu-content/scripts/note_lint.py \
  skills/xiaohongshu-content/examples/note.template.md \
  skills/xiaohongshu-content/examples/note.v2-sample.md --strict
python3 skills/xiaohongshu-content/assets/card-template/build_cards.py \
  --spec skills/xiaohongshu-content/assets/card-template/sample_spec.json --dry-run
python3 -m unittest discover -s skills/xiaohongshu-content/tests -v

# writing-skill-trainer
python3 -m unittest discover -s skills/writing-skill-trainer/scripts -p 'test_*.py' -v

# write-daily-report
python3 -m unittest discover -s skills/write-daily-report/scripts -p 'test_*.py' -v

# java-unit-test-hardening（需 pytest）
python3 -m pytest skills/java-unit-test-hardening/tests -q

# build-domain-wiki（需 Ruby）
ruby -c skills/build-domain-wiki/scripts/validate_domain_wiki.rb
```

## 安全、隐私与贡献

- 严禁提交 API key、Cookie、token、会话正文、客户数据、账号资料、未公开草稿或个人机器的私有绝对路径（`scripts/check.py` 已内置卫生与路径泄露门禁）。
- 小红书 `posts/` 与 `skills/xiaohongshu-content/posts/` 是使用者私有归档，绝不进入公开仓库。
- 贡献新 skill 或修改既有 skill 时，必须说明来源、许可证、触发/非触发条件、外部依赖、写入范围与可复现验证证据。

详见贡献指南 [`CONTRIBUTING.md`](CONTRIBUTING.md)、安全漏洞私下披露策略 [`SECURITY.md`](SECURITY.md) 与来源归属说明 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## 许可证状态

- **根许可证（MIT）**：根目录 [`LICENSE`](LICENSE)（MIT License，`Copyright (c) 2026 seasonsolt`）覆盖本仓根文档/脚本以及 5 个 First-party skill：`writing-skill-trainer`、`xiaohongshu-content`（含目录副本 [`skills/xiaohongshu-content/LICENSE`](skills/xiaohongshu-content/LICENSE)）、`rn-motion-director`、`write-daily-report`、`build-domain-wiki`。
- **Vendored 内容**：[`skills/humanizer-zh/`](skills/humanizer-zh/) 遵循其上游 MIT 许可证（[`skills/humanizer-zh/LICENSE`](skills/humanizer-zh/LICENSE)）。
- **明确排除项**：[`skills/java-unit-test-hardening/`](skills/java-unit-test-hardening/) **明确排除在根 MIT 许可范围之外**；在其上游再分发授权确认前（ provenance 见 [`skills/java-unit-test-hardening/UPSTREAM.md`](skills/java-unit-test-hardening/UPSTREAM.md)），请勿据此推定复制、修改或再分发许可。
- **Benchmark 来源材料**：`marketing/writing-skill-trainer/` 中的公版与 CC BY 2.5 材料及其归属见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

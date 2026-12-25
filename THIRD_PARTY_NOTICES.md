# 第三方来源与许可证说明

本文件记录本仓根许可证的适用范围与例外、vendored 内容、上游同步基线及 benchmark / 校准材料来源。完整 MIT 条款见根目录 [`LICENSE`](LICENSE)。

## 根许可证适用范围（MIT）

根目录 [`LICENSE`](LICENSE)（MIT License，`Copyright (c) 2026 seasonsolt`）覆盖仓库根文档、脚本与配置，以及以下 5 个 First-party skill：

- [`skills/writing-skill-trainer/`](skills/writing-skill-trainer/)
- [`skills/xiaohongshu-content/`](skills/xiaohongshu-content/)（目录内保留独立副本 [`skills/xiaohongshu-content/LICENSE`](skills/xiaohongshu-content/LICENSE)）
- [`skills/rn-motion-director/`](skills/rn-motion-director/)
- [`skills/write-daily-report/`](skills/write-daily-report/)
- [`skills/build-domain-wiki/`](skills/build-domain-wiki/)

**明确排除项**：[`skills/java-unit-test-hardening/`](skills/java-unit-test-hardening/) **不包含在根 MIT 许可证覆盖范围内**（详见下文「根 MIT 明确排除项」）。

## 上游同步的 First-party Skill

### `skills/xiaohongshu-content/`

- 本仓状态：First-party（公开镜像分发）。
- 权威创作源与同步基线：从维护者的权威创作仓库 `seasonsolt/danqing`（私有仓库）同步发布；当前 v2 同步基线 commit 为 `8cc61ff`。
- 许可证：MIT（版权人 `seasonsolt`），同时覆盖于根 [`LICENSE`](LICENSE) 与目录副本 [`skills/xiaohongshu-content/LICENSE`](skills/xiaohongshu-content/LICENSE)。
- 贡献方式：欢迎直接在本公开仓提交 issue 与 PR，维护者会按需同步回上游权威创作仓。

### `skills/rn-motion-director/`

- 本仓状态：First-party（公开镜像分发）。
- 权威创作源与同步基线：从维护者的权威创作仓库 `seasonsolt/danqing` 同步发布（v2 基线 `8cc61ff`），并补齐本仓契约（非触发条件、边界声明与 `evals/evals.json`）。
- 许可证：MIT（版权人 `seasonsolt`），由根 [`LICENSE`](LICENSE) 覆盖。

## Vendored 第三方内容

### `skills/humanizer-zh/`

- 本仓状态：Vendored。
- 来源：[`op7418/Humanizer-zh`](https://github.com/op7418/Humanizer-zh)，其说明注明核心内容翻译自 [`blader/humanizer`](https://github.com/blader/humanizer)，并参考 [`hardikpandya/stop-slop`](https://github.com/hardikpandya/stop-slop)。
- 许可证：MIT；版权声明与完整条款保留在 [`skills/humanizer-zh/LICENSE`](skills/humanizer-zh/LICENSE)。
- 本说明不改变各上游项目对其自身内容的许可范围。

## Benchmark 与校准案例材料

### `marketing/writing-skill-trainer/`

- 2026-08-12 DeepSeek 对照实验（[`marketing/writing-skill-trainer/`](marketing/writing-skill-trainer/)）评测的是 `writing-skill-trainer` **v1**（位于 v2.1 `Ego -> Super-Ego` 升级之前）。
- 实验样本来源许可：
  - 《红楼梦》和鲁迅作品样本：Public Domain（公版）。
  - 中文维基新闻样本：CC BY 2.5。
  - 每篇材料的来源 URL、用途与 SHA-256 摘要记录在对应 Demo 的「来源与许可」表中：[`red-chamber`](marketing/writing-skill-trainer/demos/red-chamber/)、[`restrained-satire`](marketing/writing-skill-trainer/demos/restrained-satire/) 与 [`tech-news`](marketing/writing-skill-trainer/demos/tech-news/)。
  - 来源材料的许可证不改变本仓自研基准脚本与展示页的 MIT 归属，也不自动授予超出原许可的权利。
- 单样本暂定校准案例 [`marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/`](marketing/writing-skill-trainer/calibrations/restrained-narrative-zh/)：
  - 为 `writing-skill-trainer` 的非安装型脱敏校准案例研究，已从可安装目录 `skills/` 中移出（不包含可加载的 `SKILL.md` 与 `agents/openai.yaml`）。
  - 其中对原始公开样本的引用已脱敏处理，仅用于演示方法论校准过程，不应作为可安装 skill 分发或用于冒充任何真实作者。

## 根 MIT 明确排除项（再分发授权待确认）

### `skills/java-unit-test-hardening/`

- **本目录明确排除在根 [`LICENSE`](LICENSE)（MIT）许可范围之外。**
- 该 skill 提取自内部私有仓库并做了公共化适配；脱敏后的技术来源、原始提交 SHA 与公共化修改记录见 [`skills/java-unit-test-hardening/UPSTREAM.md`](skills/java-unit-test-hardening/UPSTREAM.md)。
- 在上游再分发授权获得明确书面确认并更新本文件前，请**不要**将 `skills/java-unit-test-hardening/` 视为已获得根 MIT 或其他通用的复制、修改、再分发许可。

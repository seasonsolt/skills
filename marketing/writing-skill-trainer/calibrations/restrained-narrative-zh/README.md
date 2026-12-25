# `restrained-narrative-zh`（暂定单篇校准案例）

> [!NOTE]
> 本目录是 [`writing-skill-trainer`](../../../../skills/writing-skill-trainer/SKILL.md) 的**暂定（provisional）单篇校准案例研究**，**不是可安装、可自动加载的 Skill**。
> 请**不要**将 [`calibration/draft-SKILL.md`](calibration/draft-SKILL.md) 重命名为 `SKILL.md`，也不要直接安装到 `~/.agents/skills/` 或 `~/.claude/skills/`。

## 为什么放在这里而不是 `skills/`

1. **单篇校准限制**：全部机制仅从 1 篇样本提炼，尚未补齐第二篇独立同题材样本并通过跨文章留出验证；所有规则均处于 `provisional` 状态。
2. **仅 `dry_run` 自评**：历史 `run-01` / `run-02` 均无独立评审子 agent，且 `run-02` 保留结论为 `keep(provisional)`，不能作为可泛化或可直接安装的 Skill 证据。
3. **脱敏与隐私边界**：原始公开 X 长文样本的标题、账号名、链接以及外部未发布交付草稿标题均已脱敏为匿名标签，本仓库不收录原文内容。

## 目录索引

- 校准草稿与过程：[`calibration/draft-SKILL.md`](calibration/draft-SKILL.md) · [`calibration/source-map.md`](calibration/source-map.md) · [`calibration/rewrites.md`](calibration/rewrites.md)
- 风格档案与评分口径：[`references/style-profile.md`](references/style-profile.md) · [`references/evaluation-rubric.md`](references/evaluation-rubric.md)
- 测试提示：[`evals/test-prompts.json`](evals/test-prompts.json)
- 证据台账与审计报告：[`reports/evidence-ledger.md`](reports/evidence-ledger.md) · [`reports/evolution-report.md`](reports/evolution-report.md) · [`reports/rubric-audit.md`](reports/rubric-audit.md) · [`reports/results.tsv`](reports/results.tsv)

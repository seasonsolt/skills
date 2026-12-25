"""Self-contained stdlib unit tests for scripts/note_lint.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_ROOT / "scripts" / "note_lint.py"

_spec = importlib.util.spec_from_file_location("xhs_note_lint", SCRIPT_PATH)
assert _spec and _spec.loader
note_lint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(note_lint)


def _build_valid_v2_note(
    *,
    title: str = "手搓Skill避坑清单",
    fmt: str = "图片笔记",
    voice_profile: str = "实操利他体",
    theme: str | None = "editorial",
    cards: int = 7,
    deliverable_ready: bool = True,
    deliverable_type: str = "skill",
    compliance_check: str = "pass",
    status: str = "draft",
    engine: str = "双",
    track: str = "博主号",
    dual_impulse: str = "想做",
    funnel_layers: list[str] | None = None,
    source_yaml: str = "  - 个人实操\n  - https://example.com/primary-source",
    tags_yaml: str = "[AI工具, Skill, 提示词, 效率工具]",
    body: str | None = None,
    pinned_comment: str = "完整模板与自查清单已挂载笔记下方 RED Skill 原生组件，直接复制即可运行。你目前卡在写 Skill 的哪一步？",
    publish_note: str | None = None,
    visual_section: str = (
        "## infographic_check\n"
        "- 触发：否\n\n"
        "## 卡片脚本\n"
        "- badge: 你的署名 · 你的系列 #1\n"
        "- 卡面严禁出现丹青署名。\n"
    ),
    extra_yaml_comment: str = "# 备注：本篇仅谈工程工作流，绝不涉及翻墙或美区礼品卡",
    review_section: str = "- 表现：待回填\n- 有效的：不教翻墙、不搞先关注诱导\n- 下次改：",
) -> str:
    if funnel_layers is None:
        funnel_layers = ["L1_审美", "L4_可玩或即用交付物", "L6_同款或复现路径"]
    layers_yaml = "\n".join(f"  - {layer}" for layer in funnel_layers)
    theme_yaml = "null" if theme is None else theme
    ready_yaml = "true" if deliverable_ready else "false"

    if body is None:
        if fmt == "长文":
            body = (
                "这是一篇写给一线工程师的长文复盘。过去三个月里，我把团队里重复出现的十几个文档与代码审校步骤整理成独立规矩，"
                "跑完三十多次真实任务后，发现问题从来不在模型参数够不够大，而在上下文边界没有被写清楚。\n\n"
                "## 一、为什么大部分规则越写越失效\n\n"
                "很多人一开始就把所有要求倒进一份两千字的大文件里，指望模型每次都老实照办。实际运行中，指令长度超过阈值后，"
                "后面的硬约束会被前面琐碎的风格说明稀释掉。把触发条件、执行步骤和参考文档拆成三层后，命中率从四成拉到了八成以上。\n\n"
                + ("我们在真实项目里逐条对照日志，把每一条没人读的废话删掉，只留能被脚本或测试直接验证的硬规矩。" * 25)
                + "\n\n## 二、怎么落地到自己的日常项目\n\n"
                "先挑一个每周重复三次以上的小任务，把输入输出格式钉死，再写一段不依赖外部包的检查脚本跑在提交前。只要这步跑顺了，后面的扩展成本很低。"
            )
        else:
            body = (
                "📌 做了一个能直接抄走的 Skill 体检清单，跑完 4 步就能把废话指令清干净。\n\n"
                "过去两周我把工作区里 12 个旧配置拆开重写，最常踩的坑只有三个：触发条件写得太泛、规则与参考混在一起、缺少自动校验。\n\n"
                "照着图 2 到图 6 的顺序改完，基本十分钟就能跑通。如果你也在搭自己的日常工作流，最头疼哪一环？评论区聊聊。\n\n"
                "#AI工具 #Skill #提示词 #效率工具"
            )

    pub_block = ""
    if publish_note is not None:
        pub_block = f"\n# 发布说明\n{publish_note}\n"
    elif fmt == "长文":
        pub_block = (
            "\n# 发布说明\n"
            "过去三个月把团队高频重复的审校步骤拆成可复用规矩，跑完三十多次真实任务后整理出这份长文复盘。"
            "文章拆清规则失效的三个根因，并附上能直接复制落地的最小工程结构，适合已经在用 AI 写代码或写文档的同学对照排查。\n"
        )

    return f"""---
{extra_yaml_comment}
schema_version: 2
title: {title}
slug: skill-checklist-demo
date: 2026-12-25
status: {status}
format: {fmt}
engine: {engine}
track: {track}
voice_profile: {voice_profile}
series: 手搓skill
series_index: 1
deliverable:
  type: {deliverable_type}
  ready: {ready_yaml}
  summary: 一份可直接复制运行的 Skill 体检清单与目录模板
dual_impulse: {dual_impulse}
funnel_layers:
{layers_yaml}
campaign: null
theme: {theme_yaml}
cards: {cards}
compliance_check: {compliance_check}
source:
{source_yaml}
tags: {tags_yaml}
published_at: null
cover_click_rate: null
metrics:
  as_of: null
  观看: null
  赞: null
  收藏: null
  评论: null
  分享: null
  净涨粉: null
---

# 选题与利他体检

## 非共识与双源依据
- 多数教程堆砌提示词长度，但实测把规则拆成触发/步骤/参考三层后返工率明显下降（出处：个人实操 + https://example.com/primary-source）。

## 正文兑现审计
- 标题承诺：给出一份可落地的 Skill 避坑清单。
- 正文兑现证据：图 2–6 逐条给出拆分顺序与校验标准。
- 边界与免责条件：适用于高频重复任务，一次性随手提问不值得写 Skill。

# 三槽位钩子封装

## 标题与开头
- 标题模式：惊艳度÷获得门槛
- 标题：{title}
- 开头前两行：做了一个能直接抄走的 Skill 体检清单，跑完 4 步就能把废话指令清干净。

## 正文结尾钩子
- 软/硬钩子：完整清单已拆在图里，后续持续更新工程工作流拆解。
- 接话空间：你目前写工作流最常卡在触发、拆分还是验收哪一步？

## 评论区置顶文案
{pinned_comment}

# 正文
{body}
{pub_block}
# 视觉与制作
{visual_section}

# 复盘
{review_section}
"""


def _write_and_lint(content: str, *, strict: bool = False) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        note_path = Path(tmp) / "note.md"
        note_path.write_text(content, encoding="utf-8")
        return note_lint.lint_note(note_path, strict=strict)


def _error_codes(res: dict) -> set[str]:
    return {item["code"] for item in res["errors"]}


def _warning_codes(res: dict) -> set[str]:
    return {item["code"] for item in res["warnings"]}


class FrontmatterParserTests(unittest.TestCase):
    def test_parses_scalars_lists_nested_maps_comments_and_block_scalars(self) -> None:
        text = (
            "---\n"
            "# leading comment\n"
            'title: "实测对比：极简版最稳"  # inline comment\n'
            "schema_version: 2\n"
            "cover_click_rate: 16.5\n"
            "ready_flag: true\n"
            "empty_val: null\n"
            "tags: [AI工具, Skill, 效率工具]  # tag comment\n"
            "deliverable:\n"
            "  type: skill\n"
            "  ready: false\n"
            "  summary: 可直接复用的清单\n"
            "source:\n"
            "  # 一手来源\n"
            "  - https://example.com/docs#anchor  # 带锚点的 URL\n"
            "  - 个人实操\n"
            "notes: |\n"
            "  第一行内容\n"
            "  第二行内容\n"
            "folded: >-\n"
            "  段落A\n"
            "  继续A\n"
            "---\n"
            "# 正文\nhello\n"
        )
        fm, body = note_lint.parse_frontmatter(text)
        self.assertEqual(fm["title"], "实测对比：极简版最稳")
        self.assertEqual(fm["schema_version"], 2)
        self.assertAlmostEqual(fm["cover_click_rate"], 16.5)
        self.assertIs(fm["ready_flag"], True)
        self.assertIsNone(fm["empty_val"])
        self.assertEqual(fm["tags"], ["AI工具", "Skill", "效率工具"])
        self.assertEqual(fm["deliverable"]["type"], "skill")
        self.assertIs(fm["deliverable"]["ready"], False)
        self.assertEqual(fm["source"], ["https://example.com/docs#anchor", "个人实操"])
        self.assertEqual(fm["notes"], "第一行内容\n第二行内容")
        self.assertEqual(fm["folded"], "段落A 继续A")
        self.assertIn("# 正文", body)

    def test_missing_frontmatter_returns_empty_dict(self) -> None:
        fm, body = note_lint.parse_frontmatter("# 正文\n纯正文没有 frontmatter\n")
        self.assertEqual(fm, {})
        self.assertIn("纯正文", body)


class NoteLintValidAndExamplesTests(unittest.TestCase):
    def test_valid_image_video_and_long_article_pass_strict(self) -> None:
        cases = [
            {"fmt": "图片笔记", "voice_profile": "实操利他体", "theme": "editorial", "cards": 7},
            {
                "fmt": "演示视频与互动Demo",
                "voice_profile": "同行洞察体",
                "theme": None,
                "cards": 0,
                "body": "把一个本地工具封装成 30 秒交互演示，关键不是堆特效，而是前 5 秒直接给出输入输出对比。\n\n#AI工具 #Skill #提示词 #效率工具",
            },
            {"fmt": "长文", "voice_profile": "严肃叙事体", "theme": None, "cards": 0},
        ]
        for kwargs in cases:
            with self.subTest(fmt=kwargs["fmt"], voice=kwargs["voice_profile"]):
                res = _write_and_lint(_build_valid_v2_note(**kwargs), strict=True)
                self.assertTrue(res["passed"], res)
                self.assertEqual(res["errors"], [])
                self.assertEqual(res["warnings"], [])

    def test_bundled_examples_pass_strict_api_and_cli(self) -> None:
        template_path = SKILL_ROOT / "examples" / "note.template.md"
        sample_path = SKILL_ROOT / "examples" / "note.v2-sample.md"
        for example in (template_path, sample_path):
            with self.subTest(example=example.name):
                self.assertTrue(example.is_file(), f"Missing example file: {example}")
                res = note_lint.lint_note(example, strict=True)
                self.assertTrue(res["passed"], json.dumps(res, ensure_ascii=False, indent=2))
                self.assertEqual(res["errors"], [])
                self.assertEqual(res["warnings"], [])

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(template_path), str(sample_path), "--strict"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class NoteLintErrorRulesTests(unittest.TestCase):
    def test_no_frontmatter(self) -> None:
        res = _write_and_lint("# 正文\n没有 frontmatter 的草稿\n")
        self.assertFalse(res["passed"])
        self.assertIn("E_NO_FRONTMATTER", _error_codes(res))

    def test_missing_schema_field(self) -> None:
        content = _build_valid_v2_note().replace("track: 博主号\n", "")
        res = _write_and_lint(content)
        self.assertIn("E_SCHEMA_FIELD", _error_codes(res))

    def test_invalid_enums(self) -> None:
        cases = [
            {"status": "draft-in-box"},
            {"fmt": "image-carousel"},
            {"engine": "搜索为主"},
            {"track": "自媒体号"},
            {"voice_profile": "营销号体"},
            {"deliverable_type": "ebook"},
            {"dual_impulse": "随便看看"},
            {"funnel_layers": ["L1_审美", "L9_非法层"]},
            {"theme": "neon-cyber"},
            {"compliance_check": "blocked"},
        ]
        for field_kwargs in cases:
            with self.subTest(field_kwargs=field_kwargs):
                res = _write_and_lint(_build_valid_v2_note(**field_kwargs))
                self.assertIn("E_SCHEMA_ENUM", _error_codes(res))

    def test_format_card_and_theme_mismatch(self) -> None:
        res1 = _write_and_lint(_build_valid_v2_note(fmt="图片笔记", theme=None, cards=6))
        self.assertIn("E_SCHEMA_FORMAT_MISMATCH", _error_codes(res1))

        res2 = _write_and_lint(_build_valid_v2_note(fmt="图片笔记", theme="editorial", cards=0))
        self.assertIn("E_SCHEMA_FORMAT_MISMATCH", _error_codes(res2))

        res3 = _write_and_lint(_build_valid_v2_note(fmt="长文", voice_profile="严肃叙事体", theme=None, cards=5))
        self.assertIn("E_SCHEMA_FORMAT_MISMATCH", _error_codes(res3))

        res4 = _write_and_lint(_build_valid_v2_note(fmt="演示视频与互动Demo", theme=None, cards=3))
        self.assertIn("E_SCHEMA_FORMAT_MISMATCH", _error_codes(res4))

    def test_missing_sections_and_fenced_code_ignored(self) -> None:
        content = _build_valid_v2_note().replace("## 评论区置顶文案\n", "")
        res = _write_and_lint(content)
        self.assertIn("E_SECTIONS_MISSING", _error_codes(res))

        content_fenced = _build_valid_v2_note().replace(
            "## 评论区置顶文案",
            "```markdown\n## 评论区置顶文案\n```",
        )
        res_fenced = _write_and_lint(content_fenced)
        self.assertIn("E_SECTIONS_MISSING", _error_codes(res_fenced))

        long_note = _build_valid_v2_note(fmt="长文", voice_profile="严肃叙事体", theme=None, cards=0)
        long_no_pub = long_note.replace("# 发布说明", "## 摘要说明")
        res_long = _write_and_lint(long_no_pub)
        self.assertIn("E_SECTIONS_MISSING", _error_codes(res_long))

    def test_title_length_limit(self) -> None:
        res_ok = _write_and_lint(_build_valid_v2_note(title="一二三四五六七八九十一二三四五六七八九十"))
        self.assertNotIn("E_TITLE_LEN", _error_codes(res_ok))

        res_bad = _write_and_lint(_build_valid_v2_note(title="一二三四五六七八九十一二三四五六七八九十一"))
        self.assertIn("E_TITLE_LEN", _error_codes(res_bad))

    def test_body_length_limit_image_and_long_article(self) -> None:
        body_990 = "这是一段用于测试字数上限的真实工作流说明文字。" * 45
        res = _write_and_lint(_build_valid_v2_note(body=body_990))
        self.assertGreater(res["stats"]["body_with_tags_len"], 1000)
        self.assertIn("E_BODY_LEN", _error_codes(res))

        long_pub = "这是一段故意超长的长文发布说明用于验证两百字上限拦截机制。" * 8
        res_long = _write_and_lint(
            _build_valid_v2_note(
                fmt="长文",
                voice_profile="严肃叙事体",
                theme=None,
                cards=0,
                publish_note=long_pub,
            )
        )
        self.assertIn("E_BODY_LEN", _error_codes(res_long))

    def test_compliance_overseas_only_in_publishable_sections(self) -> None:
        res_clean = _write_and_lint(_build_valid_v2_note(), strict=True)
        self.assertTrue(res_clean["passed"], res_clean)

        for phrase in [
            "教你怎么用美区 Apple ID 下载",
            "先买美区礼品卡充值",
            "连上 VPN 翻墙操作",
            "跨区购买最省钱",
        ]:
            with self.subTest(phrase=phrase):
                res = _write_and_lint(
                    _build_valid_v2_note(body=f"实操记录：{phrase}。\n\n#AI工具 #Skill #提示词 #效率工具")
                )
                self.assertIn("E_COMPLIANCE_OVERSEAS", _error_codes(res))

    def test_compliance_inducement_and_pinyin_evasion(self) -> None:
        for phrase in [
            "想要的先关注我再看置顶",
            "先 guan zhu 才能拿到完整包",
            "关柱后发你完整模板",
            "点赞关注领取同款资料",
            "新人互关必回",
            "评论区扣1领资料加微",
        ]:
            with self.subTest(phrase=phrase):
                res = _write_and_lint(_build_valid_v2_note(pinned_comment=phrase))
                self.assertIn("E_COMPLIANCE_INDUCEMENT", _error_codes(res))

    def test_compliance_offplatform_blocks_urls_and_codehost_redirects(self) -> None:
        bad_phrases = [
            "完整源码在 https://github.com/example/skills 直接拿",
            "教程看 http://example.com/guide",
            "工具网址 www.example.com/skill-pack",
            "项目路径 github.com/example/skills",
            "镜像路径 gitee.com/example/skills",
            "GitHub 搜 example/skills 免费下载",
            "去 GitHub 克隆完整配置",
            "上 gitee 搜同款仓库",
            "在 GitHub 下载完整模板",
            "到 Gitee 仓库拿脚本",
            "某Hub搜 example/skills 直接用",
            "某 hub 搜索同款工作流",
        ]
        for phrase in bad_phrases:
            with self.subTest(scope="pinned", phrase=phrase):
                res = _write_and_lint(_build_valid_v2_note(pinned_comment=phrase))
                self.assertIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res))

            with self.subTest(scope="body", phrase=phrase):
                res = _write_and_lint(
                    _build_valid_v2_note(body=f"实操记录：{phrase}。\n\n#AI工具 #Skill #提示词 #效率工具")
                )
                self.assertIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res))

        res_visual = _write_and_lint(
            _build_valid_v2_note(visual_section="## 卡片脚本\n- P7 底栏：GitHub 搜 example/skills\n")
        )
        self.assertIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res_visual))

        res_pub = _write_and_lint(
            _build_valid_v2_note(
                fmt="长文",
                voice_profile="严肃叙事体",
                theme=None,
                cards=0,
                publish_note=(
                    "这篇长文拆清了把团队重复规则拆成可复用 Skill 的工程路径，附上能直接落地的校验结构，"
                    "完整模板请去 GitHub 搜索同名仓库获取，适合已经在用 AI 写代码或写文档的同学对照排查。"
                ),
            )
        )
        self.assertIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res_pub))

        res_title = _write_and_lint(_build_valid_v2_note(title="去GitHub搜同款Skill"))
        self.assertIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res_title))

    def test_compliance_offplatform_allows_native_red_skill_and_non_publishable_urls(self) -> None:
        res = _write_and_lint(
            _build_valid_v2_note(
                title="手搓开源Skill：原生挂载",
                funnel_layers=[
                    "L1_审美",
                    "L4_可玩或即用交付物",
                    "L5_平台活动或小工具入口",
                    "L6_同款或复现路径",
                ],
                source_yaml=(
                    "  - 个人实操\n"
                    "  - https://github.com/example/skills\n"
                    "  - https://www.example.com/primary-source"
                ),
                tags_yaml="[REDSkill, AI工具, 开源Skill, 提示词]",
                body=(
                    "📌 做了一套开源 Skill 工作流，已通过小红书原生 RED Skill 挂载，点笔记下方组件就能直接拿安装口令。\n\n"
                    "站内闭环直取不用跳站外，装进本地助手后先跑校验脚本再出稿。\n\n"
                    "#REDSkill #AI工具 #开源Skill #提示词"
                ),
                pinned_comment=(
                    "已挂载笔记下方 RED Skill 原生组件，点击即可在站内直接获取这套开源 Skill 的安装口令与体检清单。"
                    "你目前最想把哪类重复流程做成 RED Skill？"
                ),
                visual_section=(
                    "## infographic_check\n- 触发：否\n\n"
                    "## 卡片脚本\n"
                    "- P1 底栏：RED Skill 原生挂载 · 点笔记下方组件直取\n"
                    "- P7：小红书原生组件 RED Skill，站内闭环获取开源 Skill\n"
                ),
                review_section=(
                    "- 表现：待回填\n"
                    "- 有效的：彻底去掉 https://github.com/example/skills 与 GitHub 搜导流，改走 RED Skill 原生挂载\n"
                    "- 下次改：继续观察 #REDSkill 入口点击率\n"
                ),
            ),
            strict=True,
        )
        self.assertTrue(res["passed"], res)
        self.assertNotIn("E_COMPLIANCE_OFFPLATFORM", _error_codes(res))

    def test_brand_signature_detection_and_negation(self) -> None:
        res_ok = _write_and_lint(_build_valid_v2_note(), strict=True)
        self.assertNotIn("E_BRAND_SIGNATURE", _error_codes(res_ok))

        ascii_brand = "dan" + "qing"
        for bad_visual in [
            "## 卡片脚本\n- badge: 丹青 · 你的系列 #1",
            f"## 卡片脚本\n- 页脚署名：{ascii_brand}",
            "## 卡片脚本\n- 不要放 logo，角标写丹青",
        ]:
            with self.subTest(bad_visual=bad_visual):
                res = _write_and_lint(_build_valid_v2_note(visual_section=bad_visual))
                self.assertIn("E_BRAND_SIGNATURE", _error_codes(res))

    def test_unresolved_placeholders(self) -> None:
        for token in ["[[check]]", "〖占位图说明〗", "TODO: 补链接", "数据 TBD"]:
            with self.subTest(token=token):
                res = _write_and_lint(
                    _build_valid_v2_note(body=f"正文示例 {token}\n\n#AI工具 #Skill #提示词 #效率工具")
                )
                self.assertIn("E_UNRESOLVED_PLACEHOLDER", _error_codes(res))

    def test_deliverable_unready_blocks_immediate_promise(self) -> None:
        res_bad = _write_and_lint(
            _build_valid_v2_note(
                deliverable_ready=False,
                pinned_comment="完整模板已经放好，直接评论区领取即可。",
            )
        )
        self.assertIn("E_DELIVERABLE_UNREADY", _error_codes(res_bad))

        res_ok = _write_and_lint(
            _build_valid_v2_note(
                deliverable_ready=False,
                pinned_comment="模板仍在整理（待制作），有需要的话留言告诉我你最想先看哪部分。",
            )
        )
        self.assertNotIn("E_DELIVERABLE_UNREADY", _error_codes(res_ok))

    def test_voice_emoji_hard_error_for_serious_narrative(self) -> None:
        res_body = _write_and_lint(
            _build_valid_v2_note(
                fmt="长文",
                voice_profile="严肃叙事体",
                theme=None,
                cards=0,
                body="🔥 这是一段带了 emoji 的严肃叙事正文。" + ("测试内容" * 220),
            )
        )
        self.assertIn("E_VOICE_EMOJI", _error_codes(res_body))

        res_pub = _write_and_lint(
            _build_valid_v2_note(
                fmt="长文",
                voice_profile="严肃叙事体",
                theme=None,
                cards=0,
                publish_note="🔥 这是一段带 emoji 的长文发布说明，长度足够超过八十字以确保只测 emoji 拦截，重复说明一下背景和实操过程让读者知道重点在哪里。",
            )
        )
        self.assertIn("E_VOICE_EMOJI", _error_codes(res_pub))


class NoteLintWarningRulesTests(unittest.TestCase):
    def test_body_near_limit_warning(self) -> None:
        body = ("实操步骤记录清楚方便直接复用。" * 63) + "\n\n#AI工具 #Skill #提示词 #效率工具"
        self.assertGreater(len(body), 950)
        self.assertLessEqual(len(body), 1000)

        res = _write_and_lint(_build_valid_v2_note(body=body), strict=False)
        self.assertTrue(res["passed"])
        self.assertIn("W_BODY_NEAR_LIMIT", _warning_codes(res))

        res_strict = _write_and_lint(_build_valid_v2_note(body=body), strict=True)
        self.assertFalse(res_strict["passed"])

    def test_ai_slop_phrases_warning(self) -> None:
        res = _write_and_lint(
            _build_valid_v2_note(
                body="综上所述，这套底层逻辑可以持续赋能日常开发。\n\n#AI工具 #Skill #提示词 #效率工具"
            )
        )
        self.assertIn("W_AI_SLOP_PHRASES", _warning_codes(res))
        self.assertEqual(set(res["stats"]["slop_hits"]), {"综上所述", "底层逻辑", "赋能"})

    def test_mode26_bold_colon_and_dashes_warning(self) -> None:
        body_mode26 = (
            "**第一点**：拆清输入。\n"
            "**第二点**：拆清输出。\n"
            "**第三点**：写完校验。\n\n"
            "#AI工具 #Skill #提示词 #效率工具"
        )
        res1 = _write_and_lint(_build_valid_v2_note(body=body_mode26))
        self.assertIn("W_AI_PUNCTUATION", _warning_codes(res1))

        body_dashes = "原因一——太长；原因二——没拆层；原因三——没验收；原因四——没边界。\n\n#AI工具 #Skill #提示词 #效率工具"
        res2 = _write_and_lint(_build_valid_v2_note(body=body_dashes))
        self.assertIn("W_AI_PUNCTUATION", _warning_codes(res2))

    def test_peer_insight_exclamation_and_emoji_warnings(self) -> None:
        res = _write_and_lint(
            _build_valid_v2_note(
                voice_profile="同行洞察体",
                body="🔥 这套方案真的很稳！\n\n#AI工具 #Skill #提示词 #效率工具",
            )
        )
        self.assertIn("W_VOICE_EMOJI", _warning_codes(res))
        self.assertIn("W_VOICE_EXCLAMATION", _warning_codes(res))

        res_img = _write_and_lint(
            _build_valid_v2_note(
                voice_profile="同行洞察体",
                body="这里只放一张实测截图，不用感叹号。\n\n![对比截图](assets/compare.png)\n\n#AI工具 #Skill #提示词 #效率工具",
            )
        )
        self.assertNotIn("W_VOICE_EXCLAMATION", _warning_codes(res_img))

    def test_practical_voice_emoji_budget_warning(self) -> None:
        res_line = _write_and_lint(
            _build_valid_v2_note(
                voice_profile="实操利他体",
                body="📌🔥 一行放两个 emoji 超预算。\n\n#AI工具 #Skill #提示词 #效率工具",
            )
        )
        self.assertIn("W_VOICE_EMOJI", _warning_codes(res_line))

    def test_tag_count_funnel_thin_and_weak_source_warnings(self) -> None:
        content = _build_valid_v2_note(
            tags_yaml="[AI工具, Skill]",
            funnel_layers=["L1_审美"],
            source_yaml="  - 个人实操",
        ).replace("source:\n  - 个人实操", "source: null")
        res = _write_and_lint(content)
        warns = _warning_codes(res)
        self.assertIn("W_TAG_COUNT", warns)
        self.assertIn("W_FUNNEL_THIN", warns)
        self.assertIn("W_SOURCE_WEAK", warns)


class AuditPostsAndCLITests(unittest.TestCase):
    def test_audit_posts_mixed_v1_and_v2_api_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            posts = Path(tmp) / "posts"

            d1 = posts / "2026-07-10-v1-with-metrics"
            d1.mkdir(parents=True)
            (d1 / "note.md").write_text(
                "---\ntitle: 老帖1\nstatus: published\nformat: image-carousel\nengine: 双\n"
                "metrics:\n  as_of: 2026-07-16\n  观看: 120\n  赞: 5\n---\n# 正文\nhi\n",
                encoding="utf-8",
            )

            d2 = posts / "2026-07-11-v1-missing-metrics"
            d2.mkdir(parents=True)
            (d2 / "note.md").write_text(
                "---\ntitle: 老帖2\nstatus: published\nformat: 图文\n"
                "metrics:\n  as_of: null\n  观看: null\n---\n# 正文\nhi\n",
                encoding="utf-8",
            )

            d3 = posts / "2026-12-25-v2-ready"
            d3.mkdir(parents=True)
            (d3 / "note.md").write_text(
                _build_valid_v2_note(status="draft", deliverable_ready=True),
                encoding="utf-8",
            )

            d4 = posts / "2026-08-01-v1-shelved"
            d4.mkdir(parents=True)
            (d4 / "note.md").write_text(
                "---\ntitle: 搁置帖\nstatus: shelved\nformat: 图片笔记\n---\n# 正文\nhi\n",
                encoding="utf-8",
            )

            (posts / "misc-notes").mkdir(parents=True)
            (posts / "misc-notes" / "note.md").write_text("---\ntitle: ignore\n---\n", encoding="utf-8")

            report = note_lint.audit_posts_dir(posts)
            self.assertEqual(report["total_posts"], 4)
            self.assertEqual(report["v1_posts"], 3)
            self.assertEqual(report["v2_posts"], 1)
            self.assertEqual(report["metrics_filled"], 1)
            self.assertEqual(report["metrics_coverage_pct"], 25.0)
            self.assertEqual(len(report["published_missing_metrics"]), 1)
            self.assertIn("2026-07-11-v1-missing-metrics/note.md", report["published_missing_metrics"][0])
            self.assertEqual(report["deliverable_ready_count"], 1)
            self.assertEqual(len(report["non_canonical_status"]), 1)
            self.assertEqual(report["non_canonical_status"][0]["value"], "shelved")
            self.assertEqual(len(report["non_canonical_format"]), 2)

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--audit-posts", str(posts), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            cli_report = json.loads(proc.stdout)
            self.assertEqual(cli_report["total_posts"], 4)
            self.assertEqual(cli_report["v2_posts"], 1)

    def test_cli_exit_codes_and_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.md"
            good.write_text(_build_valid_v2_note(), encoding="utf-8")
            warn_only = Path(tmp) / "warn.md"
            warn_only.write_text(
                _build_valid_v2_note(body="综上所述，这是测试。\n\n#AI工具 #Skill #提示词 #效率工具"),
                encoding="utf-8",
            )

            p0 = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(good), "--strict", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p0.returncode, 0, p0.stderr)
            data0 = json.loads(p0.stdout)
            self.assertTrue(data0["passed"])

            p_warn = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(warn_only)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_warn.returncode, 0)

            p_strict = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(warn_only), "--strict"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_strict.returncode, 1)

            p2 = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(Path(tmp) / "nonexistent.md")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p2.returncode, 2)

            p_noargs = subprocess.run(
                [sys.executable, str(SCRIPT_PATH)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_noargs.returncode, 2)


if __name__ == "__main__":
    unittest.main()

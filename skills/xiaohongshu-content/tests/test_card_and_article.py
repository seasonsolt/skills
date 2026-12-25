"""Self-contained stdlib unit tests for scripts/build_article.py and assets/card-template/build_cards.py."""

from __future__ import annotations

import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
BUILD_ARTICLE_PATH = SKILL_ROOT / "scripts" / "build_article.py"
CARD_TEMPLATE_DIR = SKILL_ROOT / "assets" / "card-template"
BUILD_CARDS_PATH = CARD_TEMPLATE_DIR / "build_cards.py"
SAMPLE_SPEC_PATH = CARD_TEMPLATE_DIR / "sample_spec.json"

ALLOWED_SEMANTIC_TAGS = frozenset({"p", "h2", "blockquote", "ul", "ol", "li", "strong", "br"})


def _load_module(name: str, path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Expected module not found: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _SemanticHTMLInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.attrs_found: list[tuple[str, list[tuple[str, str | None]]]] = []
        self.comments: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag.lower())
        if attrs:
            self.attrs_found.append((tag.lower(), attrs))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag.lower())
        if attrs:
            self.attrs_found.append((tag.lower(), attrs))

    def handle_comment(self, data: str) -> None:
        self.comments.append(data.strip())


class BuildArticleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build_article = _load_module("xhs_build_article", BUILD_ARTICLE_PATH)

    def _make_sample_long_note(self, base: Path, *, create_assets: bool = True) -> tuple[Path, Path]:
        note_dir = base / "2026-12-25-sample-essay"
        out_dir = note_dir / "article"
        assets_dir = out_dir / "assets"
        assets_dir.mkdir(parents=True)
        if create_assets:
            (assets_dir / "cover.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            (assets_dir / "fig2.png").write_bytes(b"\x89PNG\r\n\x1a\n")

        note_md = note_dir / "note.md"
        note_md.write_text(
            "---\n"
            "schema_version: 2\n"
            "title: 单源编译长文实测\n"
            "slug: sample-essay\n"
            "date: 2026-12-25\n"
            "format: 长文\n"
            "tags: [AI工具, Skill, 长文工作流]\n"
            "---\n\n"
            "# 发布说明\n"
            "这是一段给小红书长文发布页准备的纯文本摘要，用于验证单源编译输出 chunks.json 的发布说明字段与正文同步。\n\n"
            "# 正文\n"
            "开篇第一段，包含 **粗体重点** 和普通文字，还有需要转义的 A < B & C > D。\n\n"
            "【配图1：cover.jpg — 封面概念图】\n\n"
            "## 二级标题拆解\n\n"
            "> 这是一段一手引用，用于验证 blockquote 渲染。\n\n"
            "### 三级小节应降级为粗体段落\n\n"
            "- 无序要点一\n"
            "- 无序要点二\n\n"
            "1. 有序步骤一\n"
            "2. 有序步骤二\n\n"
            "---\n\n"
            "![第二张实证截图](assets/fig2.png)\n\n"
            "收尾段落，引用 `note.md` 和 [官方说明](https://example.com/spec)。\n",
            encoding="utf-8",
        )
        return note_md, out_dir

    def test_compiles_article_semantic_html_and_chunks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            note_md, out_dir = self._make_sample_long_note(Path(tmp), create_assets=True)
            result = self.build_article.build_article(note_md, out_dir=out_dir)

            article_html = out_dir / "article.html"
            semantic_html = out_dir / "semantic.html"
            chunks_json = out_dir / "chunks.json"

            self.assertTrue(article_html.is_file())
            self.assertTrue(semantic_html.is_file())
            self.assertTrue(chunks_json.is_file())

            preview_text = article_html.read_text(encoding="utf-8")
            self.assertIn("单源编译长文实测", preview_text)
            self.assertIn("cover.jpg", preview_text)
            self.assertIn("fig2.png", preview_text)

            sem_text = semantic_html.read_text(encoding="utf-8")
            inspector = _SemanticHTMLInspector()
            inspector.feed(sem_text)

            disallowed_tags = set(inspector.tags) - ALLOWED_SEMANTIC_TAGS
            self.assertEqual(
                disallowed_tags,
                set(),
                f"semantic.html contains disallowed tags: {disallowed_tags}",
            )
            self.assertEqual(
                inspector.attrs_found,
                [],
                f"semantic.html must have ZERO attributes (style=/class=/etc.): {inspector.attrs_found}",
            )
            for forbidden in ("<style", "<script", "<table", "<img", "style=", "class="):
                self.assertNotIn(forbidden, sem_text.lower())

            for expected_tag in ("p", "h2", "blockquote", "ul", "ol", "li", "strong"):
                self.assertIn(expected_tag, inspector.tags)
            image_comments = [c for c in inspector.comments if c.startswith("IMAGE:")]
            self.assertEqual(len(image_comments), 2, f"Expected 2 IMAGE comments, got: {inspector.comments}")

            chunks = json.loads(chunks_json.read_text(encoding="utf-8"))
            self.assertEqual(chunks["title"], "单源编译长文实测")
            self.assertIn("单源编译输出", chunks["publish_note"])
            self.assertEqual(chunks["tags"], ["AI工具", "Skill", "长文工作流"])
            self.assertEqual(chunks["missing_assets"], [])

            step_types = [s["type"] for s in chunks["steps"]]
            self.assertEqual(
                step_types,
                ["html_chunk", "upload_image", "html_chunk", "upload_image", "html_chunk"],
            )
            img_steps = [s for s in chunks["steps"] if s["type"] == "upload_image"]
            self.assertTrue(img_steps[0]["file"].endswith("cover.jpg"))
            self.assertIn("封面概念图", img_steps[0]["caption"])
            self.assertTrue(img_steps[0]["exists"])
            self.assertTrue(img_steps[1]["file"].endswith("fig2.png"))
            self.assertIn("第二张实证截图", img_steps[1]["caption"])
            self.assertTrue(img_steps[1]["exists"])
            self.assertIsInstance(result, dict)
            self.assertTrue(result["ok"])

    def test_missing_assets_cli_exit_code_and_allow_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            note_md, out_dir = self._make_sample_long_note(Path(tmp), create_assets=False)

            p_fail = subprocess.run(
                [sys.executable, str(BUILD_ARTICLE_PATH), str(note_md), "--out-dir", str(out_dir)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_fail.returncode, 1, p_fail.stdout + p_fail.stderr)

            p_allow = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_ARTICLE_PATH),
                    str(note_md),
                    "--out-dir",
                    str(out_dir),
                    "--allow-missing-assets",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_allow.returncode, 0, p_allow.stdout + p_allow.stderr)
            chunks = json.loads((out_dir / "chunks.json").read_text(encoding="utf-8"))
            self.assertEqual(len(chunks["missing_assets"]), 2)


class BuildCardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build_cards = _load_module("xhs_build_cards", BUILD_CARDS_PATH)

    def test_supported_themes_and_find_chrome(self) -> None:
        expected = {
            "editorial",
            "vintage",
            "receipt",
            "matrix",
            "bulletin",
            "paper",
            "mechanical-manuscript",
        }
        self.assertTrue(expected.issubset(set(self.build_cards.SUPPORTED_THEMES)))

        chrome = self.build_cards.find_chrome()
        if chrome is not None:
            self.assertIsInstance(chrome, str)
            self.assertTrue(Path(chrome).exists(), f"find_chrome returned missing path: {chrome}")

    def test_load_spec_sample_and_validation(self) -> None:
        self.assertTrue(SAMPLE_SPEC_PATH.is_file(), f"Missing {SAMPLE_SPEC_PATH}")
        spec = self.build_cards.load_spec(SAMPLE_SPEC_PATH)
        self.assertEqual(spec["theme"], "editorial")
        self.assertEqual(spec["badge"], "你的署名 · 你的系列 #1")
        self.assertEqual((spec["width"], spec["height"], spec["scale"]), (1080, 1440, 2))
        self.assertGreaterEqual(len(spec["cards"]), 2)

        with tempfile.TemporaryDirectory() as tmp:
            bad_spec = Path(tmp) / "bad.json"
            bad_spec.write_text(json.dumps({"theme": "nonexistent", "cards": [{"id": "P1"}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.build_cards.load_spec(bad_spec)

    def test_resolve_theme_assets_builtin_and_mechanical_fallback(self) -> None:
        for theme in ("editorial", "vintage", "receipt", "matrix", "bulletin", "paper"):
            with self.subTest(theme=theme):
                css, decor, extra_bg = self.build_cards.resolve_theme_assets(theme, CARD_TEMPLATE_DIR)
                self.assertIn(".card", css)
                self.assertIsInstance(decor, str)
                self.assertIsNone(extra_bg)

        # In standalone public distributions without large card-themes assets,
        # mechanical-manuscript must cleanly degrade to pure-CSS fallback.
        with tempfile.TemporaryDirectory() as tmp:
            isolated_tpl = Path(tmp) / "assets" / "card-template"
            isolated_tpl.mkdir(parents=True)
            css, decor, extra_bg = self.build_cards.resolve_theme_assets(
                "mechanical-manuscript", isolated_tpl
            )
            self.assertEqual(css, self.build_cards.MECHANICAL_FALLBACK_CSS)
            self.assertEqual(decor, "")
            self.assertIsNone(extra_bg)
            self.assertIn(".card", css)

    def test_render_card_html_title_off_and_badge_handling(self) -> None:
        spec = self.build_cards.load_spec(SAMPLE_SPEC_PATH)
        css, decor, _ = self.build_cards.resolve_theme_assets("editorial", CARD_TEMPLATE_DIR)
        cover = spec["cards"][0]

        html_normal = self.build_cards.render_card_html(
            cover,
            css,
            decor,
            "editorial",
            spec["badge"],
            title_off=False,
            base_dir=SAMPLE_SPEC_PATH.parent,
        )
        html_title_off = self.build_cards.render_card_html(
            cover,
            css,
            decor,
            "editorial",
            spec["badge"],
            title_off=True,
            base_dir=SAMPLE_SPEC_PATH.parent,
        )
        self.assertIn("class='card'", html_normal)
        self.assertNotIn("card title-off", html_normal)
        self.assertIn("class='card title-off'", html_title_off)
        self.assertIn("你的署名 · 你的系列 #1", html_normal)

        # Per-card empty badge suppresses automatic badge injection
        no_badge_card = dict(spec["cards"][1], badge="")
        html_no_badge = self.build_cards.render_card_html(
            no_badge_card,
            css,
            decor,
            "editorial",
            spec["badge"],
            base_dir=SAMPLE_SPEC_PATH.parent,
        )
        self.assertNotIn("class='badge'", html_no_badge)

        # Receipt theme wraps content inside .slip container
        r_css, r_decor, _ = self.build_cards.resolve_theme_assets("receipt", CARD_TEMPLATE_DIR)
        html_receipt = self.build_cards.render_card_html(
            cover,
            r_css,
            r_decor,
            "receipt",
            spec["badge"],
            base_dir=SAMPLE_SPEC_PATH.parent,
        )
        self.assertIn("<div class='slip'>", html_receipt)

    def test_read_png_dimensions_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png_path = Path(tmp) / "synthetic.png"
            header = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1080, 1440)
            png_path.write_bytes(header + b"\x00" * 16)
            self.assertEqual(self.build_cards.read_png_dimensions(png_path), (1080, 1440))

            bad_path = Path(tmp) / "not.png"
            bad_path.write_bytes(b"not a png file at all!")
            with self.assertRaises(ValueError):
                self.build_cards.read_png_dimensions(bad_path)

    def test_sample_spec_dry_run_api_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            summary = self.build_cards.build_from_spec(
                SAMPLE_SPEC_PATH,
                out_dir=Path(tmp),
                theme_override="editorial",
                title_off=True,
                dry_run=True,
            )
            self.assertTrue(summary["dry_run"])
            self.assertEqual(summary["theme"], "editorial")
            self.assertEqual(summary["failed"], 0)
            self.assertEqual(summary["passed"], summary["total"])
            self.assertIn("title_off_file", summary["cards"][0])

            # Mechanical-manuscript fallback also succeeds cleanly in --dry-run
            mm_summary = self.build_cards.build_from_spec(
                SAMPLE_SPEC_PATH,
                out_dir=Path(tmp),
                theme_override="mechanical-manuscript",
                only=["P1"],
                dry_run=True,
            )
            self.assertEqual(mm_summary["total"], 1)
            self.assertEqual(mm_summary["theme"], "mechanical-manuscript")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_CARDS_PATH),
                    "--spec",
                    str(SAMPLE_SPEC_PATH),
                    "--out",
                    tmp,
                    "--theme",
                    "editorial",
                    "--title-off",
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("[dry-run]", proc.stdout)

    def test_end_to_end_chrome_render_qa_and_contact_sheet(self) -> None:
        if os.environ.get("CI") and not os.environ.get("CHROME_BIN"):
            self.skipTest("Skipping live headless Chrome screenshot in CI unless CHROME_BIN is set")

        chrome = self.build_cards.find_chrome()
        if not chrome:
            self.skipTest("Headless Chrome/Chromium not installed in this environment")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_CARDS_PATH),
                    "--spec",
                    str(SAMPLE_SPEC_PATH),
                    "--out",
                    str(out_dir),
                    "--title-off",
                    "--chrome",
                    chrome,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

            spec = self.build_cards.load_spec(SAMPLE_SPEC_PATH)
            first_id = spec["cards"][0]["id"]
            p1 = out_dir / f"{first_id}.png"
            p1_title_off = out_dir / f"{first_id}-title-off.png"
            qa_path = out_dir / "qa.json"
            sheet_path = out_dir / "contact_sheet.png"

            self.assertTrue(p1.is_file(), f"Missing {p1}")
            self.assertTrue(p1_title_off.is_file(), f"Missing {p1_title_off}")
            self.assertTrue(qa_path.is_file(), f"Missing {qa_path}")
            self.assertTrue(sheet_path.is_file(), f"Missing {sheet_path}")

            self.assertEqual(self.build_cards.read_png_dimensions(p1), (1080, 1440))
            self.assertEqual(self.build_cards.read_png_dimensions(p1_title_off), (1080, 1440))

            qa = json.loads(qa_path.read_text(encoding="utf-8"))
            self.assertEqual(qa["theme"], "editorial")
            self.assertEqual(qa["failed"], 0, json.dumps(qa, ensure_ascii=False, indent=2))
            self.assertEqual(qa["passed"], qa["total"])
            self.assertGreaterEqual(qa["total"], 2)
            for card_qa in qa["cards"]:
                self.assertEqual((card_qa["width"], card_qa["height"]), (1080, 1440))
                self.assertTrue(card_qa["dimensions_ok"])
                self.assertTrue(card_qa["passed"], card_qa)

            sheet_w, sheet_h = self.build_cards.read_png_dimensions(sheet_path)
            self.assertGreater(sheet_w, 0)
            self.assertGreater(sheet_h, 0)


if __name__ == "__main__":
    unittest.main()

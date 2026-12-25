#!/usr/bin/env python3
"""
丹青 v2 · 长文单源编译器（100% Python 3 stdlib）

从单源 `posts/<slug>/note.md` 确定性编译三份下游产物，消除 note.md ↔ article.html 漂移：
  1. article.html    — 完整带样式本地审阅页（max-width: 720px，含 <figure>/<img>/<figcaption>）
  2. semantic.html   — 严格 ProseMirror 安全片段（仅 p/h2/blockquote/ul/ol/li/strong/br + IMAGE 注释）
  3. chunks.json     — 给浏览器入稿的分块步骤表（html_chunk 与 upload_image 交替）
  4. article-preview.png（可选，仅传入 --preview-png 时用无头 Chrome 渲染）
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ALLOWED_PROSEMIRROR_TAGS = frozenset(
    {"p", "h2", "blockquote", "ul", "ol", "li", "strong", "br"}
)

_IMAGE_BRACKET_RE = re.compile(r"^【配图\d*\s*[：:]\s*(.+?)】\s*$")
_IMAGE_MD_RE = re.compile(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)\s*$')
_HR_RE = re.compile(r"^\s*(?:---+|\*\*\*+|___+)\s*$")
_H1_RE = re.compile(r"^#\s+(.+?)\s*$")
_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_H3_PLUS_RE = re.compile(r"^#{3,6}\s+(.+?)\s*$")
_UL_RE = re.compile(r"^\s*[-*]\s+(.+?)\s*$")
_OL_RE = re.compile(r"^\s*\d+[.)]\s+(.+?)\s*$")
_QUOTE_RE = re.compile(r"^\s*>\s?(.*)$")


def _strip_inline_comment(value: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or value[idx - 1].isspace():
                return value[:idx].rstrip()
    return value.strip()


def _unquote(value: str) -> str:
    v = value.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v


def _parse_scalar(raw: str) -> Any:
    v = _strip_inline_comment(raw)
    if v in ("", "null", "Null", "NULL", "~"):
        return None
    if v in ("true", "True", "TRUE"):
        return True
    if v in ("false", "False", "FALSE"):
        return False
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [_unquote(part.strip()) for part in inner.split(",") if part.strip()]
    return _unquote(v)


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    data: dict[str, Any] = {}
    current_key: str | None = None
    for line in fm_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if line.startswith((" ", "\t")) and current_key is not None:
            if stripped.startswith("- "):
                item = _parse_scalar(stripped[2:])
                if not isinstance(data.get(current_key), list):
                    data[current_key] = []
                data[current_key].append(item)
            elif ":" in stripped:
                sub_k, _, sub_v = stripped.partition(":")
                if not isinstance(data.get(current_key), dict):
                    data[current_key] = {}
                data[current_key][sub_k.strip()] = _parse_scalar(sub_v)
            continue

        if ":" in line:
            key, _, val_raw = line.partition(":")
            key = key.strip()
            cleaned = _strip_inline_comment(val_raw)
            if cleaned == "":
                data[key] = None
                current_key = key
            else:
                data[key] = _parse_scalar(val_raw)
                current_key = key
    return data, body


def _clean_section_bounds(text: str) -> str:
    lines = text.strip().splitlines()
    while lines and (not lines[0].strip() or _HR_RE.match(lines[0])):
        lines.pop(0)
    while lines and (not lines[-1].strip() or _HR_RE.match(lines[-1])):
        lines.pop()
    return "\n".join(lines).strip()


def _strip_hashtag_footer(text: str) -> str:
    lines = text.strip().splitlines()
    while lines and re.match(r"^(?:#[^\s#]+\s*)+$", lines[-1].strip()):
        lines.pop()
        while lines and not lines[-1].strip():
            lines.pop()
    return "\n".join(lines).strip()


def parse_note_sections(text: str) -> dict[str, Any]:
    """Extract frontmatter title/tags plus `# 正文` and `# 发布说明` sections from note.md."""
    fm, body = _parse_frontmatter(text)

    sections: dict[str, str] = {}
    current_heading: str | None = None
    buf: list[str] = []

    def _flush() -> None:
        if current_heading is not None:
            sections[current_heading] = _clean_section_bounds("\n".join(buf))

    for line in body.splitlines():
        m = _H1_RE.match(line)
        if m:
            _flush()
            current_heading = m.group(1).strip()
            buf = []
        else:
            buf.append(line)
    _flush()

    def _pick_section(exact: str, prefixes: tuple[str, ...]) -> str:
        if exact in sections:
            return sections[exact]
        for heading, content in sections.items():
            if any(heading.startswith(prefix) for prefix in prefixes):
                return content
        return ""

    body_md = _pick_section("正文", ("正文", "长文正文"))
    if not body_md and not sections:
        body_md = _clean_section_bounds(body)

    publish_note_raw = _pick_section("发布说明", ("发布说明",))
    publish_note = _strip_hashtag_footer(publish_note_raw)

    raw_tags = fm.get("tags")
    tags: list[str] = []
    if isinstance(raw_tags, list):
        tags = [str(t).strip().lstrip("#") for t in raw_tags if str(t).strip()]
    elif isinstance(raw_tags, str) and raw_tags.strip():
        tags = [t.strip().lstrip("#") for t in re.split(r"[,，\s]+", raw_tags) if t.strip()]

    title = str(fm.get("title") or "").strip()

    return {
        "title": title,
        "tags": tags,
        "body_md": body_md,
        "publish_note": publish_note,
        "frontmatter": fm,
        "sections": sections,
    }


def _render_inline(text: str, *, prosemirror: bool) -> str:
    """Convert inline Markdown (**bold**, `code`, [label](url), *italic*) safely."""
    placeholders: list[str] = []

    def _stash(fragment: str) -> str:
        idx = len(placeholders)
        placeholders.append(fragment)
        return f"\x00PH{idx}\x00"

    # 1. Inline code first so contents are never parsed as bold/links
    def _code_repl(match: re.Match[str]) -> str:
        code_escaped = html_lib.escape(match.group(1), quote=False)
        if prosemirror:
            return _stash(code_escaped)
        return _stash(f"<code>{code_escaped}</code>")

    working = re.sub(r"`([^`\n]+)`", _code_repl, text)

    # 2. Markdown links [label](url)
    def _link_repl(match: re.Match[str]) -> str:
        label = html_lib.escape(match.group(1).strip(), quote=False)
        url = html_lib.escape(match.group(2).strip(), quote=False)
        if prosemirror:
            if not url or url == label:
                return _stash(label)
            return _stash(f"{label}（{url}）")
        return _stash(f"{label}（{url}）" if url and url != label else label)

    working = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", _link_repl, working)

    # 3. Escape remaining HTML special characters
    working = html_lib.escape(working, quote=False)

    # 4. Bold **text**
    working = re.sub(
        r"\*\*([^\n*]+?)\*\*",
        lambda m: _stash(f"<strong>{m.group(1)}</strong>"),
        working,
    )

    # 5. Single-asterisk italic *text* (ProseMirror allowlist excludes <em>, so strip markers)
    def _italic_repl(match: re.Match[str]) -> str:
        inner = match.group(1)
        if prosemirror:
            return _stash(inner)
        return _stash(f"<em>{inner}</em>")

    working = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", _italic_repl, working)

    # Restore placeholders
    for idx, fragment in enumerate(placeholders):
        working = working.replace(f"\x00PH{idx}\x00", fragment)
    return working


def _parse_image_marker(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    m_bracket = _IMAGE_BRACKET_RE.match(stripped)
    if m_bracket:
        payload = m_bracket.group(1).strip()
        # Split on em-dash / en-dash / pipe / spaced hyphen (never hyphen inside filenames)
        parts = re.split(r"\s*(?:—|–|\|)\s*|\s+-\s+", payload, maxsplit=1)
        raw_file = parts[0].strip()
        caption = parts[1].strip() if len(parts) > 1 else ""
        return raw_file, caption

    m_md = _IMAGE_MD_RE.match(stripped)
    if m_md:
        caption = (m_md.group(1) or m_md.group(3) or "").strip()
        raw_file = m_md.group(2).strip()
        return raw_file, caption

    return None


def _resolve_image_asset(
    raw_file: str,
    assets_dir: Path,
    extra_search_dirs: list[Path] | None = None,
) -> tuple[str, Path, bool]:
    cleaned = raw_file.strip().replace("\\", "/")
    if cleaned.startswith("./"):
        cleaned = cleaned[2:]

    if cleaned.startswith("assets/"):
        rel_file = cleaned
        bare_name = cleaned[len("assets/") :]
    else:
        rel_file = f"assets/{cleaned}" if not Path(cleaned).is_absolute() else cleaned
        bare_name = cleaned

    candidates: list[Path] = []
    if Path(cleaned).is_absolute():
        candidates.append(Path(cleaned))
    else:
        if cleaned.startswith("assets/") and assets_dir.name == "assets":
            candidates.append(assets_dir.parent / cleaned)
        candidates.append(assets_dir / bare_name)
        candidates.append(assets_dir / cleaned)
        if extra_search_dirs:
            for d in extra_search_dirs:
                candidates.append(d / bare_name)
                candidates.append(d / cleaned)

    primary = candidates[0].resolve() if candidates else (assets_dir / bare_name).resolve()
    for cand in candidates:
        if cand.is_file():
            return rel_file, cand.resolve(), True
    return rel_file, primary, False


def _html_to_plain(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.IGNORECASE)
    text = re.sub(r"</(?:p|h2|blockquote|li|ul|ol)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html_lib.unescape(text)
    lines = [line.rstrip() for line in text.splitlines()]
    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return collapsed.strip()


def _parse_markdown_blocks(md_text: str) -> list[dict[str, Any]]:
    """Parse Markdown into ordered block records (text blocks + image markers)."""
    blocks: list[dict[str, Any]] = []
    lines = md_text.splitlines()
    n = len(lines)
    i = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped or _HR_RE.match(line):
            i += 1
            continue

        img = _parse_image_marker(line)
        if img is not None:
            raw_file, caption = img
            blocks.append({"kind": "image", "raw_file": raw_file, "caption": caption})
            i += 1
            continue

        m_h2 = _H2_RE.match(stripped)
        if m_h2:
            blocks.append({"kind": "h2", "text": m_h2.group(1).strip()})
            i += 1
            continue

        m_h3 = _H3_PLUS_RE.match(stripped)
        if m_h3:
            blocks.append({"kind": "h3", "text": m_h3.group(1).strip()})
            i += 1
            continue

        if _QUOTE_RE.match(line):
            q_paras: list[list[str]] = [[]]
            while i < n and _QUOTE_RE.match(lines[i]):
                q_line = _QUOTE_RE.match(lines[i]).group(1).strip()  # type: ignore[union-attr]
                if q_line == "":
                    if q_paras[-1]:
                        q_paras.append([])
                else:
                    q_paras[-1].append(q_line)
                i += 1
            cleaned_paras = [p for p in q_paras if p]
            if cleaned_paras:
                blocks.append({"kind": "blockquote", "paragraphs": cleaned_paras})
            continue

        if _UL_RE.match(line):
            items: list[str] = []
            while i < n:
                m_ul = _UL_RE.match(lines[i])
                if not m_ul:
                    break
                items.append(m_ul.group(1).strip())
                i += 1
            blocks.append({"kind": "ul", "items": items})
            continue

        if _OL_RE.match(line):
            items = []
            while i < n:
                m_ol = _OL_RE.match(lines[i])
                if not m_ol:
                    break
                items.append(m_ol.group(1).strip())
                i += 1
            blocks.append({"kind": "ol", "items": items})
            continue

        # Paragraph: collect consecutive regular lines
        para_lines: list[str] = []
        while i < n:
            cur = lines[i]
            cur_s = cur.strip()
            if (
                not cur_s
                or _HR_RE.match(cur)
                or _parse_image_marker(cur) is not None
                or _H2_RE.match(cur_s)
                or _H3_PLUS_RE.match(cur_s)
                or _QUOTE_RE.match(cur)
                or _UL_RE.match(cur)
                or _OL_RE.match(cur)
            ):
                break
            para_lines.append(cur_s)
            i += 1
        if para_lines:
            blocks.append({"kind": "p", "lines": para_lines})

    return blocks


def _render_block(block: dict[str, Any], *, prosemirror: bool) -> str:
    kind = block["kind"]
    if kind == "h2":
        return f"<h2>{_render_inline(block['text'], prosemirror=prosemirror)}</h2>"
    if kind == "h3":
        return f"<p><strong>{_render_inline(block['text'], prosemirror=prosemirror)}</strong></p>"
    if kind == "blockquote":
        inner = "".join(
            f"<p>{'<br>'.join(_render_inline(ln, prosemirror=prosemirror) for ln in para)}</p>"
            for para in block["paragraphs"]
        )
        return f"<blockquote>{inner}</blockquote>"
    if kind == "ul":
        lis = "".join(
            f"<li>{_render_inline(item, prosemirror=prosemirror)}</li>"
            for item in block["items"]
        )
        return f"<ul>{lis}</ul>"
    if kind == "ol":
        lis = "".join(
            f"<li>{_render_inline(item, prosemirror=prosemirror)}</li>"
            for item in block["items"]
        )
        return f"<ol>{lis}</ol>"
    if kind == "p":
        inner = "<br>".join(
            _render_inline(ln, prosemirror=prosemirror) for ln in block["lines"]
        )
        return f"<p>{inner}</p>"
    raise ValueError(f"Unsupported block kind: {kind}")


def _assert_prosemirror_safe(fragment: str) -> None:
    """Defense-in-depth verification that semantic HTML emits ONLY ProseMirror-safe tags."""
    without_comments = re.sub(r"<!--.*?-->", "", fragment, flags=re.DOTALL)
    for m in re.finditer(r"<\s*(/?)\s*([a-zA-Z0-9]+)([^>]*)>", without_comments):
        closing, tag_name, attrs = m.group(1), m.group(2).lower(), m.group(3).strip()
        if tag_name not in ALLOWED_PROSEMIRROR_TAGS:
            raise AssertionError(f"Disallowed tag in semantic HTML: <{tag_name}>")
        if attrs and attrs != "/":
            raise AssertionError(
                f"Disallowed attribute on <{tag_name}> in semantic HTML: {attrs!r}"
            )


def compile_markdown_to_steps(
    md_text: str,
    assets_dir: Path | str,
    *,
    extra_search_dirs: list[Path] | None = None,
) -> list[dict[str, Any]]:
    """Compile Markdown body into alternating ProseMirror `html_chunk` and `upload_image` steps."""
    assets_path = Path(assets_dir)
    blocks = _parse_markdown_blocks(md_text)

    steps: list[dict[str, Any]] = []
    chunk_html_parts: list[str] = []

    def _flush_chunk() -> None:
        if not chunk_html_parts:
            return
        chunk_html = "\n".join(chunk_html_parts)
        _assert_prosemirror_safe(chunk_html)
        steps.append(
            {
                "step": len(steps) + 1,
                "type": "html_chunk",
                "html": chunk_html,
                "plain": _html_to_plain(chunk_html),
            }
        )
        chunk_html_parts.clear()

    for block in blocks:
        if block["kind"] == "image":
            _flush_chunk()
            rel_file, abs_path, exists = _resolve_image_asset(
                block["raw_file"], assets_path, extra_search_dirs=extra_search_dirs
            )
            steps.append(
                {
                    "step": len(steps) + 1,
                    "type": "upload_image",
                    "file": rel_file,
                    "abs_path": str(abs_path),
                    "caption": block["caption"],
                    "exists": exists,
                }
            )
        else:
            chunk_html_parts.append(_render_block(block, prosemirror=True))

    _flush_chunk()
    return steps


def _render_preview_article_html(
    title: str,
    blocks: list[dict[str, Any]],
    assets_dir: Path,
    out_path: Path,
    extra_search_dirs: list[Path] | None = None,
) -> str:
    body_parts: list[str] = []
    if title:
        body_parts.append(f"    <h1>{html_lib.escape(title, quote=False)}</h1>")

    for block in blocks:
        if block["kind"] == "image":
            rel_file, abs_path, exists = _resolve_image_asset(
                block["raw_file"], assets_dir, extra_search_dirs=extra_search_dirs
            )
            img_src = rel_file
            if exists:
                try:
                    img_src = abs_path.relative_to(out_path.resolve()).as_posix()
                except ValueError:
                    img_src = abs_path.as_uri()
            alt = html_lib.escape(block["caption"] or Path(rel_file).stem, quote=True)
            fig_lines = [
                "    <figure>",
                f'      <img src="{html_lib.escape(img_src, quote=True)}" alt="{alt}" />',
            ]
            if block["caption"]:
                fig_lines.append(
                    f"      <figcaption>{html_lib.escape(block['caption'], quote=False)}</figcaption>"
                )
            fig_lines.append("    </figure>")
            body_parts.append("\n".join(fig_lines))
        else:
            body_parts.append("    " + _render_block(block, prosemirror=False))

    safe_title = html_lib.escape(title or "长文预览", quote=False)
    body_joined = "\n\n".join(body_parts)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    body {{
      max-width: 720px;
      margin: 40px auto;
      padding: 0 20px 64px;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif;
      line-height: 1.85;
      color: #1f2328;
      background: #ffffff;
      -webkit-font-smoothing: antialiased;
    }}
    h1 {{ font-size: 28px; line-height: 1.35; margin-bottom: 20px; letter-spacing: -0.02em; }}
    h2 {{ font-size: 20px; line-height: 1.45; margin: 32px 0 12px; }}
    p {{ margin: 14px 0; font-size: 16px; }}
    blockquote {{
      margin: 20px 0;
      padding: 12px 16px;
      border-left: 3px solid #0071e3;
      background: #f5f5f7;
      color: #333;
      border-radius: 0 6px 6px 0;
    }}
    blockquote p {{ margin: 6px 0; }}
    ul, ol {{ padding-left: 22px; margin: 14px 0; }}
    li {{ margin: 8px 0; font-size: 16px; }}
    code {{
      font-family: "SF Mono", Menlo, monospace;
      font-size: 14px;
      background: #f5f5f7;
      padding: 2px 5px;
      border-radius: 4px;
    }}
    figure {{ margin: 24px 0; }}
    img {{ width: 100%; height: auto; border-radius: 8px; display: block; }}
    figcaption {{ font-size: 13px; color: #6e6e73; margin-top: 8px; }}
  </style>
</head>
<body>
  <article>
{body_joined}
  </article>
</body>
</html>
"""


def _render_semantic_html(steps: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for step in steps:
        if step["type"] == "html_chunk":
            parts.append(step["html"])
        elif step["type"] == "upload_image":
            caption = step["caption"].replace("--", "—").strip()
            if caption:
                parts.append(f"<!-- IMAGE: {step['file']} | {caption} -->")
            else:
                parts.append(f"<!-- IMAGE: {step['file']} -->")
    semantic = "\n\n".join(parts) + ("\n" if parts else "")
    _assert_prosemirror_safe(semantic)
    return semantic


def _find_chrome(explicit: str | None = None) -> str | None:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    for env_key in ("DANQING_CHROME", "CHROME_BIN"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(val)
    for exe in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge"):
        found = shutil.which(exe)
        if found:
            candidates.append(found)
    candidates.extend(
        [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
        ]
    )
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def build_article(
    note_path: Path | str,
    out_dir: Path | str | None = None,
    preview_png: bool = False,
    allow_missing_assets: bool = False,
    chrome: str | None = None,
) -> dict[str, Any]:
    """Compile a long-article note.md into article.html, semantic.html, and chunks.json."""
    src_path = Path(note_path).resolve()
    if not src_path.is_file():
        raise FileNotFoundError(f"Note file not found: {src_path}")

    out_path = Path(out_dir).resolve() if out_dir is not None else (src_path.parent / "article")
    out_path.mkdir(parents=True, exist_ok=True)

    text = src_path.read_text(encoding="utf-8")
    parsed = parse_note_sections(text)

    assets_dir = out_path / "assets"
    extra_dirs = [
        src_path.parent / "article" / "assets",
        src_path.parent / "assets",
        src_path.parent,
    ]
    # Remove duplicates while preserving order
    seen: set[Path] = {assets_dir.resolve()}
    dedup_extra: list[Path] = []
    for d in extra_dirs:
        rd = d.resolve()
        if rd not in seen:
            seen.add(rd)
            dedup_extra.append(rd)

    steps = compile_markdown_to_steps(
        parsed["body_md"], assets_dir, extra_search_dirs=dedup_extra
    )
    blocks = _parse_markdown_blocks(parsed["body_md"])

    missing_assets = [
        s["file"] for s in steps if s["type"] == "upload_image" and not s["exists"]
    ]

    article_html = _render_preview_article_html(
        title=parsed["title"],
        blocks=blocks,
        assets_dir=assets_dir,
        out_path=out_path,
        extra_search_dirs=dedup_extra,
    )
    semantic_html = _render_semantic_html(steps)

    chunks_payload: dict[str, Any] = {
        "title": parsed["title"],
        "publish_note": parsed["publish_note"],
        "tags": parsed["tags"],
        "missing_assets": missing_assets,
        "steps": steps,
    }

    article_html_path = out_path / "article.html"
    semantic_html_path = out_path / "semantic.html"
    chunks_json_path = out_path / "chunks.json"

    article_html_path.write_text(article_html, encoding="utf-8")
    semantic_html_path.write_text(semantic_html, encoding="utf-8")
    chunks_json_path.write_text(
        json.dumps(chunks_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    preview_png_path: Path | None = None
    if preview_png:
        chrome_bin = _find_chrome(chrome)
        if not chrome_bin:
            raise RuntimeError(
                "Chrome/Chromium executable not found for --preview-png. Pass --chrome or set DANQING_CHROME."
            )
        preview_png_path = out_path / "article-preview.png"
        with tempfile.TemporaryDirectory(prefix="danqing-article-chrome-") as profile_dir:
            cmd = [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--disable-extensions",
                "--disable-crash-reporter",
                "--no-crash-upload",
                "--disable-sync",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={preview_png_path}",
                "--window-size=800,1200",
                "--force-device-scale-factor=2",
                article_html_path.resolve().as_uri(),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if not (preview_png_path.is_file() and preview_png_path.stat().st_size > 24):
            raise RuntimeError(
                f"Chrome failed rendering article preview PNG (exit {proc.returncode}): {proc.stderr.strip()}"
            )

    return {
        "title": parsed["title"],
        "publish_note": parsed["publish_note"],
        "tags": parsed["tags"],
        "missing_assets": missing_assets,
        "steps": steps,
        "out_dir": str(out_path),
        "article_html": str(article_html_path),
        "semantic_html": str(semantic_html_path),
        "chunks_json": str(chunks_json_path),
        "preview_png": str(preview_png_path) if preview_png_path else None,
        "ok": (len(missing_assets) == 0) or allow_missing_assets,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="丹青 v2 长文单源编译器（note.md → article.html + semantic.html + chunks.json）"
    )
    parser.add_argument("note", help="长文 note.md 路径")
    parser.add_argument(
        "--out-dir",
        help="输出目录（默认为 <note 所在目录>/article）",
    )
    parser.add_argument(
        "--preview-png",
        action="store_true",
        help="使用无头 Chrome 额外生成 article-preview.png",
    )
    parser.add_argument(
        "--allow-missing-assets",
        action="store_true",
        help="允许引用的配图文件暂不存在于磁盘（不返回退出码 1）",
    )
    parser.add_argument(
        "--chrome",
        help="显式指定 Chrome/Chromium 可执行文件路径（配合 --preview-png）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    try:
        result = build_article(
            note_path=args.note,
            out_dir=args.out_dir,
            preview_png=args.preview_png,
            allow_missing_assets=args.allow_missing_assets,
            chrome=args.chrome,
        )
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    html_chunks = sum(1 for s in result["steps"] if s["type"] == "html_chunk")
    img_steps = sum(1 for s in result["steps"] if s["type"] == "upload_image")
    print(
        f"Compiled: {result['title'] or '(untitled)'} | "
        f"steps={len(result['steps'])} ({html_chunks} html_chunk, {img_steps} upload_image) | "
        f"missing_assets={len(result['missing_assets'])}"
    )
    print(f"  article.html  -> {result['article_html']}")
    print(f"  semantic.html -> {result['semantic_html']}")
    print(f"  chunks.json   -> {result['chunks_json']}")
    if result["preview_png"]:
        print(f"  preview.png   -> {result['preview_png']}")

    if result["missing_assets"] and not args.allow_missing_assets:
        print(
            "Missing assets: " + ", ".join(result["missing_assets"]),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

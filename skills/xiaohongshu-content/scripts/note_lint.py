#!/usr/bin/env python3
"""Danqing v2 确定性预检器（Deterministic Preflight Linter）与历史笔记审计工具。

100% Python 3 标准库实现（零第三方依赖）。

用法：
  python3 scripts/note_lint.py <note.md> [more.md ...] [--strict] [--json]
  python3 scripts/note_lint.py --audit-posts <posts_dir> [--json]

退出码：
  0: 所有检查通过（--strict 下要求 0 errors 且 0 warnings）；--audit-posts 成功生成报告
  1: 至少一篇笔记未通过检查
  2: 参数错误或目标文件/目录不存在
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# §3.1 Canonical v2 Enums & Required Fields
# ---------------------------------------------------------------------------

VALID_STATUS = frozenset({
    "idea",
    "draft",
    "lint-passed",
    "prototyped",
    "scheduled",
    "published",
    "archived",
})

VALID_FORMAT = frozenset({
    "图片笔记",
    "演示视频与互动Demo",
    "长文",
})

VALID_ENGINE = frozenset({
    "搜索",
    "推荐",
    "双",
})

VALID_TRACK = frozenset({
    "博主号",
    "产品服务号",
})

VALID_VOICE_PROFILE = frozenset({
    "实操利他体",
    "同行洞察体",
    "严肃叙事体",
})

VALID_DELIVERABLE_TYPE = frozenset({
    "prompt",
    "skill",
    "template",
    "checklist",
    "demo-tool",
    "teardown",
    "comparison",
    "essay",
})

VALID_DUAL_IMPULSE = frozenset({
    "想要",
    "想做",
    "双重",
})

VALID_FUNNEL_LAYERS = frozenset({
    "L1_审美",
    "L2_大IP或强主体",
    "L3_节点或热点",
    "L4_可玩或即用交付物",
    "L5_平台活动或小工具入口",
    "L6_同款或复现路径",
    "L7_合规涨粉或追更钩子",
})

VALID_THEMES = frozenset({
    "editorial",
    "vintage",
    "receipt",
    "matrix",
    "bulletin",
    "paper",
    "mechanical-manuscript",
})

VALID_COMPLIANCE_CHECK = frozenset({
    "pass",
    "blocked",
})

REQUIRED_V2_FIELDS = (
    "schema_version",
    "title",
    "slug",
    "date",
    "status",
    "format",
    "engine",
    "track",
    "voice_profile",
    "deliverable",
    "dual_impulse",
    "funnel_layers",
    "compliance_check",
    "source",
    "tags",
)

REQUIRED_H1_SECTIONS = (
    "选题与利他体检",
    "三槽位钩子封装",
    "正文",
    "视觉与制作",
    "复盘",
)

REQUIRED_H2_SECTIONS = (
    "非共识与双源依据",
    "正文兑现审计",
    "标题与开头",
    "正文结尾钩子",
    "评论区置顶文案",
)

# ---------------------------------------------------------------------------
# Compliance, Brand, Placeholder, Deliverable, Voice & AI Slop Patterns
# ---------------------------------------------------------------------------

OVERSEAS_PATTERNS = (
    re.compile(
        r"(?:翻墙|科学上网|魔法上网|梯子|机场节点|机场订阅|clash\s*订阅|v2ray|shadowsocks|trojan\s*节点|ssr\s*节点|\bvpn\b)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:美区|日区|港区|外区|海外|境外|土耳其区|尼日利亚区|印度区)\s*(?:apple\s*id|id|账号|帐号|礼品卡|充值|代充|订阅教程|付费教程|下载教程)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:苹果|apple|itunes|google\s*play)\s*礼品卡",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:礼品卡|虚拟卡|野卡|wildcard|depay|dupay|代充|拼车|合租)\s*(?:充值|订阅|购买|付款|开通|教程|买|开)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:充值|订阅|开通|购买)\s*(?:礼品卡|虚拟卡|野卡|美区|海外账号|境外账号)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:境外软件|海外软件)\s*(?:账号|帐号|下载|获取|交易|购买)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:跨区)\s*(?:购买|充值|订阅|礼品卡)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:如何|怎么|教你)\s*(?:注册|获取|购买|下载)\s*(?:境外|海外|美区)",
        re.IGNORECASE,
    ),
)

INDUCEMENT_PATTERNS = (
    re.compile(r"先\s*(?:关注|关柱|关主|gz|guan\s*zhu|关\s*注)", re.IGNORECASE),
    re.compile(
        r"(?:关注|关柱|关主|guan\s*zhu|关\s*注).{0,10}(?:才发|才能发|后发|私信发|发你|发过去|领资料|领取|获取)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:私信|后台|评论区?扣\d+).{0,10}(?:领资料|加微|加v|vx|wx)",
        re.IGNORECASE,
    ),
    re.compile(r"(?:互关|必回关|关注必回)", re.IGNORECASE),
)

OFFPLATFORM_PATTERNS = (
    re.compile(r"https?://\S+", re.IGNORECASE),
    re.compile(r"\bwww\.[a-z0-9.-]+\.[a-z]{2,}", re.IGNORECASE),
    re.compile(r"\b(?:github|gitee)\.com(?:/\S*)?", re.IGNORECASE),
    re.compile(
        r"(?:去|上|在|到|搜)\s*(?:github|gitee)|(?:github|gitee)\s*(?:搜|搜索|下载|克隆|仓库|开源地址)|某\s*hub\s*(?:搜|搜索|下载|找)",
        re.IGNORECASE,
    ),
)

BRAND_WORD_RE = re.compile(r"(?:丹青|\bdanqing\b)", re.IGNORECASE)
BRAND_NEGATION_PREFIX_RE = re.compile(
    r"(?:不许|不要|禁止|不可|不得|切勿|严禁|避免|绝不|不能|不带|不含|不印|不写|不加|不放|别写|别印|别放|别带|去掉|去除|删除|非|无)",
    re.IGNORECASE,
)
BRAND_PATH_RE = re.compile(
    r"(?:[A-Za-z0-9_.-]+/danqing(?:/[A-Za-z0-9_./-]*)?|/danqing(?:/[A-Za-z0-9_./-]*)?)",
    re.IGNORECASE,
)

PLACEHOLDER_RE = re.compile(r"(?i:\[\[check\]\])|〖占位|TODO\s*:|\bTBD\b")

IMMEDIATE_DELIVERY_RE = re.compile(
    r"(?:评论区领取|链接在置顶|直接拿走|现在就能领|点这里领|私信发你)"
)

AI_SLOP_PHRASES = (
    "综上所述",
    "总而言之",
    "值得注意的是",
    "在当今",
    "赋能",
    "助力",
    "价值闭环",
    "底层逻辑",
    "降本增效",
    "深入探讨",
    "揭秘",
    "不仅如此",
    "愿我们",
    "奠定坚实基础",
    "让我们一起来看看",
)

MODE26_BOLD_COLON_RE = re.compile(r"\*\*[^*\n]{2,8}\*\*[：:]")

DASH_LIMITS = {
    "实操利他体": 3,
    "同行洞察体": 1,
    "严肃叙事体": 4,
}

# Match single emojis or ZWJ emoji sequences without matching CJK, normal arrows (→), or ①②③
_EMOJI_ATOM = (
    r"(?:"
    r"[\U0001F1E6-\U0001F1FF]{2}"
    r"|[0-9#*]\ufe0f?\u20e3"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF\u231A-\u231B\u23E9-\u23FA]\ufe0f?"
    r")"
)
EMOJI_RE = re.compile(rf"{_EMOJI_ATOM}(?:\u200d{_EMOJI_ATOM})*")

HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
MD_IMAGE_PREFIX_RE = re.compile(r"!\[")
POST_DIR_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")

METRICS_VALUE_KEYS = frozenset({
    "观看",
    "赞",
    "收藏",
    "评论",
    "分享",
    "净涨粉",
    "views",
    "likes",
    "favorites",
    "collects",
    "comments",
    "shares",
    "cover_click_rate",
})


# ---------------------------------------------------------------------------
# Pure-Stdlib Minimal YAML Frontmatter Parser
# ---------------------------------------------------------------------------

def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _strip_inline_comment(text: str) -> str:
    """Strip YAML `# ...` comment outside single/double quotes when `#` starts line or follows space."""
    in_single = False
    in_double = False
    escape = False
    for idx, ch in enumerate(text):
        if in_double:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (idx == 0 or text[idx - 1] in (" ", "\t")):
                return text[:idx].rstrip()
    return text.rstrip()


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    """Split text by `sep` outside quotes and nested brackets/braces."""
    parts: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escape = False
    depth = 0
    for ch in text:
        if in_double:
            buf.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_double = False
        elif in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
                buf.append(ch)
            elif ch == "'":
                in_single = True
                buf.append(ch)
            elif ch in ("[", "{"):
                depth += 1
                buf.append(ch)
            elif ch in ("]", "}"):
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == sep and depth == 0:
                parts.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
    parts.append("".join(buf))
    return parts


def _find_key_colon(line: str) -> int:
    """Find index of key-value separator `:` outside quotes, followed by whitespace or EOL."""
    in_single = False
    in_double = False
    escape = False
    n = len(line)
    for idx, ch in enumerate(line):
        if in_double:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == ":" and (idx + 1 == n or line[idx + 1] in (" ", "\t")):
                return idx
    return -1


def _parse_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s:
        return None
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        # Handle basic JSON/YAML double-quote escapes
        return (
            inner.replace('\\"', '"')
            .replace("\\n", "\n")
            .replace("\\t", "\t")
            .replace("\\\\", "\\")
        )
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part) for part in _split_top_level(inner) if part.strip() != ""]
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        if not inner:
            return {}
        result: dict[str, Any] = {}
        for part in _split_top_level(inner):
            p = part.strip()
            if not p:
                continue
            cidx = _find_key_colon(p)
            if cidx != -1:
                k = str(_parse_scalar(p[:cidx]))
                v = _parse_scalar(p[cidx + 1 :])
                result[k] = v
        return result
    if s in ("null", "Null", "NULL", "~"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if re.fullmatch(r"[+-]?\d+", s):
        try:
            return int(s)
        except ValueError:
            pass
    if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?", s) or re.fullmatch(
        r"[+-]?\d+[eE][+-]?\d+", s
    ):
        try:
            return float(s)
        except ValueError:
            pass
    return s


def _next_significant_line(lines: list[str], start: int) -> tuple[int | None, int, str]:
    idx = start
    n = len(lines)
    while idx < n:
        raw = lines[idx]
        stripped = raw.lstrip(" ")
        if stripped == "" or stripped.startswith("#"):
            idx += 1
            continue
        indent = len(raw) - len(stripped)
        return idx, indent, stripped
    return None, 0, ""


def _consume_block_scalar(lines: list[str], start: int, parent_indent: int, style: str) -> tuple[str, int]:
    """Consume a YAML block scalar (`|`, `|-`, `|+`, `>`, `>-`, `>+`)."""
    n = len(lines)
    idx = start
    block_indent: int | None = None
    collected: list[str] = []

    while idx < n:
        raw = lines[idx]
        if raw.strip() == "":
            collected.append("")
            idx += 1
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent <= parent_indent:
            break
        if block_indent is None:
            block_indent = indent
        collected.append(raw[min(block_indent, indent) :])
        idx += 1

    # Trim trailing empty lines for strip/clip chomping
    while collected and collected[-1] == "":
        if style.endswith("+"):
            break
        collected.pop()

    if style.startswith(">"):
        # Fold single newlines into spaces; preserve paragraph breaks (empty lines)
        out_parts: list[str] = []
        para: list[str] = []
        for line in collected:
            if line == "":
                if para:
                    out_parts.append(" ".join(para))
                    para = []
                out_parts.append("")
            else:
                para.append(line)
        if para:
            out_parts.append(" ".join(para))
        text = "\n".join(out_parts)
    else:
        text = "\n".join(collected)

    return text, idx


def _parse_sequence(lines: list[str], start: int, seq_indent: int) -> tuple[list[Any], int]:
    items: list[Any] = []
    idx = start
    n = len(lines)
    while idx < n:
        sig_idx, indent, stripped = _next_significant_line(lines, idx)
        if sig_idx is None:
            idx = n
            break
        if indent < seq_indent or indent > seq_indent:
            break
        if not (stripped.startswith("- ") or stripped == "-"):
            break

        item_raw = stripped[2:] if stripped.startswith("- ") else ""
        item_clean = _strip_inline_comment(item_raw).strip()
        idx = sig_idx + 1

        if item_clean in ("|", "|-", "|+", ">", ">-", ">+"):
            val, idx = _consume_block_scalar(lines, idx, seq_indent, item_clean)
            items.append(val)
        elif item_clean == "":
            next_idx, next_indent, next_stripped = _next_significant_line(lines, idx)
            if next_idx is not None and next_indent > seq_indent:
                if next_stripped.startswith("- ") or next_stripped == "-":
                    val, idx = _parse_sequence(lines, next_idx, next_indent)
                else:
                    val, idx = _parse_mapping(lines, next_idx, next_indent)
                items.append(val)
            else:
                items.append(None)
        else:
            items.append(_parse_scalar(item_clean))
    return items, idx


def _parse_mapping(lines: list[str], start: int, base_indent: int) -> tuple[dict[str, Any], int]:
    mapping: dict[str, Any] = {}
    idx = start
    n = len(lines)
    while idx < n:
        sig_idx, indent, stripped = _next_significant_line(lines, idx)
        if sig_idx is None:
            idx = n
            break
        if indent < base_indent:
            break
        if indent > base_indent:
            # Unexpected continuation line in messy historical v1 frontmatter: skip safely
            idx = sig_idx + 1
            continue
        if stripped.startswith("- ") or stripped == "-":
            break

        cidx = _find_key_colon(stripped)
        if cidx == -1:
            idx = sig_idx + 1
            continue

        raw_key = stripped[:cidx].strip()
        key = str(_parse_scalar(raw_key)) if raw_key else ""
        rest_raw = stripped[cidx + 1 :]
        rest = _strip_inline_comment(rest_raw).strip()
        idx = sig_idx + 1

        if rest in ("|", "|-", "|+", ">", ">-", ">+"):
            val, idx = _consume_block_scalar(lines, idx, base_indent, rest)
            mapping[key] = val
        elif rest != "":
            mapping[key] = _parse_scalar(rest)
        else:
            next_idx, next_indent, next_stripped = _next_significant_line(lines, idx)
            if next_idx is None:
                mapping[key] = None
            elif next_indent == base_indent and (
                next_stripped.startswith("- ") or next_stripped == "-"
            ):
                val, idx = _parse_sequence(lines, next_idx, next_indent)
                mapping[key] = val
            elif next_indent > base_indent:
                if next_stripped.startswith("- ") or next_stripped == "-":
                    val, idx = _parse_sequence(lines, next_idx, next_indent)
                else:
                    val, idx = _parse_mapping(lines, next_idx, next_indent)
                mapping[key] = val
            else:
                mapping[key] = None

    return mapping, idx


def _extract_frontmatter_block(text: str) -> tuple[str | None, str]:
    """Return (yaml_text_or_None, body_markdown)."""
    cleaned = text.lstrip("\ufeff")
    lines = cleaned.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            fm_text = "".join(lines[1:i])
            body = "".join(lines[i + 1 :])
            return fm_text, body
    return None, text


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse leading YAML frontmatter into `(frontmatter_dict, body_markdown)` using stdlib only."""
    fm_text, body = _extract_frontmatter_block(text)
    if fm_text is None:
        return {}, text
    # Normalize tabs to 2 spaces for indentation resilience
    lines = [line.expandtabs(2) for line in fm_text.splitlines()]
    sig_idx, base_indent, _ = _next_significant_line(lines, 0)
    if sig_idx is None:
        return {}, body
    data, _ = _parse_mapping(lines, sig_idx, base_indent)
    return data, body


# ---------------------------------------------------------------------------
# Markdown Section Parser (Fenced Code Block Aware)
# ---------------------------------------------------------------------------

def _parse_markdown_sections(body: str) -> tuple[dict[str, str], dict[tuple[str, str], str], dict[str, str]]:
    """Parse H1 (`# ...`) and H2 (`## ...`) sections while ignoring `#` inside fenced code blocks."""
    h1_buf: dict[str, list[str]] = {}
    h2_buf: dict[tuple[str, str], list[str]] = {}
    h2_by_name_buf: dict[str, list[str]] = {}

    current_h1: str | None = None
    current_h2: str | None = None

    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in body.splitlines():
        # Track fenced code blocks (``` or ~~~)
        fence_m = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if fence_m:
            marker = fence_m.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and line.strip() == marker:
                in_fence = False
                fence_char = ""
                fence_len = 0
            if current_h1 is not None:
                h1_buf[current_h1].append(line)
            if current_h2 is not None and current_h1 is not None:
                h2_buf[(current_h1, current_h2)].append(line)
                h2_by_name_buf[current_h2].append(line)
            continue

        if not in_fence:
            h1_m = re.match(r"^#[ \t]+([^\n]+)$", line)
            if h1_m:
                heading = re.sub(r"\s+#+\s*$", "", h1_m.group(1)).strip()
                current_h1 = heading
                current_h2 = None
                h1_buf.setdefault(current_h1, [])
                continue

            h2_m = re.match(r"^##[ \t]+([^\n]+)$", line)
            if h2_m:
                heading = re.sub(r"\s+#+\s*$", "", h2_m.group(1)).strip()
                current_h2 = heading
                if current_h1 is not None:
                    h1_buf[current_h1].append(line)
                    h2_buf.setdefault((current_h1, current_h2), [])
                h2_by_name_buf.setdefault(current_h2, [])
                continue

        if current_h1 is not None:
            h1_buf[current_h1].append(line)
        if current_h2 is not None:
            if current_h1 is not None:
                h2_buf[(current_h1, current_h2)].append(line)
            h2_by_name_buf[current_h2].append(line)

    h1_sections = {k: "\n".join(v) for k, v in h1_buf.items()}
    h2_sections = {k: "\n".join(v) for k, v in h2_buf.items()}
    h2_by_name = {k: "\n".join(v) for k, v in h2_by_name_buf.items()}
    return h1_sections, h2_sections, h2_by_name


def _clean_text(text: str) -> str:
    return HTML_COMMENT_RE.sub("", text).strip()


def _count_emojis(text: str) -> int:
    return len(EMOJI_RE.findall(text))


# ---------------------------------------------------------------------------
# §4.2 Deterministic Note Linter
# ---------------------------------------------------------------------------

def lint_note(path: Path | str, strict: bool = False) -> dict[str, Any]:
    """Lint a v2 note.md file against Danqing §3/§4 deterministic rules."""
    note_path = Path(path)
    raw_text = note_path.read_text(encoding="utf-8")

    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def add_error(code: str, message: str) -> None:
        errors.append({"code": code, "message": message})

    def add_warning(code: str, message: str) -> None:
        warnings.append({"code": code, "message": message})

    fm_block, _ = _extract_frontmatter_block(raw_text)
    fm, body = parse_frontmatter(raw_text)
    h1_sections, h2_sections, h2_by_name = _parse_markdown_sections(body)

    body_clean = _clean_text(h1_sections.get("正文", ""))
    publish_note_clean = _clean_text(h1_sections.get("发布说明", ""))
    body_len = len(body_clean)
    dash_count = body_clean.count("——")
    slop_hits = [p for p in AI_SLOP_PHRASES if p in body_clean]

    # Missing frontmatter check
    if fm_block is None or not fm:
        add_error("E_NO_FRONTMATTER", "缺少合法的 YAML frontmatter（需以 --- 包裹且非空）。")
        stats = {
            "title_len": 0,
            "body_len": body_len,
            "body_with_tags_len": body_len,
            "emoji_count": _count_emojis(body_clean),
            "dash_count": dash_count,
            "slop_hits": slop_hits,
        }
        return {
            "file": str(note_path),
            "schema_version": None,
            "passed": False,
            "errors": errors,
            "warnings": warnings,
            "stats": stats,
        }

    # --- 1. Required fields (E_SCHEMA_FIELD) ---
    missing_fields = [k for k in REQUIRED_V2_FIELDS if k not in fm]
    for scalar_req in ("title", "slug", "date"):
        if scalar_req in fm and (fm[scalar_req] is None or str(fm[scalar_req]).strip() == ""):
            if scalar_req not in missing_fields:
                missing_fields.append(scalar_req)
    if missing_fields:
        add_error(
            "E_SCHEMA_FIELD",
            f"frontmatter 缺少必填字段或值为空: {', '.join(missing_fields)}",
        )

    deliverable = fm.get("deliverable")
    if "deliverable" in fm:
        if not isinstance(deliverable, dict):
            add_error("E_SCHEMA_FIELD", "deliverable 必须为包含 type / ready / summary 的映射对象。")
        else:
            missing_deliv = [
                k for k in ("type", "ready", "summary")
                if k not in deliverable or (k == "summary" and not str(deliverable.get("summary") or "").strip())
            ]
            if missing_deliv:
                add_error(
                    "E_SCHEMA_FIELD",
                    f"deliverable 缺少必填子字段或为空: {', '.join(missing_deliv)}",
                )

    # --- 2. Enum & type checks (E_SCHEMA_ENUM) ---
    schema_version = fm.get("schema_version")
    if "schema_version" in fm and (not _is_strict_int(schema_version) or schema_version != 2):
        add_error("E_SCHEMA_ENUM", f"schema_version 必须为 2，当前值: {schema_version!r}")

    status = fm.get("status")
    if "status" in fm and status not in VALID_STATUS:
        add_error("E_SCHEMA_ENUM", f"非法 status: {status!r}（合法值: {sorted(VALID_STATUS)}）")

    fmt = fm.get("format")
    if "format" in fm and fmt not in VALID_FORMAT:
        add_error("E_SCHEMA_ENUM", f"非法 format: {fmt!r}（合法值: {sorted(VALID_FORMAT)}）")

    engine = fm.get("engine")
    if "engine" in fm and engine not in VALID_ENGINE:
        add_error("E_SCHEMA_ENUM", f"非法 engine: {engine!r}（合法值: {sorted(VALID_ENGINE)}）")

    track = fm.get("track")
    if "track" in fm and track not in VALID_TRACK:
        add_error("E_SCHEMA_ENUM", f"非法 track: {track!r}（合法值: {sorted(VALID_TRACK)}）")

    voice_profile = fm.get("voice_profile")
    if "voice_profile" in fm and voice_profile not in VALID_VOICE_PROFILE:
        add_error(
            "E_SCHEMA_ENUM",
            f"非法 voice_profile: {voice_profile!r}（合法值: {sorted(VALID_VOICE_PROFILE)}）",
        )

    if isinstance(deliverable, dict):
        if "type" in deliverable and deliverable["type"] not in VALID_DELIVERABLE_TYPE:
            add_error(
                "E_SCHEMA_ENUM",
                f"非法 deliverable.type: {deliverable['type']!r}（合法值: {sorted(VALID_DELIVERABLE_TYPE)}）",
            )
        if "ready" in deliverable and not isinstance(deliverable["ready"], bool):
            add_error(
                "E_SCHEMA_ENUM",
                f"deliverable.ready 必须为布尔值 true/false，当前值: {deliverable['ready']!r}",
            )

    dual_impulse = fm.get("dual_impulse")
    if "dual_impulse" in fm and dual_impulse not in VALID_DUAL_IMPULSE:
        add_error(
            "E_SCHEMA_ENUM",
            f"非法 dual_impulse: {dual_impulse!r}（合法值: {sorted(VALID_DUAL_IMPULSE)}）",
        )

    funnel_layers = fm.get("funnel_layers")
    if "funnel_layers" in fm:
        if not isinstance(funnel_layers, list):
            add_error("E_SCHEMA_ENUM", f"funnel_layers 必须为列表，当前值: {funnel_layers!r}")
        else:
            invalid_layers = [x for x in funnel_layers if x not in VALID_FUNNEL_LAYERS]
            if invalid_layers:
                add_error(
                    "E_SCHEMA_ENUM",
                    f"funnel_layers 含非法项: {invalid_layers!r}",
                )
            if len(funnel_layers) < 2:
                add_warning(
                    "W_FUNNEL_THIN",
                    f"funnel_layers 仅选了 {len(funnel_layers)} 项，建议至少选 2 项。",
                )

    theme = fm.get("theme")
    if theme is not None and theme != "" and theme not in VALID_THEMES:
        add_error("E_SCHEMA_ENUM", f"非法 theme: {theme!r}（合法值: {sorted(VALID_THEMES)}）")

    compliance_check = fm.get("compliance_check")
    if "compliance_check" in fm and compliance_check != "pass":
        add_error(
            "E_SCHEMA_ENUM",
            f"compliance_check 必须为 'pass' 才可放行，当前值: {compliance_check!r}",
        )

    tags = fm.get("tags")
    tags_list: list[str] = []
    if "tags" in fm:
        if not isinstance(tags, list):
            add_error("E_SCHEMA_ENUM", f"tags 必须为列表，当前值: {tags!r}")
        else:
            tags_list = [str(t).strip().lstrip("#") for t in tags if str(t).strip()]
            if len(tags_list) < 3 or len(tags_list) > 10:
                add_warning(
                    "W_TAG_COUNT",
                    f"tags 数量为 {len(tags_list)}，建议保持在 3–10 个之间。",
                )

    # W_SOURCE_WEAK
    if "source" in fm:
        src = fm.get("source")
        src_empty = (
            src is None
            or (isinstance(src, str) and not src.strip())
            or (isinstance(src, list) and not any(str(item).strip() for item in src))
        )
        if src_empty:
            add_warning("W_SOURCE_WEAK", "source 为空，请补充真实出处 URL 或 '个人实操'。")

    # --- 3. Format-dependent schema checks (E_SCHEMA_FORMAT_MISMATCH) ---
    cards = fm.get("cards")
    if fmt == "图片笔记":
        if theme is None or str(theme).strip() == "":
            add_error("E_SCHEMA_FORMAT_MISMATCH", "format=图片笔记 时 theme 不能为空。")
        if not _is_strict_int(cards) or cards < 1:
            add_error(
                "E_SCHEMA_FORMAT_MISMATCH",
                f"format=图片笔记 时 cards 必须为 >= 1 的整数，当前值: {cards!r}",
            )
    elif fmt in ("长文", "演示视频与互动Demo"):
        if not _is_strict_int(cards) or cards != 0:
            add_error(
                "E_SCHEMA_FORMAT_MISMATCH",
                f"format={fmt} 时 cards 必须为 0，当前值: {cards!r}",
            )

    # --- 4. Required Markdown sections (E_SECTIONS_MISSING) ---
    missing_sections: list[str] = []
    for h1 in REQUIRED_H1_SECTIONS:
        if h1 not in h1_sections:
            missing_sections.append(f"# {h1}")
    if fmt == "长文" and "发布说明" not in h1_sections:
        missing_sections.append("# 发布说明")
    for h2 in REQUIRED_H2_SECTIONS:
        if h2 not in h2_by_name:
            missing_sections.append(f"## {h2}")
    if missing_sections:
        add_error(
            "E_SECTIONS_MISSING",
            f"缺少必填章节: {', '.join(missing_sections)}",
        )

    # --- 5. Title & Body Lengths (E_TITLE_LEN, E_BODY_LEN, W_BODY_NEAR_LIMIT) ---
    title_str = str(fm.get("title") or "").strip()
    title_len = len(title_str)
    if title_len > 20:
        add_error("E_TITLE_LEN", f"标题长度为 {title_len} 字，超过小红书 20 字上限。")

    missing_inline_tags = [t for t in tags_list if f"#{t}" not in body_clean]
    if missing_inline_tags:
        tag_suffix = " ".join(f"#{t}" for t in missing_inline_tags)
        body_with_tags_len = body_len + (1 if body_len > 0 else 0) + len(tag_suffix)
    else:
        body_with_tags_len = body_len

    if fmt in ("图片笔记", "演示视频与互动Demo"):
        if body_with_tags_len > 1000:
            add_error(
                "E_BODY_LEN",
                f"图文/视频正文含标签共 {body_with_tags_len} 字，超过 1000 字上限。",
            )
        elif body_with_tags_len > 950:
            add_warning(
                "W_BODY_NEAR_LIMIT",
                f"图文/视频正文含标签共 {body_with_tags_len} 字，已逼近 1000 字上限。",
            )
    elif fmt == "长文":
        if "发布说明" in h1_sections:
            pub_len = len(publish_note_clean)
            if pub_len > 200:
                add_error(
                    "E_BODY_LEN",
                    f"长文 # 发布说明 为 {pub_len} 字，超过 200 字上限。",
                )
            elif pub_len < 80:
                add_warning(
                    "W_BODY_NEAR_LIMIT",
                    f"长文 # 发布说明 为 {pub_len} 字，建议 80–200 字。",
                )
        if "正文" in h1_sections and body_len < 800:
            add_warning(
                "W_BODY_NEAR_LIMIT",
                f"长文 # 正文 仅 {body_len} 字（建议 1500–3000 字，低于 800 字偏短）。",
            )

    # --- 6. Publishable-Scope Compliance & Placeholder Checks ---
    publishable_parts: list[tuple[str, str]] = [
        ("title", title_str),
        ("# 三槽位钩子封装", _clean_text(h1_sections.get("三槽位钩子封装", ""))),
        ("# 正文", body_clean),
        ("# 发布说明", publish_note_clean),
        ("# 视觉与制作", _clean_text(h1_sections.get("视觉与制作", ""))),
    ]

    overseas_hits: list[str] = []
    inducement_hits: list[str] = []
    offplatform_hits: list[str] = []
    placeholder_hits: list[str] = []

    for sec_name, sec_text in publishable_parts:
        if not sec_text:
            continue
        for pat in OVERSEAS_PATTERNS:
            for m in pat.finditer(sec_text):
                overseas_hits.append(f"{sec_name}: {m.group(0)!r}")
        for pat in INDUCEMENT_PATTERNS:
            for m in pat.finditer(sec_text):
                inducement_hits.append(f"{sec_name}: {m.group(0)!r}")
        for pat in OFFPLATFORM_PATTERNS:
            for m in pat.finditer(sec_text):
                hit = f"{sec_name}: {m.group(0)!r}"
                if hit not in offplatform_hits:
                    offplatform_hits.append(hit)
        for m in PLACEHOLDER_RE.finditer(sec_text):
            placeholder_hits.append(f"{sec_name}: {m.group(0)!r}")

    if overseas_hits:
        add_error(
            "E_COMPLIANCE_OVERSEAS",
            f"命中境外账号/跨区充值/翻墙合规红线: {'; '.join(overseas_hits[:5])}",
        )
    if inducement_hits:
        add_error(
            "E_COMPLIANCE_INDUCEMENT",
            f"命中反诱导关注/谐音绕过/引流红线: {'; '.join(inducement_hits[:5])}",
        )
    if offplatform_hits:
        add_error(
            "E_COMPLIANCE_OFFPLATFORM",
            f"命中站外外链/代码托管导流红线（小红书禁放外链及导流至 GitHub/Gitee，Skill 类请优先挂载站内原生 RED Skill 组件）: {'; '.join(offplatform_hits[:5])}",
        )
    if placeholder_hits:
        add_error(
            "E_UNRESOLVED_PLACEHOLDER",
            f"发布区存在未清理占位符: {'; '.join(placeholder_hits[:5])}",
        )

    # --- 7. Brand signature leak in # 视觉与制作 (E_BRAND_SIGNATURE) ---
    visual_clean = _clean_text(h1_sections.get("视觉与制作", ""))
    brand_hits: list[str] = []
    for raw_line in visual_clean.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Remove repo path references like seasonsolt/danqing before scanning
        line_no_paths = BRAND_PATH_RE.sub("", line)
        for m_brand in BRAND_WORD_RE.finditer(line_no_paths):
            prefix = line_no_paths[: m_brand.start()]
            # Inspect only the current clause (after last clause punctuation)
            clause_prefix = re.split(r"[，,。；;！!]", prefix)[-1][-24:]
            if not BRAND_NEGATION_PREFIX_RE.search(clause_prefix):
                brand_hits.append(line[:80])
                break
    if brand_hits:
        add_error(
            "E_BRAND_SIGNATURE",
            f"# 视觉与制作 中不得出现丹青/danqing 署名或卡面角标: {brand_hits[0]!r}",
        )

    # --- 8. Unready Deliverable Promise (E_DELIVERABLE_UNREADY) ---
    if isinstance(deliverable, dict) and deliverable.get("ready") is False:
        pinned_raw = (
            h2_sections.get(("三槽位钩子封装", "评论区置顶文案"))
            or h2_by_name.get("评论区置顶文案", "")
        )
        pinned_clean = _clean_text(pinned_raw)
        combined_delivery = f"{body_clean}\n{pinned_clean}"
        m_deliv = IMMEDIATE_DELIVERY_RE.search(combined_delivery)
        if m_deliv and "待制作" not in combined_delivery:
            add_error(
                "E_DELIVERABLE_UNREADY",
                f"deliverable.ready=false，但正文/置顶文案出现立即领取承诺 {m_deliv.group(0)!r} 且未标明「待制作」。",
            )

    # --- 9. Voice Profile Checks (E_VOICE_EMOJI, W_VOICE_EMOJI, W_VOICE_EXCLAMATION, W_AI_*) ---
    body_emoji_count = _count_emojis(body_clean)
    pub_emoji_count = _count_emojis(publish_note_clean)
    total_emoji_count = body_emoji_count + (pub_emoji_count if fmt == "长文" else 0)

    if voice_profile == "严肃叙事体":
        if body_emoji_count > 0 or pub_emoji_count > 0:
            add_error(
                "E_VOICE_EMOJI",
                f"声线「严肃叙事体」严禁使用 emoji（# 正文 发现 {body_emoji_count} 个，# 发布说明 发现 {pub_emoji_count} 个）。",
            )
    elif voice_profile == "同行洞察体":
        if body_emoji_count > 0 or pub_emoji_count > 0:
            add_warning(
                "W_VOICE_EMOJI",
                f"声线「同行洞察体」要求 0 emoji，当前发现 {body_emoji_count + pub_emoji_count} 个。",
            )
        body_no_md_img = MD_IMAGE_PREFIX_RE.sub("[", body_clean)
        if "!" in body_no_md_img or "！" in body_no_md_img:
            add_warning(
                "W_VOICE_EXCLAMATION",
                "声线「同行洞察体」要求 0 感叹号（! / ！），请改为克制陈述。",
            )
    elif voice_profile == "实操利他体":
        multi_emoji_lines = [
            line.strip()[:40]
            for line in body_clean.splitlines()
            if _count_emojis(line) >= 2
        ]
        if body_emoji_count > 8 or multi_emoji_lines:
            reasons: list[str] = []
            if body_emoji_count > 8:
                reasons.append(f"总数 {body_emoji_count} > 8")
            if multi_emoji_lines:
                reasons.append(f"存在单行 ≥2 个 emoji（如 {multi_emoji_lines[0]!r}）")
            add_warning(
                "W_VOICE_EMOJI",
                f"声线「实操利他体」emoji 超预算（{'; '.join(reasons)}）。",
            )

    if slop_hits:
        add_warning(
            "W_AI_SLOP_PHRASES",
            f"# 正文 命中 AI 套话词: {', '.join(slop_hits)}",
        )

    dash_limit = DASH_LIMITS.get(str(voice_profile), 3)
    mode26_count = len(MODE26_BOLD_COLON_RE.findall(body_clean))
    punct_reasons: list[str] = []
    if dash_count > dash_limit:
        punct_reasons.append(f"破折号 —— 共 {dash_count} 次（阈值 ≤ {dash_limit}）")
    if mode26_count >= 3:
        punct_reasons.append(f"粗体+冒号结构（**短语**：）共 {mode26_count} 次（阈值 < 3）")
    if punct_reasons:
        add_warning(
            "W_AI_PUNCTUATION",
            f"# 正文 AI 标点/排版痕迹过重: {'; '.join(punct_reasons)}",
        )

    passed = len(errors) == 0 and (not strict or len(warnings) == 0)
    return {
        "file": str(note_path),
        "schema_version": schema_version,
        "passed": passed,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "title_len": title_len,
            "body_len": body_len,
            "body_with_tags_len": body_with_tags_len,
            "emoji_count": total_emoji_count,
            "dash_count": dash_count,
            "slop_hits": slop_hits,
        },
    }


# ---------------------------------------------------------------------------
# §4.2 Read-Only Historical & v2 Posts Auditor
# ---------------------------------------------------------------------------

def _has_filled_metrics(fm: dict[str, Any]) -> bool:
    metrics = fm.get("metrics")
    if isinstance(metrics, dict):
        for k, v in metrics.items():
            if k in METRICS_VALUE_KEYS and v is not None and str(v).strip() != "":
                return True
    return False


def audit_posts_dir(posts_dir: Path | str) -> dict[str, Any]:
    """Read-only audit of `<posts_dir>/YYYY-MM-DD-*/note.md` across both v1 and v2 notes."""
    root = Path(posts_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"posts directory not found: {root}")

    note_files: list[Path] = []
    for entry in sorted(root.iterdir()):
        if entry.is_dir() and POST_DIR_DATE_RE.match(entry.name):
            candidate = entry / "note.md"
            if candidate.is_file():
                note_files.append(candidate)

    total_posts = len(note_files)
    v1_posts = 0
    v2_posts = 0
    metrics_filled = 0
    published_missing_metrics: list[str] = []
    status_counts: dict[str, int] = {}
    format_counts: dict[str, int] = {}
    engine_counts: dict[str, int] = {}
    deliverable_ready_count = 0
    non_canonical_status: list[dict[str, Any]] = []
    non_canonical_format: list[dict[str, Any]] = []

    for note_path in note_files:
        display_path = note_path.as_posix()
        try:
            text = note_path.read_text(encoding="utf-8")
            fm, _ = parse_frontmatter(text)
        except Exception:
            fm = {}

        if fm.get("schema_version") == 2:
            v2_posts += 1
        else:
            v1_posts += 1

        has_metrics = _has_filled_metrics(fm)
        if has_metrics:
            metrics_filled += 1

        status = fm.get("status")
        status_key = str(status) if status is not None and str(status).strip() != "" else "<missing>"
        status_counts[status_key] = status_counts.get(status_key, 0) + 1
        if status not in VALID_STATUS:
            non_canonical_status.append({"file": display_path, "value": status})

        if status == "published" and not has_metrics:
            published_missing_metrics.append(display_path)

        fmt = fm.get("format")
        fmt_key = str(fmt) if fmt is not None and str(fmt).strip() != "" else "<missing>"
        format_counts[fmt_key] = format_counts.get(fmt_key, 0) + 1
        if fmt not in VALID_FORMAT:
            non_canonical_format.append({"file": display_path, "value": fmt})

        engine = fm.get("engine")
        engine_key = str(engine) if engine is not None and str(engine).strip() != "" else "<missing>"
        engine_counts[engine_key] = engine_counts.get(engine_key, 0) + 1

        deliverable = fm.get("deliverable")
        if isinstance(deliverable, dict) and deliverable.get("ready") is True:
            deliverable_ready_count += 1

    coverage = round((metrics_filled / total_posts) * 100.0, 1) if total_posts > 0 else 0.0

    return {
        "total_posts": total_posts,
        "v1_posts": v1_posts,
        "v2_posts": v2_posts,
        "metrics_filled": metrics_filled,
        "metrics_coverage_pct": coverage,
        "published_missing_metrics": published_missing_metrics,
        "status_counts": status_counts,
        "format_counts": format_counts,
        "engine_counts": engine_counts,
        "deliverable_ready_count": deliverable_ready_count,
        "non_canonical_status": non_canonical_status,
        "non_canonical_format": non_canonical_format,
    }


# ---------------------------------------------------------------------------
# CLI Formatting & Entrypoint
# ---------------------------------------------------------------------------

def _format_note_result(res: dict[str, Any]) -> str:
    tag = "PASS" if res["passed"] else "FAIL"
    st = res["stats"]
    lines = [
        f"[{tag}] {res['file']} "
        f"(schema=v{res['schema_version']}, title={st['title_len']}/20, "
        f"body={st['body_len']}, body+tags={st['body_with_tags_len']}, "
        f"emoji={st['emoji_count']}, dash={st['dash_count']})"
    ]
    for err in res["errors"]:
        lines.append(f"  ERROR [{err['code']}] {err['message']}")
    for warn in res["warnings"]:
        lines.append(f"  WARN  [{warn['code']}] {warn['message']}")
    return "\n".join(lines)


def _format_audit_report(report: dict[str, Any]) -> str:
    lines = [
        "=== Danqing Posts Audit ===",
        f"Total posts : {report['total_posts']} (v1={report['v1_posts']}, v2={report['v2_posts']})",
        f"Metrics     : {report['metrics_filled']}/{report['total_posts']} ({report['metrics_coverage_pct']}%)",
        f"Deliverable : {report['deliverable_ready_count']} ready",
        f"Published missing metrics ({len(report['published_missing_metrics'])}):",
    ]
    for p in report["published_missing_metrics"][:10]:
        lines.append(f"  - {p}")
    if len(report["published_missing_metrics"]) > 10:
        lines.append(f"  ... (+{len(report['published_missing_metrics']) - 10} more)")
    lines.append(f"Status counts : {report['status_counts']}")
    lines.append(f"Format counts : {report['format_counts']}")
    lines.append(f"Non-canonical status: {len(report['non_canonical_status'])}")
    lines.append(f"Non-canonical format: {len(report['non_canonical_format'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Danqing v2 deterministic preflight linter & posts auditor."
    )
    parser.add_argument(
        "notes",
        nargs="*",
        help="Path(s) to v2 note.md file(s) to lint.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output machine-readable JSON.",
    )
    parser.add_argument(
        "--audit-posts",
        metavar="POSTS_DIR",
        help="Run read-only audit across <POSTS_DIR>/YYYY-MM-DD-*/note.md.",
    )
    args = parser.parse_args(argv)

    if args.audit_posts and args.notes:
        print("Error: cannot combine --audit-posts with positional note paths.", file=sys.stderr)
        return 2
    if not args.audit_posts and not args.notes:
        print("Error: specify at least one <note.md> or --audit-posts <posts_dir>.", file=sys.stderr)
        return 2

    if args.audit_posts:
        posts_path = Path(args.audit_posts)
        if not posts_path.is_dir():
            print(f"Error: directory not found: {posts_path}", file=sys.stderr)
            return 2
        report = audit_posts_dir(posts_path)
        if args.as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(_format_audit_report(report))
        return 0

    note_paths = [Path(p) for p in args.notes]
    for p in note_paths:
        if not p.is_file():
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2

    results = [lint_note(p, strict=args.strict) for p in note_paths]
    all_passed = all(r["passed"] for r in results)

    if args.as_json:
        payload: Any = results[0] if len(results) == 1 else results
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for res in results:
            print(_format_note_result(res))

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

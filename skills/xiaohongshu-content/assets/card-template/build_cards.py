#!/usr/bin/env python3
"""
丹青 v2 · 图文卡片确定性渲染与视觉质检引擎（100% Python 3 stdlib + Headless Chrome）

支持：
1. 数据驱动 CLI（--spec cards.json）：
   - 7 套主题：editorial / vintage / receipt / matrix / bulletin / paper / mechanical-manuscript
   - P1 封面合成（bg_image / bg_overlay / logo_image）与 --title-off 无字封面输出
   - 自动化 DOM 溢出与角标重叠体检（输出 <out>/qa.json）
   - 纯 HTML→Chrome 总览联系表（输出 <out>/contact_sheet.png，零 Pillow 依赖）
   - --only 局部重绘、--theme 换肤、--dry-run 离线校验
2. 向后兼容模式：不带 --spec 直接运行 `python3 build_cards.py`，沿用内联 THEME / BADGE / CARDS。
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent

SUPPORTED_THEMES = (
    "editorial",
    "vintage",
    "receipt",
    "matrix",
    "bulletin",
    "paper",
    "mechanical-manuscript",
)

SLIP_THEMES = {"receipt"}

# 向后兼容：不传 --spec 时使用以下内联配置
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
THEME = "paper"  # editorial | receipt | vintage | matrix | bulletin | paper | mechanical-manuscript
BADGE = "你的署名 · 你的系列 #1"

CARDS = [
    (
        "P1-cover",
        f"""
    <div class="main" style="justify-content:center;">
      <div class="tag">小标签 / 权威钩</div>
      <h1>封面主标题，<br>关键词<span class="red">强调</span></h1>
      <div class="sub">一句副标题，交代身份或角度</div>
    </div>
    <div class="badge">{BADGE}</div>
  """,
    ),
    (
        "P2-example",
        f"""
    <div class="main">
      <div class="kicker">一句抓人的短句。</div>
      <div class="body-md">正文说明，<span class="hl">概念用高亮</span>，<span class="red">重点用强调色</span>。</div>
      <div class="body-md strong">一句加粗的落点。</div>
    </div>
    <div class="badge">{BADGE}</div>
  """,
    ),
    (
        "P3-quote",
        f"""
    <div class="main">
      <div class="tag">引用/专家</div>
      <div class="quote-block">「一段引用，用左边框突出。」</div>
      <div class="note-sm">—— 出处</div>
    </div>
    <div class="badge">{BADGE}</div>
  """,
    ),
]

# 所有主题共享的基础合成与 --title-off 兜底样式（放在主题 CSS 之前，主题 CSS 可按需覆盖）
BASE_HELPER_CSS = """
.cover-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  background-position: center;
  background-size: cover;
}
.cover-overlay {
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
}
.cover-logo {
  position: absolute;
  top: 32px;
  left: 44px;
  z-index: 3;
  max-height: 36px;
  max-width: 148px;
  object-fit: contain;
}
.cover-copy {
  position: relative;
  z-index: 2;
}
.footnote {
  font-size: 16px;
  line-height: 1.5;
  opacity: 0.78;
  margin-top: 8px;
}
.line {
  width: 100%;
  height: 1px;
  background: currentColor;
  opacity: 0.2;
}
.panel {
  border-radius: 12px;
  padding: 14px 16px;
  border: 1px solid rgba(128, 128, 128, 0.25);
  background: rgba(128, 128, 128, 0.08);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  font-size: 19px;
  line-height: 1.45;
}
.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.source {
  font-size: 15px;
  line-height: 1.45;
  opacity: 0.72;
}
"""

TITLE_OFF_OVERRIDE_CSS = """
.card.title-off .cover-copy,
.card.title-off .copy,
.card.title-off h1,
.card.title-off .sub,
.card.title-off .tag,
.card.title-off .kicker,
.card.title-off .eyebrow,
.card.title-off .footnote {
  opacity: 0 !important;
  visibility: hidden !important;
}
"""

# mechanical-manuscript 兼容层：让标准词汇表也能在机械手稿主题下正常排版
MECHANICAL_COMPAT_CSS = """
.card {
  padding: 52px 46px 76px;
  display: flex;
  flex-direction: column;
}
.main {
  position: relative;
  z-index: 2;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 18px;
}
.copy {
  z-index: 2;
}
.tag, .cover-copy .kicker {
  display: inline-block;
  align-self: flex-start;
  padding: 6px 12px 5px;
  border: 1px solid rgba(24, 37, 35, 0.62);
  letter-spacing: 0.14em;
  font: 700 15px/1.25 'Hiragino Sans GB', 'PingFang SC', sans-serif;
  color: #182523;
}
.kicker {
  font-size: 34px;
  font-weight: 800;
  line-height: 1.26;
}
.body-md {
  font: 600 21px/1.6 'Hiragino Sans GB', 'PingFang SC', sans-serif;
  color: #263431;
}
.strong { font-weight: 800; color: #182523; }
.red { color: #a43c22; font-weight: 800; }
.hl { background: rgba(164, 60, 34, 0.14); padding: 1px 6px; border-radius: 3px; font-weight: 700; color: #182523; }
.sub { font: 600 19px/1.55 'Hiragino Sans GB', 'PingFang SC', sans-serif; color: #43524f; }
.quote-block {
  font-size: 23px;
  line-height: 1.55;
  font-weight: 700;
  border-left: 4px solid #a43c22;
  padding: 10px 16px;
  background: rgba(241, 226, 194, 0.72);
}
.note-sm, .source, .footnote {
  font: 500 16px/1.5 'Hiragino Sans GB', 'PingFang SC', sans-serif;
  color: #4b5a57;
}
.list {
  font: 600 20px/1.75 'Hiragino Sans GB', 'PingFang SC', sans-serif;
  color: #263431;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.decide {
  font-size: 25px;
  font-weight: 800;
  line-height: 1.4;
  color: #f4e6c8;
  background: #182523;
  border-left: 5px solid #a43c22;
  padding: 14px 18px;
}
.cta {
  font: 600 18px/1.6 'Hiragino Sans GB', 'PingFang SC', sans-serif;
  color: #182523;
  background: rgba(241, 226, 194, 0.82);
  border: 1px solid rgba(24, 37, 35, 0.25);
  padding: 14px 16px;
}
.panel {
  background: rgba(247, 237, 214, 0.85);
  border: 1px solid rgba(24, 37, 35, 0.24);
  border-radius: 6px;
}
.badge { z-index: 4; }
"""

# 公开分发镜像（如 seasonsolt/skills）不含 3.1MB background-master.png 时的纯 CSS 降级方案
MECHANICAL_FALLBACK_CSS = """
/* mechanical-manuscript · 纯 CSS 仿古机械手稿降级主题（无外部底图依赖） */
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { margin: 0; width: 540px; height: 720px; overflow: hidden; }
body { color: #182523; font-family: 'Songti SC', 'STSong', serif; background: #e9d8b6; }
.card {
  position: relative;
  width: 540px;
  height: 720px;
  overflow: hidden;
  background:
    radial-gradient(circle at 82% 24%, rgba(164, 60, 34, 0.08) 0, rgba(164, 60, 34, 0.08) 92px, transparent 93px),
    radial-gradient(circle at 82% 24%, transparent 118px, rgba(24, 37, 35, 0.14) 119px, transparent 121px),
    linear-gradient(rgba(24, 37, 35, 0.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(24, 37, 35, 0.07) 1px, transparent 1px),
    linear-gradient(160deg, #efe1c2 0%, #e4cfa7 100%);
  background-size: 100% 100%, 100% 100%, 24px 24px, 24px 24px, 100% 100%;
}
.card::after {
  content: '';
  position: absolute;
  inset: 14px;
  border: 1px solid rgba(24, 37, 35, 0.28);
  pointer-events: none;
  z-index: 1;
}
.art { position: absolute; inset: 0; background: var(--art) center / cover no-repeat; }
.veil { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(241,226,194,.92), rgba(241,226,194,.76) 48%, rgba(241,226,194,.18) 80%); }
.veil-bottom { background: linear-gradient(0deg, rgba(241,226,194,.95), rgba(241,226,194,.78) 54%, rgba(241,226,194,.12) 84%); }
.copy { position: absolute; left: 46px; top: 82px; width: 340px; z-index: 2; }
.copy.bottom { top: auto; bottom: 82px; width: 440px; }
.eyebrow { display: inline-block; padding: 6px 11px 5px; border: 1px solid rgba(24,37,35,.62); letter-spacing: .16em; font: 700 14px/1.2 'Hiragino Sans GB', sans-serif; }
h1 { margin: 8px 0 0; font-size: 46px; line-height: 1.14; letter-spacing: -.04em; font-weight: 800; }
h2 { margin: 8px 0 0; font-size: 33px; line-height: 1.24; font-weight: 800; }
.body { margin-top: 16px; font: 600 20px/1.58 'Hiragino Sans GB', sans-serif; color: #263431; }
.rust { color: #a43c22; }
.rule { width: 132px; height: 1px; margin-top: 20px; background: #a43c22; position: relative; }
.rule::after { content: ''; position: absolute; right: -5px; top: -5px; width: 10px; height: 10px; border: 1px solid #a43c22; border-radius: 50%; }
.badge { position: absolute; left: 46px; bottom: 36px; font: 600 14px/1.2 'Hiragino Sans GB', sans-serif; letter-spacing: .12em; color: rgba(24,37,35,.68); z-index: 4; }
""" + MECHANICAL_COMPAT_CSS

QA_MEASUREMENT_SCRIPT = """
<script>
(function() {
  function measureCardQA() {
    var card = document.querySelector('.card');
    if (!card) return;
    var container = document.querySelector('.slip') || card;
    var main = document.querySelector('.main') || document.querySelector('.copy') || container;
    var badge = document.querySelector('.badge');

    var cardRect = card.getBoundingClientRect();
    var containerRect = container.getBoundingClientRect();

    var ignored = new Set(['cover-bg', 'cover-overlay', 'cover-logo', 'rain', 'quote', 'tty', 'art', 'veil', 'badge']);
    function isIgnored(el) {
      if (!el || !el.classList) return false;
      for (var i = 0; i < el.classList.length; i++) {
        if (ignored.has(el.classList[i])) return true;
      }
      return false;
    }

    var contentBottom = 0;
    var contentRight = 0;
    var contentLeft = cardRect.right;

    var children = main.children;
    for (var i = 0; i < children.length; i++) {
      var child = children[i];
      if (isIgnored(child)) continue;
      var style = window.getComputedStyle(child);
      if (style.display === 'none' || style.visibility === 'hidden') continue;
      var r = child.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) continue;
      if (r.bottom > contentBottom) contentBottom = r.bottom;
      if (r.right > contentRight) contentRight = r.right;
      if (r.left < contentLeft) contentLeft = r.left;
    }

    var badgeTop = '';
    var badgeOverlap = false;
    if (badge) {
      var bStyle = window.getComputedStyle(badge);
      if (bStyle.display !== 'none' && bStyle.visibility !== 'hidden') {
        var bRect = badge.getBoundingClientRect();
        if (bRect.height > 0) {
          badgeTop = bRect.top.toFixed(1);
          if (contentBottom > 0 && contentBottom > bRect.top - 4) {
            badgeOverlap = true;
          }
        }
      }
    }

    var scrollHeight = Math.max(card.scrollHeight, container.scrollHeight, main.scrollHeight);
    var scrollWidth = Math.max(card.scrollWidth, container.scrollWidth);
    var clientWidth = card.clientWidth;
    var overflowY = (
      card.scrollHeight > card.clientHeight + 2 ||
      container.scrollHeight > container.clientHeight + 2 ||
      (main !== container && main.scrollHeight > main.clientHeight + 2) ||
      (contentBottom > containerRect.bottom - 2)
    );
    var overflowX = (
      card.scrollWidth > card.clientWidth + 2 ||
      container.scrollWidth > container.clientWidth + 2 ||
      main.scrollWidth > main.clientWidth + 2 ||
      (contentRight > containerRect.right + 2) ||
      (contentBottom > 0 && contentLeft < containerRect.left - 2)
    );

    var b = document.body;
    b.setAttribute('data-qa-ran', '1');
    b.setAttribute('data-content-bottom', contentBottom.toFixed(1));
    b.setAttribute('data-badge-top', badgeTop);
    b.setAttribute('data-card-height', cardRect.height.toFixed(1));
    b.setAttribute('data-scroll-height', scrollHeight.toFixed(1));
    b.setAttribute('data-scroll-width', scrollWidth.toFixed(1));
    b.setAttribute('data-client-width', clientWidth.toFixed(1));
    b.setAttribute('data-overflow-y', overflowY ? 'true' : 'false');
    b.setAttribute('data-overflow-x', overflowX ? 'true' : 'false');
    b.setAttribute('data-badge-overlap', badgeOverlap ? 'true' : 'false');
  }

  measureCardQA();
  window.addEventListener('load', measureCardQA);
})();
</script>
"""


def find_chrome(explicit: str | None = None) -> str | None:
    """Locate a local Chrome/Chromium executable without hardcoding OS paths."""
    candidates: list[str] = []

    if explicit:
        candidates.append(explicit)

    for env_key in ("DANQING_CHROME", "CHROME_BIN"):
        env_val = os.environ.get(env_key)
        if env_val:
            candidates.append(env_val)

    for exe in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "msedge",
    ):
        found = shutil.which(exe)
        if found:
            candidates.append(found)

    candidates.extend(
        [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/snap/bin/chromium",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
    )

    seen: set[str] = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        p = Path(candidate)
        if p.is_file():
            return str(p)
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    return None


def load_spec(spec_path: Path | str) -> dict[str, Any]:
    """Load and validate a v2 JSON card spec."""
    path = Path(spec_path)
    if not path.is_file():
        raise FileNotFoundError(f"Spec file not found: {path}")

    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Card spec JSON root must be an object.")

    cards_raw = raw.get("cards")
    if not isinstance(cards_raw, list) or not cards_raw:
        raise ValueError("Card spec must contain a non-empty 'cards' array.")

    theme = str(raw.get("theme") or "editorial").strip()
    if theme not in SUPPORTED_THEMES:
        raise ValueError(
            f"Unsupported theme {theme!r}. Supported: {', '.join(SUPPORTED_THEMES)}"
        )

    width = int(raw.get("width", 1080))
    height = int(raw.get("height", 1440))
    scale = int(raw.get("scale", 2))
    if width <= 0 or height <= 0 or scale <= 0:
        raise ValueError("width, height, and scale must be positive integers.")

    normalized_cards: list[dict[str, Any]] = []
    for idx, item in enumerate(cards_raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Card #{idx} must be a JSON object.")
        card = dict(item)
        card_id = str(card.get("id") or card.get("file") or f"P{idx}").strip()
        if not card_id:
            raise ValueError(f"Card #{idx} has an empty 'id'.")
        card["id"] = card_id
        if "role" not in card:
            card["role"] = "cover" if idx == 1 and "html" not in card else "content"
        normalized_cards.append(card)

    return {
        "theme": theme,
        "badge": str(raw.get("badge") or ""),
        "width": width,
        "height": height,
        "scale": scale,
        "cards": normalized_cards,
    }


def resolve_theme_assets(
    theme: str, template_dir: Path | None = None
) -> tuple[str, str, Path | None]:
    """Resolve (css_text, decor_html, extra_bg_path) for any supported theme."""
    if theme not in SUPPORTED_THEMES:
        raise ValueError(
            f"Unsupported theme {theme!r}. Supported: {', '.join(SUPPORTED_THEMES)}"
        )

    base = Path(template_dir).resolve() if template_dir is not None else HERE

    if theme == "mechanical-manuscript":
        search_dirs = [
            base.parent / "card-themes" / "mechanical-manuscript",
            HERE.parent / "card-themes" / "mechanical-manuscript",
            base.parent.parent / "assets" / "card-themes" / "mechanical-manuscript",
            HERE.parent.parent / "assets" / "card-themes" / "mechanical-manuscript",
        ]
        for mm_dir in search_dirs:
            css_file = mm_dir / "theme.css"
            if css_file.is_file():
                bg_file = mm_dir / "background-master.png"
                extra_bg = bg_file if bg_file.is_file() else None
                css_text = css_file.read_text(encoding="utf-8") + "\n" + MECHANICAL_COMPAT_CSS
                return css_text, "", extra_bg
        return MECHANICAL_FALLBACK_CSS, "", None

    css_candidates = [
        base / "themes" / f"{theme}.css",
        HERE / "themes" / f"{theme}.css",
    ]
    css_file = next((p for p in css_candidates if p.is_file()), None)
    if css_file is None:
        raise FileNotFoundError(f"Theme CSS not found for {theme!r} under {base}")

    css_text = css_file.read_text(encoding="utf-8")
    decor_file = css_file.parent / f"{theme}.decor.html"
    decor_html = decor_file.read_text(encoding="utf-8") if decor_file.is_file() else ""
    return css_text, decor_html, None


def _resolve_asset_uri(asset_ref: str | None, base_dir: Path | None) -> str | None:
    if not asset_ref:
        return None
    ref = str(asset_ref).strip()
    if not ref:
        return None
    if re.match(r"^(?:https?://|data:|file://)", ref, re.IGNORECASE):
        return ref
    p = Path(ref)
    if not p.is_absolute() and base_dir is not None:
        p = base_dir / p
    return p.resolve().as_uri()


def _has_badge_markup(fragment: str) -> bool:
    return bool(re.search(r"""class\s*=\s*["'][^"']*\bbadge\b""", fragment))


def render_card_html(
    card: dict[str, Any],
    css: str,
    decor: str,
    theme: str,
    badge: str,
    title_off: bool = False,
    base_dir: Path | None = None,
    *,
    extra_bg_path: Path | None = None,
    width: int = 1080,
    height: int = 1440,
    scale: int = 2,
    include_qa_script: bool = True,
) -> str:
    """Render a single card dict into a complete self-contained HTML document."""
    card_badge = card.get("badge")
    effective_badge = badge if card_badge is None else str(card_badge)
    is_title_off = bool(title_off or card.get("title_off"))

    bg_uri = _resolve_asset_uri(card.get("bg_image"), base_dir)
    logo_uri = _resolve_asset_uri(card.get("logo_image"), base_dir)
    bg_overlay = card.get("bg_overlay")

    layers: list[str] = []

    if theme == "mechanical-manuscript" and extra_bg_path is not None and not bg_uri:
        mm_bg_uri = extra_bg_path.resolve().as_uri()
        veil_cls = "veil veil-bottom" if card.get("layout") == "bottom" else "veil"
        layers.append(f"<div class='art' style=\"--art:url('{mm_bg_uri}')\"></div>")
        layers.append(f"<div class='{veil_cls}'></div>")

    if bg_uri:
        safe_bg = html_lib.escape(bg_uri, quote=True)
        layers.append(f"<img class='cover-bg' src='{safe_bg}' alt='' />")
        if bg_overlay:
            safe_overlay = html_lib.escape(str(bg_overlay), quote=True)
            layers.append(
                f"<div class='cover-overlay' style='background:{safe_overlay};'></div>"
            )
    elif bg_overlay and card.get("force_overlay"):
        safe_overlay = html_lib.escape(str(bg_overlay), quote=True)
        layers.append(
            f"<div class='cover-overlay' style='background:{safe_overlay};'></div>"
        )

    if logo_uri:
        safe_logo = html_lib.escape(logo_uri, quote=True)
        layers.append(f"<img class='cover-logo' src='{safe_logo}' alt='' />")

    raw_html = card.get("html")
    if raw_html is not None:
        inner = str(raw_html)
        if (
            theme == "mechanical-manuscript"
            and card.get("layout") in ("side", "bottom")
            and "class=\"main\"" not in inner
            and "class='main'" not in inner
            and "class=\"copy" not in inner
            and "class='copy" not in inner
        ):
            copy_cls = "copy bottom" if card.get("layout") == "bottom" else "copy"
            inner = f"<main class='{copy_cls}'>{inner}</main>"
        layers.append(inner)
        if effective_badge and not _has_badge_markup(inner):
            layers.append(f"<div class='badge'>{html_lib.escape(effective_badge)}</div>")
    else:
        copy_parts: list[str] = []
        kicker = card.get("kicker")
        tag = card.get("tag")
        title = card.get("title")
        subtitle = card.get("subtitle")
        footnote = card.get("footnote")

        if tag:
            copy_parts.append(f"<div class='tag'>{tag}</div>")
        elif kicker:
            copy_parts.append(f"<div class='kicker'>{kicker}</div>")
        if title:
            copy_parts.append(f"<h1>{title}</h1>")
        if subtitle:
            copy_parts.append(f"<div class='sub'>{subtitle}</div>")
        if footnote:
            copy_parts.append(f"<div class='footnote'>{footnote}</div>")

        layers.append(f"<div class='main cover-copy'>{''.join(copy_parts)}</div>")
        if effective_badge:
            layers.append(f"<div class='badge'>{html_lib.escape(effective_badge)}</div>")

    content_html = f"{decor}{''.join(layers)}"
    if theme in SLIP_THEMES:
        content_html = f"<div class='slip'>{content_html}</div>"

    css_w = max(1, round(width / scale))
    css_h = max(1, round(height / scale))
    viewport_css = ""
    if (css_w, css_h) != (540, 720):
        viewport_css = (
            f"html, body, .card {{ width: {css_w}px !important; height: {css_h}px !important; }}"
        )

    card_cls = "card title-off" if is_title_off else "card"
    qa_script = QA_MEASUREMENT_SCRIPT if include_qa_script else ""

    return (
        "<!doctype html>\n"
        "<html lang='zh-CN'>\n"
        "<head>\n"
        "<meta charset='utf-8'>\n"
        f"<style>{BASE_HELPER_CSS}\n{css}\n{viewport_css}\n{TITLE_OFF_OVERRIDE_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"<div class='{card_cls}'>{content_html}</div>\n"
        f"{qa_script}\n"
        "</body>\n"
        "</html>\n"
    )


def read_png_dimensions(png_path: Path | str) -> tuple[int, int]:
    """Read (width, height) from a PNG IHDR chunk using pure stdlib."""
    path = Path(png_path)
    with path.open("rb") as fh:
        header = fh.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Not a valid PNG file: {path}")
    width, height = struct.unpack(">II", header[16:24])
    return int(width), int(height)


def _extract_dom_attr(dom_html: str, attr: str) -> str | None:
    m = re.search(rf"""\b{re.escape(attr)}\s*=\s*["']([^"']*)["']""", dom_html)
    return m.group(1) if m else None


def _parse_qa_from_dom(dom_html: str) -> dict[str, Any] | None:
    if _extract_dom_attr(dom_html, "data-qa-ran") != "1":
        return None

    def _flt(name: str) -> float | None:
        val = _extract_dom_attr(dom_html, name)
        if val is None or val == "":
            return None
        try:
            return round(float(val), 1)
        except ValueError:
            return None

    def _bool(name: str) -> bool:
        return _extract_dom_attr(dom_html, name) == "true"

    return {
        "content_bottom": _flt("data-content-bottom"),
        "badge_top": _flt("data-badge-top"),
        "card_height": _flt("data-card-height"),
        "scroll_height": _flt("data-scroll-height"),
        "scroll_width": _flt("data-scroll-width"),
        "client_width": _flt("data-client-width"),
        "overflow_y": _bool("data-overflow-y"),
        "overflow_x": _bool("data-overflow-x"),
        "badge_overlap": _bool("data-badge-overlap"),
    }


def _chrome_base_args(
    chrome_bin: str,
    css_w: int,
    css_h: int,
    scale: int,
    user_data_dir: Path | None = None,
) -> list[str]:
    args = [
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
        f"--window-size={css_w},{css_h}",
        f"--force-device-scale-factor={scale}",
    ]
    if user_data_dir is not None:
        args.append(f"--user-data-dir={user_data_dir}")
    return args


def _is_valid_png(png_path: Path) -> bool:
    if not png_path.is_file() or png_path.stat().st_size < 24:
        return False
    try:
        w, h = read_png_dimensions(png_path)
        return w > 0 and h > 0
    except ValueError:
        return False


def _render_html_with_chrome(
    chrome_bin: str,
    html_path: Path,
    png_path: Path,
    css_w: int,
    css_h: int,
    scale: int,
    collect_qa: bool = True,
    user_data_dir: Path | None = None,
) -> dict[str, Any] | None:
    """Render HTML to PNG via headless Chrome and optionally inspect DOM QA metrics."""
    file_url = html_path.resolve().as_uri()

    tmp_ctx: tempfile.TemporaryDirectory[str] | None = None
    profile_dir = user_data_dir
    if profile_dir is None:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="danqing-chrome-")
        profile_dir = Path(tmp_ctx.name)

    try:
        base = _chrome_base_args(chrome_bin, css_w, css_h, scale, user_data_dir=profile_dir)

        if collect_qa:
            # 现代 Chrome 支持单次调用同时输出截图与 DOM，极大提速；若某次 teardown watchdog
            # 在成功写完 PNG 后返回非零退出码，以有效产物为准；若产物缺失则补跑对应单步。
            cmd = base + [f"--screenshot={png_path}", "--dump-dom", file_url]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            qa = _parse_qa_from_dom(proc.stdout)

            if not _is_valid_png(png_path):
                cmd_shot = base + [f"--screenshot={png_path}", file_url]
                p_shot = subprocess.run(cmd_shot, capture_output=True, text=True, timeout=60)
                if not _is_valid_png(png_path):
                    raise RuntimeError(
                        f"Chrome screenshot failed for {html_path.name} (exit {p_shot.returncode}): {p_shot.stderr.strip()}"
                    )

            if qa is None:
                cmd_dom = base + ["--dump-dom", file_url]
                p_dom = subprocess.run(cmd_dom, capture_output=True, text=True, timeout=60)
                qa = _parse_qa_from_dom(p_dom.stdout)
            return qa

        cmd_only = base + [f"--screenshot={png_path}", file_url]
        proc = subprocess.run(cmd_only, capture_output=True, text=True, timeout=60)
        if not _is_valid_png(png_path):
            # Retry once in case of transient headless startup/teardown flake
            proc = subprocess.run(cmd_only, capture_output=True, text=True, timeout=60)
        if not _is_valid_png(png_path):
            raise RuntimeError(
                f"Chrome screenshot failed for {html_path.name} (exit {proc.returncode}): {proc.stderr.strip()}"
            )
        return None
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def _matches_only_filter(card_id: str, only_tokens: list[str]) -> bool:
    for token in only_tokens:
        tok = token.strip()
        if not tok:
            continue
        if card_id == tok or card_id.startswith(tok + "-") or card_id.startswith(tok + "_"):
            return True
    return False


def _render_contact_sheet(
    chrome_bin: str,
    out_path: Path,
    qa_report: dict[str, Any],
    badge: str,
    title_off_tiles: list[dict[str, str]],
) -> Path:
    """Render a clean pure-HTML→Chrome contact_sheet.png (zero Pillow dependency)."""
    cards = qa_report["cards"]
    tiles: list[dict[str, Any]] = []
    for item in cards:
        tiles.append(
            {
                "file": item["file"],
                "uri": (out_path / item["file"]).resolve().as_uri(),
                "dims": f"{item['width']}×{item['height']}",
                "status": "PASS" if item["passed"] else "OVERFLOW",
                "passed": bool(item["passed"]),
                "meta": (
                    f"y {item['content_bottom']} / badge {item['badge_top']}"
                    if item.get("badge_top") is not None
                    else f"y {item.get('content_bottom', '-')}"
                ),
            }
        )
    for variant in title_off_tiles:
        tiles.append(
            {
                "file": variant["file"],
                "uri": (out_path / variant["file"]).resolve().as_uri(),
                "dims": variant["dims"],
                "status": "TITLE-OFF",
                "passed": True,
                "meta": "cover without copy",
            }
        )

    cols = min(max(len(tiles), 1), 4)
    rows = math.ceil(len(tiles) / cols)

    pad_x = 36
    gap = 24
    tile_w = 276
    tile_img_h = 368  # 3:4 aspect ratio
    tile_footer_h = 66
    tile_total_h = tile_img_h + tile_footer_h
    header_h = 84

    css_w = pad_x * 2 + cols * tile_w + max(0, cols - 1) * gap
    css_h = header_h + rows * tile_total_h + max(0, rows - 1) * gap + 40

    tile_html_parts: list[str] = []
    for t in tiles:
        pill_cls = (
            "pill title-off"
            if t["status"] == "TITLE-OFF"
            else ("pill pass" if t["passed"] else "pill fail")
        )
        tile_html_parts.append(
            f"""
            <div class="tile">
              <div class="thumb-wrap">
                <img src="{html_lib.escape(t['uri'], quote=True)}" alt="{html_lib.escape(t['file'], quote=True)}" />
              </div>
              <div class="tile-foot">
                <div class="tile-top">
                  <span class="fname">{html_lib.escape(t['file'])}</span>
                  <span class="{pill_cls}">{html_lib.escape(t['status'])}</span>
                </div>
                <div class="tile-meta">{html_lib.escape(t['dims'])} · {html_lib.escape(t['meta'])}</div>
              </div>
            </div>
            """
        )

    summary_cls = "summary-pill pass" if qa_report["failed"] == 0 else "summary-pill fail"
    summary_text = f"{qa_report['passed']}/{qa_report['total']} PASS"
    if qa_report["failed"] > 0:
        summary_text = f"{qa_report['failed']} FAILED / {qa_report['total']}"

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: {css_w}px;
    height: {css_h}px;
    overflow: hidden;
    background: #f5f5f7;
    color: #1d1d1f;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'PingFang SC', 'Hiragino Sans GB', sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .sheet {{
    padding: 24px {pad_x}px 32px;
  }}
  .header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 16px;
    margin-bottom: 20px;
    border-bottom: 1px solid #d2d2d7;
  }}
  .h-left {{ display: flex; flex-direction: column; gap: 4px; }}
  .h-title {{ font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
  .h-sub {{ font-size: 13px; color: #6e6e73; }}
  .summary-pill {{
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.04em;
  }}
  .summary-pill.pass {{ background: #e3f7eb; color: #0a7a3d; }}
  .summary-pill.fail {{ background: #fde8e8; color: #c81e1e; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat({cols}, {tile_w}px);
    gap: {gap}px;
  }}
  .tile {{
    width: {tile_w}px;
    background: #ffffff;
    border-radius: 14px;
    border: 1px solid #e5e5ea;
    overflow: hidden;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
  }}
  .thumb-wrap {{
    width: {tile_w}px;
    height: {tile_img_h}px;
    background: #ebebf0;
    overflow: hidden;
    border-bottom: 1px solid #e5e5ea;
  }}
  .thumb-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .tile-foot {{
    height: {tile_footer_h}px;
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 5px;
  }}
  .tile-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }}
  .fname {{
    font-size: 13px;
    font-weight: 700;
    color: #1d1d1f;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .pill {{
    flex-shrink: 0;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.05em;
  }}
  .pill.pass {{ background: #e3f7eb; color: #0a7a3d; }}
  .pill.fail {{ background: #fde8e8; color: #c81e1e; }}
  .pill.title-off {{ background: #e6f0ff; color: #0071e3; }}
  .tile-meta {{
    font-size: 10.5px;
    color: #6e6e73;
    font-family: 'SF Mono', Menlo, monospace;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
</style>
</head>
<body>
  <div class="sheet">
    <div class="header">
      <div class="h-left">
        <div class="h-title">Card Contact Sheet · theme: {html_lib.escape(qa_report['theme'])}</div>
        <div class="h-sub">{html_lib.escape(badge or 'No badge')} · {qa_report['total']} cards rendered</div>
      </div>
      <div class="{summary_cls}">{html_lib.escape(summary_text)}</div>
    </div>
    <div class="grid">
      {''.join(tile_html_parts)}
    </div>
  </div>
</body>
</html>
"""
    sheet_html = out_path / "_contact_sheet.html"
    sheet_png = out_path / "contact_sheet.png"
    sheet_html.write_text(doc, encoding="utf-8")
    try:
        _render_html_with_chrome(
            chrome_bin=chrome_bin,
            html_path=sheet_html,
            png_path=sheet_png,
            css_w=css_w,
            css_h=css_h,
            scale=2,
            collect_qa=False,
        )
    finally:
        sheet_html.unlink(missing_ok=True)
    return sheet_png


def build_from_spec(
    spec_path: Path | str,
    out_dir: Path | str | None = None,
    theme_override: str | None = None,
    only: list[str] | None = None,
    title_off: bool = False,
    contact_sheet: bool = True,
    allow_overflow: bool = False,
    chrome: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Render all (or selected) cards from a JSON spec, write qa.json & contact_sheet.png."""
    spec_file = Path(spec_path).resolve()
    spec = load_spec(spec_file)

    theme = str(theme_override).strip() if theme_override else spec["theme"]
    if theme not in SUPPORTED_THEMES:
        raise ValueError(
            f"Unsupported theme {theme!r}. Supported: {', '.join(SUPPORTED_THEMES)}"
        )

    width = int(spec["width"])
    height = int(spec["height"])
    scale = int(spec["scale"])
    css_w = max(1, round(width / scale))
    css_h = max(1, round(height / scale))
    badge = spec["badge"]
    base_dir = spec_file.parent

    out_path = Path(out_dir).resolve() if out_dir is not None else spec_file.parent
    css_text, decor_html, extra_bg_path = resolve_theme_assets(theme, HERE)

    cards = spec["cards"]
    if only:
        cards = [c for c in cards if _matches_only_filter(c["id"], only)]
        if not cards:
            raise ValueError(f"--only matched zero cards: {', '.join(only)}")

    has_explicit_cover = any(c.get("role") == "cover" for c in cards)

    if dry_run:
        preview_cards: list[dict[str, Any]] = []
        for idx, card in enumerate(cards):
            card_id = card["id"]
            html_doc = render_card_html(
                card=card,
                css=css_text,
                decor=decor_html,
                theme=theme,
                badge=badge,
                title_off=False,
                base_dir=base_dir,
                extra_bg_path=extra_bg_path,
                width=width,
                height=height,
                scale=scale,
            )
            wants_title_off = bool(card.get("title_off")) or (
                title_off
                and (card.get("role") == "cover" or (not has_explicit_cover and idx == 0))
            )
            entry: dict[str, Any] = {
                "id": card_id,
                "file": f"{card_id}.png",
                "width": width,
                "height": height,
                "html_bytes": len(html_doc.encode("utf-8")),
                "passed": True,
            }
            if wants_title_off:
                toff_doc = render_card_html(
                    card=card,
                    css=css_text,
                    decor=decor_html,
                    theme=theme,
                    badge=badge,
                    title_off=True,
                    base_dir=base_dir,
                    extra_bg_path=extra_bg_path,
                    width=width,
                    height=height,
                    scale=scale,
                )
                entry["title_off_file"] = f"{card_id}-title-off.png"
                entry["title_off_html_bytes"] = len(toff_doc.encode("utf-8"))
            preview_cards.append(entry)

        return {
            "theme": theme,
            "dry_run": True,
            "out_dir": str(out_path),
            "total": len(preview_cards),
            "passed": len(preview_cards),
            "failed": 0,
            "cards": preview_cards,
        }

    chrome_bin = find_chrome(chrome)
    if not chrome_bin:
        raise RuntimeError(
            "Chrome/Chromium executable not found. Pass --chrome or set DANQING_CHROME."
        )

    out_path.mkdir(parents=True, exist_ok=True)

    card_reports: list[dict[str, Any]] = []
    title_off_tiles: list[dict[str, str]] = []

    for idx, card in enumerate(cards):
        card_id = card["id"]
        png_path = out_path / f"{card_id}.png"
        html_path = out_path / f"_{card_id}.html"
        html_doc = render_card_html(
            card=card,
            css=css_text,
            decor=decor_html,
            theme=theme,
            badge=badge,
            title_off=False,
            base_dir=base_dir,
            extra_bg_path=extra_bg_path,
            width=width,
            height=height,
            scale=scale,
            include_qa_script=True,
        )
        html_path.write_text(html_doc, encoding="utf-8")
        try:
            dom_qa = _render_html_with_chrome(
                chrome_bin=chrome_bin,
                html_path=html_path,
                png_path=png_path,
                css_w=css_w,
                css_h=css_h,
                scale=scale,
                collect_qa=True,
            )
        finally:
            html_path.unlink(missing_ok=True)

        actual_w, actual_h = read_png_dimensions(png_path)
        dimensions_ok = actual_w == width and actual_h == height

        content_bottom = dom_qa["content_bottom"] if dom_qa else None
        badge_top = dom_qa["badge_top"] if dom_qa else None
        overflow_y = bool(dom_qa["overflow_y"]) if dom_qa else False
        overflow_x = bool(dom_qa["overflow_x"]) if dom_qa else False
        badge_overlap = bool(dom_qa["badge_overlap"]) if dom_qa else False
        passed = dimensions_ok and (not overflow_y) and (not overflow_x) and (not badge_overlap)

        entry = {
            "id": card_id,
            "file": png_path.name,
            "width": actual_w,
            "height": actual_h,
            "content_bottom": content_bottom,
            "badge_top": badge_top,
            "overflow_y": overflow_y,
            "overflow_x": overflow_x,
            "badge_overlap": badge_overlap,
            "dimensions_ok": dimensions_ok,
            "passed": passed,
        }

        wants_title_off = bool(card.get("title_off")) or (
            title_off
            and (card.get("role") == "cover" or (not has_explicit_cover and idx == 0))
        )
        if wants_title_off:
            toff_png = out_path / f"{card_id}-title-off.png"
            toff_html = out_path / f"_{card_id}-title-off.html"
            toff_doc = render_card_html(
                card=card,
                css=css_text,
                decor=decor_html,
                theme=theme,
                badge=badge,
                title_off=True,
                base_dir=base_dir,
                extra_bg_path=extra_bg_path,
                width=width,
                height=height,
                scale=scale,
                include_qa_script=False,
            )
            toff_html.write_text(toff_doc, encoding="utf-8")
            try:
                _render_html_with_chrome(
                    chrome_bin=chrome_bin,
                    html_path=toff_html,
                    png_path=toff_png,
                    css_w=css_w,
                    css_h=css_h,
                    scale=scale,
                    collect_qa=False,
                )
            finally:
                toff_html.unlink(missing_ok=True)
            tw, th = read_png_dimensions(toff_png)
            entry["title_off_file"] = toff_png.name
            title_off_tiles.append({"file": toff_png.name, "dims": f"{tw}×{th}"})

        card_reports.append(entry)

    passed_count = sum(1 for c in card_reports if c["passed"])
    failed_count = len(card_reports) - passed_count

    qa_report: dict[str, Any] = {
        "theme": theme,
        "total": len(card_reports),
        "passed": passed_count,
        "failed": failed_count,
        "cards": card_reports,
    }

    qa_path = out_path / "qa.json"
    qa_path.write_text(
        json.dumps(qa_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if contact_sheet and card_reports:
        sheet_png = _render_contact_sheet(
            chrome_bin=chrome_bin,
            out_path=out_path,
            qa_report=qa_report,
            badge=badge,
            title_off_tiles=title_off_tiles,
        )
        qa_report["contact_sheet"] = sheet_png.name

    qa_report["qa_path"] = str(qa_path)
    qa_report["out_dir"] = str(out_path)
    qa_report["allow_overflow"] = allow_overflow
    return qa_report


def _run_legacy_inline(chrome_override: str | None = None) -> int:
    """Backward-compatible runner when invoked with no --spec argument."""
    chrome_bin = find_chrome(chrome_override or CHROME)
    if not chrome_bin:
        print(
            "Error: Chrome/Chromium executable not found. Pass --chrome or set DANQING_CHROME.",
            file=sys.stderr,
        )
        return 2

    css_text, decor_html, extra_bg = resolve_theme_assets(THEME, HERE)
    for name, inner in CARDS:
        doc = render_card_html(
            card={"id": name, "html": inner},
            css=css_text,
            decor=decor_html,
            theme=THEME,
            badge=BADGE,
            title_off=False,
            base_dir=HERE,
            extra_bg_path=extra_bg,
            include_qa_script=False,
        )
        hp = HERE / f"_{name}.html"
        pp = HERE / f"{name}.png"
        hp.write_text(doc, encoding="utf-8")
        try:
            _render_html_with_chrome(
                chrome_bin=chrome_bin,
                html_path=hp,
                png_path=pp,
                css_w=540,
                css_h=720,
                scale=2,
                collect_qa=False,
            )
        finally:
            hp.unlink(missing_ok=True)
        print(name, "->", pp.exists())
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="丹青 v2 图文卡片渲染与视觉质检引擎（1080×1440）"
    )
    parser.add_argument("--spec", help="JSON 卡片规格文件路径（不传则运行向后兼容内联模式）")
    parser.add_argument("--out", help="输出目录（默认与 --spec 同目录）")
    parser.add_argument(
        "--theme",
        choices=SUPPORTED_THEMES,
        help="覆盖 spec 中的 theme",
    )
    parser.add_argument(
        "--only",
        help="仅渲染指定卡片 ID（逗号分隔，支持前缀如 P1,P3 或完整 ID 如 P1-cover）",
    )
    parser.add_argument(
        "--title-off",
        action="store_true",
        help="为封面/标记卡片额外输出无字版 <id>-title-off.png",
    )
    parser.add_argument(
        "--no-contact-sheet",
        action="store_true",
        help="不生成 contact_sheet.png 总览表",
    )
    parser.add_argument(
        "--allow-overflow",
        action="store_true",
        help="即使 qa.json 存在溢出/重叠也返回退出码 0",
    )
    parser.add_argument("--chrome", help="显式指定 Chrome/Chromium 可执行文件路径")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅校验规格与组装 HTML，不启动 Chrome、不写磁盘",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if not args.spec:
        return _run_legacy_inline(chrome_override=args.chrome)

    only_list = (
        [item.strip() for item in args.only.split(",") if item.strip()]
        if args.only
        else None
    )

    try:
        result = build_from_spec(
            spec_path=args.spec,
            out_dir=args.out,
            theme_override=args.theme,
            only=only_list,
            title_off=args.title_off,
            contact_sheet=not args.no_contact_sheet,
            allow_overflow=args.allow_overflow,
            chrome=args.chrome,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if result.get("dry_run"):
        print(
            f"[dry-run] theme={result['theme']} cards={result['total']} out={result['out_dir']}"
        )
        for item in result["cards"]:
            extra = f" (+ {item['title_off_file']})" if "title_off_file" in item else ""
            print(f"  - {item['id']} -> {item['file']} ({item['html_bytes']} bytes){extra}")
        return 0

    for item in result["cards"]:
        status = "PASS" if item["passed"] else "FAIL"
        flags: list[str] = []
        if not item["dimensions_ok"]:
            flags.append(f"dims={item['width']}x{item['height']}")
        if item["overflow_y"]:
            flags.append("overflow_y")
        if item["overflow_x"]:
            flags.append("overflow_x")
        if item["badge_overlap"]:
            flags.append("badge_overlap")
        detail = f" [{', '.join(flags)}]" if flags else ""
        toff = f" (+ {item['title_off_file']})" if "title_off_file" in item else ""
        print(
            f"[{status}] {item['id']} -> {item['file']} ({item['width']}x{item['height']}){toff}{detail}"
        )

    print(
        f"Summary: {result['passed']}/{result['total']} passed | qa={result['qa_path']}"
        + (
            f" | sheet={Path(result['out_dir']) / result['contact_sheet']}"
            if result.get("contact_sheet")
            else ""
        )
    )

    if result["failed"] > 0 and not args.allow_overflow:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

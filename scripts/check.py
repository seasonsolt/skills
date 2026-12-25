#!/usr/bin/env python3
"""Run the repository's portable checks."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    import yaml
except ImportError as exc:  # pragma: no cover - exercised by the setup contract
    raise SystemExit("PyYAML is required: python -m pip install pyyaml") from exc


ROOT = Path(__file__).resolve().parents[1]
INLINE_LINK = re.compile(
    r"!?\[[^\]]*\]\(\s*(<[^>\n]+>|[^)\s]+)"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
REFERENCE_LINK = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>\n]+>|\S+)", re.MULTILINE)
SKILL_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PROMPT_SKILL_TOKEN = re.compile(r"(?<![A-Za-z0-9_$-])\$([a-z][a-z0-9-]*)")
PERSONAL_HOME_PATH = re.compile(r"(?<![A-Za-z0-9._-])/(?:Users|home)/([A-Za-z0-9._-]+)/")
ALLOWED_HOME_USERS = frozenset(
    {
        "alice",
        "bob",
        "dev",
        "developer",
        "example",
        "me",
        "runner",
        "test",
        "testuser",
        "user",
        "username",
        "workspace",
        "you",
        "your-name",
        "yourname",
    }
)
BINARY_EXTENSIONS = frozenset(
    {
        ".gif",
        ".gz",
        ".ico",
        ".jpeg",
        ".jpg",
        ".otf",
        ".pdf",
        ".png",
        ".pyc",
        ".pyo",
        ".ttf",
        ".webp",
        ".woff",
        ".woff2",
        ".zip",
    }
)
WALK_SKIP_DIRS = frozenset({".git", ".pytest_cache"})
WALK_SKIP_PREFIXES = (
    Path("marketing/writing-skill-trainer/runs"),
    Path("marketing/writing-skill-trainer/.cache"),
    Path("posts"),
    Path("skills/xiaohongshu-content/posts"),
)


def in_git_repo() -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return [ROOT / path.decode() for path in result.stdout.split(b"\0") if path]


def walk_files() -> list[Path]:
    collected: list[Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in WALK_SKIP_DIRS for part in rel.parts):
            continue
        if any(rel == prefix or prefix in rel.parents for prefix in WALK_SKIP_PREFIXES):
            continue
        collected.append(path)
    return collected


def repository_files() -> list[Path]:
    if not in_git_repo():
        return walk_files()
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    paths = [ROOT / path.decode() for path in result.stdout.split(b"\0") if path]
    return [path for path in paths if path.is_file()]


def parse_skill_frontmatter(path: Path) -> tuple[dict | None, str | None]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing YAML frontmatter"
    try:
        end = lines.index("---", 1)
        data = yaml.safe_load("\n".join(lines[1:end]))
    except (ValueError, yaml.YAMLError) as exc:
        return None, f"invalid YAML frontmatter: {exc}"
    if not isinstance(data, dict):
        return None, "frontmatter must be a mapping"
    return data, None


def check_skill(path: Path) -> list[str]:
    rel = path.relative_to(ROOT)
    data, err = parse_skill_frontmatter(path)
    if err is not None:
        return [f"{rel}: {err}"]
    assert data is not None
    errors = [
        f"{rel}: frontmatter {key!r} must be a non-empty string"
        for key in ("name", "description")
        if not isinstance(data.get(key), str) or not data[key].strip()
    ]
    errors.extend(
        f"{rel}: unexpected frontmatter key {key!r}"
        for key in sorted(data.keys() - SKILL_KEYS)
    )
    name = data.get("name")
    if isinstance(name, str) and not SKILL_NAME.fullmatch(name):
        errors.append(f"{rel}: invalid skill name {name!r}")
    return errors


def check_openai_yaml(path: Path) -> list[str]:
    rel = path.relative_to(ROOT)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{rel}: invalid YAML: {exc}"]
    interface = data.get("interface") if isinstance(data, dict) else None
    if not isinstance(interface, dict):
        return [f"{rel}: interface must be a mapping"]
    errors = [
        f"{rel}: interface.{key} must be a non-empty string"
        for key in ("display_name", "short_description", "default_prompt")
        if not isinstance(interface.get(key), str) or not interface[key].strip()
    ]
    short = interface.get("short_description")
    if isinstance(short, str) and not 25 <= len(short) <= 64:
        errors.append(f"{rel}: interface.short_description must be 25-64 characters")
    skill_name = path.parent.parent.name
    prompt = interface.get("default_prompt")
    if isinstance(prompt, str) and f"${skill_name}" not in prompt:
        errors.append(f"{rel}: interface.default_prompt must mention ${skill_name}")
    return errors


def extract_markdown_targets(text: str) -> list[tuple[int, str]]:
    targets: list[tuple[int, str]] = []
    for match in (*INLINE_LINK.finditer(text), *REFERENCE_LINK.finditer(text)):
        target = match.group(1).strip("<>")
        line = text.count("\n", 0, match.start()) + 1
        targets.append((line, target))
    return targets


def check_markdown(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors = []
    for line, target in extract_markdown_targets(text):
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith("/"):
            continue
        linked = path.parent / unquote(parsed.path)
        if not linked.exists():
            errors.append(f"{path.relative_to(ROOT)}:{line}: missing link target {target!r}")
    return errors


def check_skills_layout() -> list[str]:
    errors: list[str] = []
    skills_dir = ROOT / "skills"
    if not skills_dir.is_dir():
        return ["skills/: missing skills directory"]

    readme_path = ROOT / "README.md"
    readme_linked_paths: set[str] = set()
    if not readme_path.is_file():
        errors.append("README.md: missing repository README")
    else:
        readme_text = readme_path.read_text(encoding="utf-8")
        for _, target in extract_markdown_targets(readme_text):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            normalized = unquote(parsed.path)
            while normalized.startswith("./"):
                normalized = normalized[2:]
            normalized = normalized.rstrip("/")
            if normalized:
                readme_linked_paths.add(normalized)

    skill_dirs = sorted(
        entry for entry in skills_dir.iterdir() if entry.is_dir() and not entry.name.startswith(".")
    )
    if not skill_dirs:
        return ["skills/: no skill directories found"]

    for skill_dir in skill_dirs:
        skill_name = skill_dir.name
        skill_md = skill_dir / "SKILL.md"
        openai_yaml = skill_dir / "agents" / "openai.yaml"
        if not skill_md.is_file():
            errors.append(f"skills/{skill_name}: missing SKILL.md")
        else:
            data, err = parse_skill_frontmatter(skill_md)
            if err is None and data is not None:
                fm_name = data.get("name")
                if isinstance(fm_name, str) and fm_name != skill_name:
                    errors.append(
                        f"skills/{skill_name}/SKILL.md: frontmatter name {fm_name!r} "
                        f"must match directory name {skill_name!r}"
                    )
        if not openai_yaml.is_file():
            errors.append(f"skills/{skill_name}: missing agents/openai.yaml")
        if readme_path.is_file() and f"skills/{skill_name}" not in readme_linked_paths:
            errors.append(
                f"README.md: missing catalog link to 'skills/{skill_name}/'"
            )
    return errors


def check_plugin_manifest() -> list[str]:
    manifest_path = ROOT / ".codex-plugin" / "plugin.json"
    rel = ".codex-plugin/plugin.json"
    if not manifest_path.is_file():
        return [f"{rel}: missing Codex plugin manifest"]

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"{rel}: invalid JSON: {exc}"]

    if not isinstance(data, dict):
        return [f"{rel}: manifest root must be a JSON object"]

    errors: list[str] = []
    for key in ("name", "version", "description", "skills"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{rel}: required field {key!r} must be a non-empty string")

    skills_dir: Path | None = None
    skills_rel = data.get("skills")
    if isinstance(skills_rel, str) and skills_rel.strip():
        candidate = (ROOT / skills_rel).resolve()
        if not candidate.is_dir():
            errors.append(f"{rel}: skills directory {skills_rel!r} does not exist")
        else:
            skills_dir = candidate

    interface = data.get("interface")
    if not isinstance(interface, dict):
        errors.append(f"{rel}: 'interface' must be an object")
        return errors

    for key in ("displayName", "shortDescription", "longDescription", "developerName", "category"):
        value = interface.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{rel}: interface.{key} must be a non-empty string")

    default_prompts = interface.get("defaultPrompt")
    if (
        not isinstance(default_prompts, list)
        or not default_prompts
        or not all(isinstance(item, str) and item.strip() for item in default_prompts)
    ):
        errors.append(f"{rel}: interface.defaultPrompt must be a non-empty list of strings")
        return errors

    tokens_seen = 0
    for idx, prompt in enumerate(default_prompts):
        for match in PROMPT_SKILL_TOKEN.finditer(prompt):
            token = match.group(1)
            tokens_seen += 1
            if skills_dir is not None and not (skills_dir / token).is_dir():
                errors.append(
                    f"{rel}: interface.defaultPrompt[{idx}] references missing skill '${token}'"
                )
    if tokens_seen == 0:
        errors.append(f"{rel}: interface.defaultPrompt must reference at least one $skill-name")
    return errors


def forbidden_artifact_reason(rel: Path) -> str | None:
    if "__pycache__" in rel.parts:
        return "forbidden __pycache__ artifact"
    if rel.name == ".DS_Store":
        return "forbidden .DS_Store file"
    if rel.suffix in {".pyc", ".pyo"}:
        return "forbidden Python bytecode artifact"
    if rel.name == ".env" or (rel.name.startswith(".env.") and not rel.name.endswith(".example")):
        return "forbidden .env file (only *.env.example is allowed)"
    return None


def check_hygiene(files: list[Path]) -> list[str]:
    errors: list[str] = []
    seen_paths: set[Path] = set()
    artifact_candidates: list[Path] = []

    if in_git_repo():
        for path in tracked_files():
            if path not in seen_paths:
                seen_paths.add(path)
                artifact_candidates.append(path)
    for path in files:
        if path not in seen_paths:
            seen_paths.add(path)
            artifact_candidates.append(path)

    for path in sorted(artifact_candidates):
        rel = path.relative_to(ROOT)
        reason = forbidden_artifact_reason(rel)
        if reason is not None:
            errors.append(f"{rel}: {reason}")

    for path in files:
        if path.suffix.lower() in BINARY_EXTENSIONS:
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT)
        for match in PERSONAL_HOME_PATH.finditer(text):
            username = match.group(1).lower()
            if username in ALLOWED_HOME_USERS:
                continue
            line = text.count("\n", 0, match.start()) + 1
            errors.append(
                f"{rel}:{line}: hardcoded personal home path {match.group(0)!r}"
            )
    return errors


def run(label: str, command: list[str]) -> bool:
    print(f"==> {label}", flush=True)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(command, cwd=ROOT, env=env).returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="skip the slow Java skill tests")
    quick = parser.parse_args().quick
    files = repository_files()
    errors: list[str] = []

    errors.extend(check_skills_layout())
    errors.extend(check_plugin_manifest())
    errors.extend(check_hygiene(files))

    for path in files:
        try:
            if path.name == "SKILL.md":
                errors.extend(check_skill(path))
            if path.name == "openai.yaml" and path.parent.name == "agents":
                errors.extend(check_openai_yaml(path))
            if path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
            elif path.suffix == ".md":
                errors.extend(check_markdown(path))
            elif path.suffix == ".py":
                compile(path.read_bytes(), str(path), "exec")
        except (UnicodeDecodeError, json.JSONDecodeError, SyntaxError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")

    ruby_files = [str(path.relative_to(ROOT)) for path in files if path.suffix == ".rb"]
    if ruby_files and not shutil.which("ruby"):
        errors.append("Ruby is required to syntax-check .rb files")
    for path in ruby_files:
        if not run(f"ruby -c {path}", ["ruby", "-c", path]):
            errors.append(f"{path}: Ruby syntax check failed")

    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1

    checks: list[tuple[str, list[str]]] = [
        (
            "write-daily-report tests",
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "skills/write-daily-report/scripts",
                "-p",
                "test_*.py",
            ],
        ),
        (
            "writing-skill-trainer tests",
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "skills/writing-skill-trainer/scripts",
                "-p",
                "test_*.py",
            ],
        ),
        (
            "xiaohongshu-content note_lint --strict",
            [
                sys.executable,
                "skills/xiaohongshu-content/scripts/note_lint.py",
                "skills/xiaohongshu-content/examples/note.template.md",
                "skills/xiaohongshu-content/examples/note.v2-sample.md",
                "--strict",
            ],
        ),
        (
            "xiaohongshu-content build_cards --dry-run",
            [
                sys.executable,
                "skills/xiaohongshu-content/assets/card-template/build_cards.py",
                "--spec",
                "skills/xiaohongshu-content/assets/card-template/sample_spec.json",
                "--dry-run",
            ],
        ),
        (
            "xiaohongshu-content tests",
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "skills/xiaohongshu-content/tests",
                "-v",
            ],
        ),
    ]
    if not quick:
        checks.append(
            (
                "java-unit-test-hardening tests",
                [sys.executable, "-m", "pytest", "skills/java-unit-test-hardening/tests", "-q"],
            )
        )

    tests_ok = True
    for label, command in checks:
        if not run(label, command):
            tests_ok = False

    if tests_ok:
        print(f"All checks passed{' (quick)' if quick else ''}.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

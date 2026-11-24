#!/usr/bin/env python3
"""Fast, dependency-free checks for this repository's documentation rules."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".serena", ".venv", "harness2"}
FORBIDDEN = re.compile(
    r"https?://|www\.|youtube|video|видео|arxiv|huggingface\.co|"
    r"(?<!\w)\[\d{1,3}\]|/Users/|source-researcher|source-research",
    re.IGNORECASE,
)
LINK = re.compile(r"\[[^]]+\]\(([^)]+)\)")
FRONTMATTER = {
    "name": re.compile(r"^name:\s*(.+)$", re.MULTILINE),
    "description": re.compile(r"^description:\s*(.+)$", re.MULTILINE),
}


def markdown_files() -> list[Path]:
    return [
        path
        for path in ROOT.rglob("*.md")
        if not any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts)
    ]


def check_markdown(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    relative = path.relative_to(ROOT)

    for line_number, line in enumerate(text.splitlines(), start=1):
        if line.rstrip() != line:
            errors.append(f"{relative}:{line_number}: trailing whitespace")

    if FORBIDDEN.search(text):
        errors.append(f"{relative}: forbidden URL, citation, video, or local-path reference")

    for target in LINK.findall(text):
        target = target.split("#", maxsplit=1)[0]
        if target and not (path.parent / target).resolve().exists():
            errors.append(f"{relative}: broken internal link: {target}")

    return errors


def check_skills() -> list[str]:
    errors: list[str] = []
    for skill_file in (ROOT / ".opencode/skills").glob("*/SKILL.md"):
        text = skill_file.read_text(encoding="utf-8")
        relative = skill_file.relative_to(ROOT)
        for field, pattern in FRONTMATTER.items():
            match = pattern.search(text)
            if not match:
                errors.append(f"{relative}: missing {field}")
            elif field == "name" and match.group(1).strip() != skill_file.parent.name:
                errors.append(f"{relative}: name must match directory ID")
    return errors


def main() -> int:
    errors: list[str] = []
    for path in markdown_files():
        errors.extend(check_markdown(path))
    errors.extend(check_skills())

    config_path = ROOT / ".opencode/opencode.jsonc"
    try:
        json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"{config_path.relative_to(ROOT)}: invalid JSON-compatible config: {error}")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print(f"Docs check passed ({len(markdown_files())} Markdown files, skills, and OpenCode config).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fast, dependency-free checks for this repository's documentation rules."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".serena", ".venv", "harness2"}
FORBIDDEN = re.compile(
    r"https?://|www\.|youtube|video|видео|arxiv|huggingface\.co|"
    r"(?<!\w)\[\d{1,3}\]|/Users/|source-researcher|source-research",
    re.IGNORECASE,
)
LINK = re.compile(r"!?\[[^]]*\]\(([^)]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
FRONTMATTER = {
    "name": re.compile(r"^name:\s*(.+)$", re.MULTILINE),
    "description": re.compile(r"^description:\s*(.+)$", re.MULTILINE),
}
AGENT_FRONTMATTER = {
    "description": re.compile(r"^description:\s*(.+)$", re.MULTILINE),
    "mode": re.compile(r"^mode:\s*(primary|subagent|all)\s*$", re.MULTILINE),
}


def markdown_files() -> list[Path]:
    return [
        path
        for path in ROOT.rglob("*.md")
        if not any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts)
    ]


def without_fenced_code(text: str) -> str:
    """Keep line count, but blank fenced code so links/headings inside it are ignored."""
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None and FENCE.match(line):
            fence = stripped[:3]
            lines.append("")
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            lines.append("")
            continue
        lines.append(line)
    return "\n".join(lines)


def strip_inline_markdown(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[*_~]", "", text)


def slugify(text: str) -> str:
    text = strip_inline_markdown(text).strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", "-", text).strip("-")


def heading_slugs(text: str) -> list[str]:
    """Approximate GitHub heading anchors, including duplicate suffixes."""
    slugs: list[str] = []
    seen: dict[str, int] = {}
    for line in without_fenced_code(text).splitlines():
        match = HEADING.match(line)
        if not match:
            continue
        base = slugify(match.group(2))
        if not base:
            continue
        count = seen.get(base, 0)
        seen[base] = count + 1
        slugs.append(base if count == 0 else f"{base}-{count}")
    return slugs


def link_targets(text: str) -> list[str]:
    return [target.strip() for target in LINK.findall(without_fenced_code(text))]


def reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def check_markdown(path: Path) -> list[str]:
    errors: list[str] = []
    relative = path.relative_to(ROOT)
    if path.is_symlink():
        return [f"{relative}: symlink not allowed"]
    text = path.read_text(encoding="utf-8")

    for line_number, line in enumerate(text.splitlines(), start=1):
        if line.rstrip() != line:
            errors.append(f"{relative}:{line_number}: trailing whitespace")

    if FORBIDDEN.search(text):
        errors.append(f"{relative}: forbidden URL, citation, video, or local-path reference")

    for target in link_targets(text):
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target.startswith(("mailto:", "tel:")):
            continue
        file_part, _, anchor = target.partition("#")
        file_part = file_part.split("?", maxsplit=1)[0]
        anchor = unquote(anchor)
        target_path = (path.parent / file_part).resolve() if file_part else path.resolve()
        try:
            target_path.relative_to(ROOT)
        except ValueError:
            errors.append(f"{relative}: link escapes repository: {file_part}")
            continue

        if file_part and not target_path.exists():
            errors.append(f"{relative}: broken internal link: {file_part}")
            continue
        if not anchor or not target_path.is_file() or target_path.suffix.lower() != ".md":
            continue
        try:
            target_text = target_path.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(f"{relative}: unreadable link target: {target}: {error}")
            continue
        if anchor not in set(heading_slugs(target_text)):
            errors.append(f"{relative}: broken internal anchor: {target}")

    return errors


def check_skills() -> list[str]:
    errors: list[str] = []
    for skill_file in (ROOT / ".opencode/skills").glob("*/SKILL.md"):
        relative = skill_file.relative_to(ROOT)
        if skill_file.is_symlink():
            errors.append(f"{relative}: symlink not allowed")
            continue
        text = skill_file.read_text(encoding="utf-8")
        for field, pattern in FRONTMATTER.items():
            match = pattern.search(text)
            if not match:
                errors.append(f"{relative}: missing {field}")
            elif not match.group(1).strip():
                errors.append(f"{relative}: empty {field}")
            elif field == "name" and match.group(1).strip() != skill_file.parent.name:
                errors.append(f"{relative}: name must match directory ID")
    return errors


def check_agents() -> list[str]:
    errors: list[str] = []
    for agent_file in (ROOT / ".opencode/agents").glob("*.md"):
        relative = agent_file.relative_to(ROOT)
        if agent_file.is_symlink():
            errors.append(f"{relative}: symlink not allowed")
            continue
        text = agent_file.read_text(encoding="utf-8")
        for field, pattern in AGENT_FRONTMATTER.items():
            match = pattern.search(text)
            if not match:
                errors.append(f"{relative}: missing or invalid {field}")
            elif not match.group(1).strip():
                errors.append(f"{relative}: empty {field}")
        body = text.split("---", maxsplit=2)
        if len(body) < 3 or not body[2].strip():
            errors.append(f"{relative}: missing instruction body")
    return errors


def main() -> int:
    errors: list[str] = []
    for path in markdown_files():
        errors.extend(check_markdown(path))
    errors.extend(check_skills())
    errors.extend(check_agents())

    config_path = ROOT / ".opencode/opencode.jsonc"
    if config_path.is_symlink():
        errors.append(f"{config_path.relative_to(ROOT)}: symlink not allowed")
    else:
        try:
            json.loads(
                config_path.read_text(encoding="utf-8"),
                object_pairs_hook=reject_duplicate_keys,
            )
        except (OSError, json.JSONDecodeError, ValueError) as error:
            errors.append(f"{config_path.relative_to(ROOT)}: invalid JSON-compatible config: {error}")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print(f"Docs check passed ({len(markdown_files())} Markdown files, skills, agents, and OpenCode config).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

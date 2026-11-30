#!/usr/bin/env python3
"""Measure repository prompt/config source size without estimating tokens."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "node_modules", "harness2", "__pycache__"}
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---(?:\s*\n|\Z)", re.DOTALL)


def _value(line: str, key: str) -> str:
    prefix = f"{key}:"
    if not line.startswith(prefix):
        return ""
    value = line[len(prefix):].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    return value


def skill_sizes(text: str) -> tuple[int, int]:
    """Return name+description chars and on-demand body chars."""
    match = FRONTMATTER.match(text)
    if not match:
        return 0, len(text)
    fields = match.group(1).splitlines()
    metadata_chars = sum(
        len(value)
        for line in fields
        for value in (_value(line, "name"), _value(line, "description"))
    )
    return metadata_chars, len(text[match.end():])


def _files(root: Path, relative: str, suffix: str) -> list[Path]:
    base = root / relative
    if not base.exists():
        return []
    return sorted(
        path for path in base.rglob(f"*{suffix}")
        if path.is_file()
        and not path.is_symlink()
        and not (SKIP_DIRS & set(path.relative_to(root).parts))
    )


def inventory(root: Path = ROOT) -> dict[str, int]:
    instructions = [path for path in _files(root, ".", ".md") if path.name == "AGENTS.md"]
    skills = _files(root, ".opencode/skills", "SKILL.md")
    agents = _files(root, ".opencode/agents", ".md")
    config = root / ".opencode" / "opencode.jsonc"

    skill_metadata_chars = 0
    skill_body_chars = 0
    for path in skills:
        metadata, body = skill_sizes(path.read_text(encoding="utf-8"))
        skill_metadata_chars += metadata
        skill_body_chars += body

    return {
        "instruction_files": len(instructions),
        "instruction_chars": sum(len(path.read_text(encoding="utf-8")) for path in instructions),
        "skills": len(skills),
        "skill_metadata_chars": skill_metadata_chars,
        "skill_body_chars_on_demand": skill_body_chars,
        "agents": len(agents),
        "agent_definition_chars": sum(len(path.read_text(encoding="utf-8")) for path in agents),
        "config_chars": (
            len(config.read_text(encoding="utf-8"))
            if config.exists() and not config.is_symlink()
            else 0
        ),
    }


def main() -> None:
    result = inventory()
    print("Repository prompt/config source inventory (characters; not token counts)")
    print(f"Instruction files: {result['instruction_files']} ({result['instruction_chars']} chars)")
    print(
        f"Skills: {result['skills']}; metadata {result['skill_metadata_chars']} chars; "
        f"on-demand bodies {result['skill_body_chars_on_demand']} chars"
    )
    print(f"Agent definitions: {result['agents']} ({result['agent_definition_chars']} chars)")
    print(f"Project config: {result['config_chars']} chars (not equivalent to transmitted context)")
    print("Actual prompt serialization and token usage depend on the host, activation, and provider telemetry.")


if __name__ == "__main__":
    main()

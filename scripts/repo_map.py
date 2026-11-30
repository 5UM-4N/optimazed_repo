#!/usr/bin/env python3
"""Build a compact, deterministic map of a repository without reading file contents."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path


ALWAYS_SKIP = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    ".mypy_cache",
    ".pytest_cache",
    ".serena",
    ".idea",
    ".vscode",
    ".next",
    "__pycache__",
    "node_modules",
    "venv",
}
TOP_LEVEL_SKIP = {"build", "coverage", "dist", "harness2", "work"}
ENTRY_NAMES = {
    "README.md",
    "AGENTS.md",
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "go.mod",
    "Makefile",
    "Dockerfile",
    "docker-compose.yml",
}
def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        relative_dir = Path(dirpath).relative_to(root)
        kept: list[str] = []
        for name in dirnames:
            if name in ALWAYS_SKIP:
                continue
            if not relative_dir.parts and name in TOP_LEVEL_SKIP:
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = Path(dirpath) / name
            if path.is_file() and not path.is_symlink():
                files.append(path)
    return sorted(files)


def language_of(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".jsx": "JavaScript",
        ".go": "Go",
        ".rs": "Rust",
        ".java": "Java",
        ".kt": "Kotlin",
        ".rb": "Ruby",
        ".php": "PHP",
        ".cs": "C#",
        ".c": "C",
        ".cc": "C++",
        ".cpp": "C++",
        ".h": "C/C++ header",
        ".md": "Markdown",
        ".json": "JSON",
        ".yaml": "YAML",
        ".yml": "YAML",
        ".toml": "TOML",
        ".sh": "Shell",
        ".sql": "SQL",
    }.get(suffix, suffix or "(none)")


def is_test(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    parts = [part.lower() for part in relative.parts[:-1]]
    name = path.name.lower()
    if any(part in {"test", "tests", "__tests__"} for part in parts):
        return True
    return (
        name.startswith("test_")
        or "_test." in name
        or ".test." in name
        or ".spec." in name
    )


def build_map(root: Path, max_files: int = 5000) -> dict:
    files = iter_files(root)
    truncated = len(files) > max_files
    files = files[:max_files]
    languages = Counter(language_of(path) for path in files)
    top_dirs = Counter(
        path.relative_to(root).parts[0]
        for path in files
        if len(path.relative_to(root).parts) > 1
    )
    entry_points = [
        str(path.relative_to(root))
        for path in files
        if path.name in ENTRY_NAMES or ".github/workflows/" in str(path.relative_to(root))
    ]
    tests = [str(path.relative_to(root)) for path in files if is_test(path, root)]
    docs = [str(path.relative_to(root)) for path in files if path.suffix.lower() == ".md"]
    return {
        "root": str(root),
        "files": len(files),
        "truncated": truncated,
        "languages": dict(languages.most_common()),
        "top_level_dirs": dict(top_dirs.most_common(20)),
        "entry_points": sorted(entry_points),
        "tests": len(tests),
        "test_files": tests[:50],
        "docs": len(docs),
        "doc_files": docs[:50],
    }


def print_map(result: dict) -> None:
    print("Repository map (filenames only; no file contents read)")
    print(f"Root: {result['root']}")
    print(f"Files: {result['files']}" + (" (truncated)" if result["truncated"] else ""))
    print("Languages:")
    for language, count in result["languages"].items():
        print(f"  {language}: {count}")
    print("Top-level dirs:")
    for name, count in result["top_level_dirs"].items():
        print(f"  {name}: {count}")
    print("Entry points:")
    for path in result["entry_points"] or ["(none found)"]:
        print(f"  {path}")
    print(f"Tests: {result['tests']}")
    print(f"Docs: {result['docs']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--max-files", type=int, default=5000)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2
    result = build_map(root, max_files=max(1, args.max_files))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_map(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

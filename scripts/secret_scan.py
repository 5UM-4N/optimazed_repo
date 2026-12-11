#!/usr/bin/env python3
"""Detect committed credentials in repository files without network access."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    ".serena",
    ".venv",
    "build",
    "dist",
    "graphify-out",
    "harness2",
    "node_modules",
    "reports",
    "work",
}
SKIP_SUFFIXES = {
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".pdf",
    ".png",
    ".pyc",
    ".so",
    ".webp",
    ".woff",
    ".woff2",
    ".zip",
}
MAX_BYTES = 1_000_000

PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
)


def tracked_files(root: Path) -> list[Path]:
    """Return git-tracked and untracked-unignored files, or every file without git metadata."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            capture_output=True,
            check=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return sorted(walk_files(root))

    names = [name for name in result.stdout.decode("utf-8", "replace").split("\0") if name]
    return [root / name for name in sorted(names)]


def walk_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        files.append(path)
    return files


def scan_text(relative: str, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, object]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for rule, pattern in PATTERNS:
            match = pattern.search(line)
            if match:
                findings.append(
                    {
                        "path": relative,
                        "line": line_number,
                        "rule": rule,
                        "column": match.start() + 1,
                    }
                )
    return findings


def scan_paths(paths: list[Path], root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, object]] = []
    for path in paths:
        try:
            if path.stat().st_size > MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        try:
            relative = str(path.resolve().relative_to(root.resolve()))
        except ValueError:
            relative = str(path)
        findings.extend(scan_text(relative, text))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="files to scan; default is git-tracked files")
    parser.add_argument("--json", action="store_true", help="print machine-readable findings")
    args = parser.parse_args(argv)

    if args.paths:
        paths = [Path(item).expanduser() for item in args.paths]
    else:
        paths = tracked_files(ROOT)

    findings = scan_paths(paths, ROOT)

    if args.json:
        print(json.dumps({"findings": findings}, ensure_ascii=False, indent=2))
    elif findings:
        for finding in findings:
            print(f"{finding['path']}:{finding['line']}: {finding['rule']}")
        print(f"Potential secrets found: {len(findings)}. Rotate the credential before rewriting history.")
    else:
        print(f"Secret scan passed ({len(paths)} file(s) checked).")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())

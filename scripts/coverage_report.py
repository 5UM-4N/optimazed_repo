#!/usr/bin/env python3
"""Measure line coverage of scripts and examples using the stdlib trace module.

No external dependencies: runs the unit test suite under `trace` and compares
executed lines with executable lines derived from the AST.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import sys
import trace
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET_DIRS = ("scripts", "examples")
EXCLUDED = {"scripts/coverage_report.py"}


def collect_targets() -> list[Path]:
    files = []
    for directory in TARGET_DIRS:
        root = ROOT / directory
        if root.is_dir():
            files.extend(
                path
                for path in sorted(root.rglob("*.py"))
                if "__pycache__" not in path.parts
                and str(path.relative_to(ROOT)) not in EXCLUDED
            )
    return files


def executable_lines(path: Path) -> set[int]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            lines.add(node.lineno)
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min", type=float, default=50.0, help="fail below this coverage percentage")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    targets = collect_targets()
    totals = {path: executable_lines(path) for path in targets}
    executed: dict[Path, set[int]] = {path: set() for path in targets}
    by_name = {path: path for path in targets}

    tracer = trace.Trace(count=1, trace=0, ignoremods=("unittest", "trace", "coverage_report"))
    suite = unittest.TestLoader().discover("tests", pattern="test_*.py", top_level_dir=str(ROOT / "tests"))
    errors, failures = tracer.runfunc(lambda: _run_suite(suite))

    counts = tracer.results().counts
    for key in counts:
        filename = key[0] if isinstance(key, tuple) else key
        path = by_name.get(Path(filename).resolve())
        if path is None:
            continue
        lineno = key[1] if isinstance(key, tuple) else -1
        if lineno > 0:
            executed[path].add(lineno)

    rows = []
    covered_total = 0
    executable_total = 0
    for path in targets:
        total = len(totals[path])
        covered = len(executed[path] & totals[path])
        covered_total += covered
        executable_total += total
        percent = (covered / total * 100.0) if total else 100.0
        rows.append({"file": str(path.relative_to(ROOT)), "covered": covered, "executable": total, "percent": round(percent, 1)})

    percent_total = (covered_total / executable_total * 100.0) if executable_total else 100.0
    if errors or failures:
        print(f"Test suite failed under trace: errors={errors} failures={failures}", file=sys.stderr)
        return 1
    if args.json:
        import json

        print(json.dumps({"total_percent": round(percent_total, 1), "files": rows}, ensure_ascii=False, indent=2))
    else:
        width = max(len(row["file"]) for row in rows)
        for row in rows:
            print(f"{row['file']:<{width}}  {row['covered']:>4}/{row['executable']:<4} {row['percent']:>5.1f}%")
        print(f"TOTAL {'':<{width - 6}}  {covered_total:>4}/{executable_total:<4} {percent_total:>5.1f}%")
    if percent_total < args.min:
        print(f"Coverage {percent_total:.1f}% is below the minimum {args.min:.1f}%", file=sys.stderr)
        return 1
    return 0


def _run_suite(suite: unittest.TestSuite) -> tuple[int, int]:
    runner = unittest.TextTestRunner(verbosity=0, stream=io.StringIO())
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        result = runner.run(suite)
    return len(result.errors), len(result.failures)


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Measure which local quality gates catch which synthetic defects."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_docs  # noqa: E402
import secret_scan  # noqa: E402


def timed(function):
    started = time.perf_counter()
    result = function()
    return result, round((time.perf_counter() - started) * 1000, 1)


def markdown_probes(directory: Path) -> list[dict[str, object]]:
    clean = directory / "clean.md"
    clean.write_text("# Clean\n\nText without defects.\n", encoding="utf-8")

    broken_link = directory / "broken-link.md"
    broken_link.write_text("# Broken\n\n[x](missing.md)\n", encoding="utf-8")

    external = directory / "external.md"
    external.write_text("# External\n\n[x](https://example.com/page)\n", encoding="utf-8")

    trailing = directory / "trailing.md"
    trailing.write_text("# Trailing\n\nline with space \n", encoding="utf-8")

    anchor_target = directory / "anchor-target.md"
    anchor_target.write_text("# Present\n", encoding="utf-8")

    broken_anchor = directory / "broken-anchor.md"
    broken_anchor.write_text("# Anchor\n\n[x](anchor-target.md#absent)\n", encoding="utf-8")

    cases = [
        ("clean", clean, False),
        ("broken-internal-link", broken_link, True),
        ("external-url", external, True),
        ("trailing-whitespace", trailing, True),
        ("broken-anchor", broken_anchor, True),
    ]

    results = []
    for name, path, expected in cases:
        errors = check_docs.check_markdown(path)
        results.append(
            {
                "case": name,
                "expected_defect": expected,
                "check_docs_errors": len(errors),
                "caught": bool(errors) == expected,
            }
        )
    return results


def markdownlint_probe(directory: Path) -> dict[str, object]:
    probe = directory / "list.md"
    probe.write_text("# List\n\nParagraph without blank line.\n- item\n", encoding="utf-8")
    command = [
        "npx",
        "--yes",
        "markdownlint-cli2@0.24.2",
        str(probe),
    ]
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return {"available": False, "reason": str(error)}
    output = result.stdout + result.stderr
    return {
        "available": True,
        "exit_code": result.returncode,
        "md032_reported": "MD032" in output,
    }


def secret_probes(root: Path) -> dict[str, object]:
    positives = {
        "private-key": "-----BEGIN " + "RSA PRIVATE KEY-----\n",
        "aws-access-key": "AKIA" + "A" * 16 + "\n",
        "github-token": "gh" + "p_" + "b" * 36 + "\n",
        "github-pat": "github" + "_pat_" + "c" * 24 + "\n",
        "openai-key": "sk-" + "d" * 40 + "\n",
        "anthropic-key": "sk-" + "ant-" + "e" * 24 + "\n",
        "google-api-key": "AIza" + "f" * 35 + "\n",
        "slack-token": "xox" + "b-" + "g" * 12 + "\n",
    }
    negatives = {
        "placeholder": "api_key = '<your-key-here>'\n",
        "short-value": "token = 'sk-short'\n",
        "plain-text": "ordinary documentation text\n",
    }

    files: list[Path] = []
    expected: dict[str, bool] = {}
    for name, text in {**positives, **negatives}.items():
        path = root / f"{name}.txt"
        path.write_text(text, encoding="utf-8")
        files.append(path)
        expected[name] = name in positives

    findings = secret_scan.scan_paths(files, root)
    found = {finding["rule"] for finding in findings}
    detected_names = {Path(finding["path"]).stem for finding in findings}

    true_positives = sum(1 for name, positive in expected.items() if positive and name in detected_names)
    false_negatives = sum(1 for name, positive in expected.items() if positive and name not in detected_names)
    false_positives = sum(1 for name, positive in expected.items() if not positive and name in detected_names)

    return {
        "synthetic_secrets": len(positives),
        "benign_samples": len(negatives),
        "true_positives": true_positives,
        "false_negatives": false_negatives,
        "false_positives": false_positives,
        "rules_triggered": sorted(found),
    }


def repo_scan_metrics() -> dict[str, object]:
    files = secret_scan.tracked_files(ROOT)
    start = time.perf_counter()
    findings = secret_scan.scan_paths(files, ROOT)
    elapsed = round((time.perf_counter() - start) * 1000, 1)
    return {"files": len(files), "findings": len(findings), "duration_ms": elapsed}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a short summary")
    args = parser.parse_args(argv)

    directory = Path(tempfile.mkdtemp(prefix=".case-study-", dir=ROOT))
    secret_dir = Path(tempfile.mkdtemp(prefix="sdlc-secret-probe-"))
    try:
        repo = repo_scan_metrics()
        markdown_results, markdown_ms = timed(lambda: markdown_probes(directory))
        secret_results, secret_ms = timed(lambda: secret_probes(secret_dir))
        lint_result = markdownlint_probe(directory)
    finally:
        shutil.rmtree(directory, ignore_errors=True)
        shutil.rmtree(secret_dir, ignore_errors=True)

    report = {
        "generated_at": time.strftime("%Y-%m-%d"),
        "environment": {
            "python": sys.version.split()[0],
            "platform": sys.platform,
        },
        "check_docs": {"duration_ms": markdown_ms, "cases": markdown_results},
        "markdownlint": lint_result,
        "secret_scan": {"duration_ms": secret_ms, **secret_results},
        "repository": repo,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    caught = sum(1 for case in markdown_results if case["caught"])
    print(f"check_docs: {caught}/{len(markdown_results)} probe(s) as expected in {markdown_ms} ms")
    if lint_result.get("available"):
        status = "reported MD032" if lint_result["md032_reported"] else "did not report MD032"
        print(f"markdownlint: {status} (exit {lint_result['exit_code']})")
    else:
        print(f"markdownlint: unavailable ({lint_result.get('reason')})")
    print(
        "secret_scan: "
        f"TP={secret_results['true_positives']} FN={secret_results['false_negatives']} "
        f"FP={secret_results['false_positives']}"
    )
    print(f"repository scan: {repo['files']} files, {repo['findings']} finding(s), {repo['duration_ms']} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

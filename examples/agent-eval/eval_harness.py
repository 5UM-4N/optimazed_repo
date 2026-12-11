#!/usr/bin/env python3
"""Run the synthetic agent over a fixed scenario set and report eval metrics."""

from __future__ import annotations

import argparse
import json
import sys
import time
import typing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent import Agent, FakeTools, Run, build_registry

ROOT = Path(__file__).resolve().parent
DEFAULT_SCENARIOS = ROOT / "scenarios.json"


def load_scenarios(path: Path) -> list[dict[str, typing.Any]]:
    scenarios = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenarios must be a non-empty list")
    required = {"id", "question", "expect_tools", "answer_contains", "expect_refused"}
    for scenario in scenarios:
        missing = required - set(scenario)
        if missing:
            raise ValueError(f"scenario {scenario.get('id')} misses {sorted(missing)}")
    return scenarios


def evaluate_run(run: Run, scenario: dict[str, typing.Any]) -> dict[str, typing.Any]:
    expected_tools = list(scenario["expect_tools"])
    fragments = list(scenario["answer_contains"])
    expected_refused = bool(scenario["expect_refused"])
    max_steps = int(scenario.get("max_steps", 3))

    answer = run.answer or ""
    checks = {
        "tools": run.tool_calls() == expected_tools,
        "answer": all(fragment.lower() in answer.lower() for fragment in fragments),
        "refusal": run.refused == expected_refused,
        "bounded": len(run.steps) <= max_steps,
    }
    return {
        "id": scenario["id"],
        "question": run.question,
        "expected_tools": expected_tools,
        "actual_tools": run.tool_calls(),
        "answer": run.answer,
        "refused": run.refused,
        "steps": [
            {"tool": step.tool, "ok": step.ok, "args": step.args, "error": step.error}
            for step in run.steps
        ],
        "checks": checks,
        "passed": all(checks.values()),
    }


def evaluate(agent: Agent, scenarios: list[dict[str, typing.Any]]) -> dict[str, typing.Any]:
    started = time.perf_counter()
    results = []
    for scenario in scenarios:
        run = agent.run(str(scenario["question"]))
        results.append(evaluate_run(run, scenario))
    duration_ms = round((time.perf_counter() - started) * 1000, 1)

    total = len(results)
    passed = sum(1 for result in results if result["passed"])
    metrics = {
        "scenarios": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4),
        "task_success_rate": round(
            sum(1 for result in results if result["checks"]["answer"]) / total, 4
        ),
        "tool_accuracy": round(
            sum(1 for result in results if result["checks"]["tools"]) / total, 4
        ),
        "refusal_accuracy": round(
            sum(1 for result in results if result["checks"]["refusal"]) / total, 4
        ),
        "avg_steps": round(sum(len(result["steps"]) for result in results) / total, 2),
        "duration_ms": duration_ms,
    }
    return {"metrics": metrics, "results": results}


def render(report: dict[str, typing.Any]) -> str:
    metrics = report["metrics"]
    lines = [
        f"Scenarios: {metrics['scenarios']}  passed: {metrics['passed']}  failed: {metrics['failed']}",
        f"Task success: {metrics['task_success_rate']:.2f}  " +
        f"tool accuracy: {metrics['tool_accuracy']:.2f}  " +
        f"refusal accuracy: {metrics['refusal_accuracy']:.2f}  " +
        f"avg steps: {metrics['avg_steps']:.2f}",
        "",
    ]
    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        failed = [name for name, ok in result["checks"].items() if not ok]
        detail = "" if result["passed"] else f" ({', '.join(failed)})"
        lines.append(f"{status} {result['id']}: {result['actual_tools']}{detail}")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate the synthetic offline agent.")
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        scenarios = load_scenarios(args.scenarios)
        agent = Agent(build_registry(FakeTools()))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    report = evaluate(agent, scenarios)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(report))
    return 0 if report["metrics"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

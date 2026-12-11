#!/usr/bin/env python3
"""Measure tokens, time and retries from recorded agent runs. No prices, no network."""

from __future__ import annotations

import argparse
import json
import sys
import typing
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RUNS = Path(__file__).resolve().parent / "runs.jsonl"
VALID_STATUSES = {"ok", "failed"}
REQUIRED_FIELDS = {
    "run_id",
    "task_id",
    "attempt",
    "status",
    "prompt_tokens",
    "completion_tokens",
    "duration_ms",
}


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    task_id: str
    attempt: int
    status: str
    prompt_tokens: int
    completion_tokens: int
    duration_ms: float

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def _positive_int(value: object, field: str, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{where}: {field} must be a positive integer")
    return value


def _non_negative_int(value: object, field: str, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{where}: {field} must be a non-negative integer")
    return value


def _non_negative_number(value: object, field: str, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"{where}: {field} must be a non-negative number")
    return float(value)


def parse_record(raw: object, where: str) -> RunRecord:
    if not isinstance(raw, dict):
        raise TypeError(f"{where}: record must be an object")
    missing = REQUIRED_FIELDS - set(raw)
    if missing:
        raise ValueError(f"{where}: missing fields: {', '.join(sorted(missing))}")
    status = raw["status"]
    if status not in VALID_STATUSES:
        raise ValueError(f"{where}: status must be one of {sorted(VALID_STATUSES)}")
    run_id = raw["run_id"]
    task_id = raw["task_id"]
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError(f"{where}: run_id must be a non-empty string")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError(f"{where}: task_id must be a non-empty string")
    return RunRecord(
        run_id=run_id,
        task_id=task_id,
        attempt=_positive_int(raw["attempt"], "attempt", where),
        status=str(status),
        prompt_tokens=_non_negative_int(raw["prompt_tokens"], "prompt_tokens", where),
        completion_tokens=_non_negative_int(
            raw["completion_tokens"], "completion_tokens", where
        ),
        duration_ms=_non_negative_number(raw["duration_ms"], "duration_ms", where),
    )


def load_records(path: Path) -> list[RunRecord]:
    records: list[RunRecord] = []
    seen_runs: set[str] = set()
    seen_attempts: set[tuple[str, int]] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        where = f"{path.name}:{number}"
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{where}: invalid JSON: {error.msg}") from error
        record = parse_record(raw, where)
        key = (record.task_id, record.attempt)
        if record.run_id in seen_runs:
            raise ValueError(f"{where}: duplicate run_id: {record.run_id}")
        if key in seen_attempts:
            raise ValueError(f"{where}: duplicate attempt {record.attempt} for {record.task_id}")
        seen_runs.add(record.run_id)
        seen_attempts.add(key)
        records.append(record)
    if not records:
        raise ValueError(f"{path}: no records found")
    _validate_attempt_sequence(records)
    return records


def _validate_attempt_sequence(records: Iterable[RunRecord]) -> None:
    attempts: dict[str, list[int]] = {}
    for record in records:
        attempts.setdefault(record.task_id, []).append(record.attempt)
    for task_id, values in attempts.items():
        if sorted(values) != list(range(1, len(values) + 1)):
            raise ValueError(f"task {task_id}: attempts must be contiguous from 1")


def summarize(records: list[RunRecord]) -> dict[str, typing.Any]:
    if not records:
        raise ValueError("no records to summarize")

    by_task: dict[str, list[RunRecord]] = {}
    for record in records:
        by_task.setdefault(record.task_id, []).append(record)

    tasks = len(by_task)
    attempts = len(records)
    retried_tasks = sum(1 for values in by_task.values() if len(values) > 1)
    successful_tasks = sum(
        1 for values in by_task.values() if max(values, key=lambda item: item.attempt).status == "ok"
    )
    failed_attempts = sum(1 for record in records if record.status == "failed")
    prompt_tokens = sum(record.prompt_tokens for record in records)
    completion_tokens = sum(record.completion_tokens for record in records)
    total_tokens = prompt_tokens + completion_tokens
    total_duration_ms = sum(record.duration_ms for record in records)

    return {
        "records": len(records),
        "tasks": tasks,
        "attempts": attempts,
        "retries": attempts - tasks,
        "retried_tasks": retried_tasks,
        "successful_tasks": successful_tasks,
        "failed_tasks": tasks - successful_tasks,
        "success_rate": round(successful_tasks / tasks, 4),
        "failed_attempts": failed_attempts,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "avg_tokens_per_task": round(total_tokens / tasks, 2),
        "total_duration_ms": round(total_duration_ms, 1),
        "avg_duration_ms": round(total_duration_ms / attempts, 1),
    }


def render(summary: dict[str, typing.Any]) -> str:
    lines = [
        f"Tasks: {summary['tasks']}  attempts: {summary['attempts']}  " +
        f"retries: {summary['retries']}  retried tasks: {summary['retried_tasks']}",
        f"Success: {summary['successful_tasks']}/{summary['tasks']} " +
        f"({summary['success_rate']:.2f})  failed attempts: {summary['failed_attempts']}",
        f"Tokens: {summary['total_tokens']} " +
        f"(prompt {summary['prompt_tokens']}, completion {summary['completion_tokens']})  " +
        f"avg per task: {summary['avg_tokens_per_task']:.2f}",
        f"Time: {summary['total_duration_ms']} ms  " +
        f"avg per attempt: {summary['avg_duration_ms']} ms",
        "No prices or currency are computed.",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Measure tokens, time and retries from JSONL run traces (no prices).",
    )
    parser.add_argument("runs", nargs="?", type=Path, default=DEFAULT_RUNS)
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument(
        "--fail-under-success",
        type=float,
        default=None,
        metavar="RATE",
        help="exit 1 if task success rate is below RATE (0..1)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.fail_under_success is not None and not 0 <= args.fail_under_success <= 1:
        print("error: --fail-under-success must be between 0 and 1", file=sys.stderr)
        return 2
    try:
        records = load_records(args.runs)
        summary = summarize(records)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(render(summary))
    if args.fail_under_success is not None and summary["success_rate"] < args.fail_under_success:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

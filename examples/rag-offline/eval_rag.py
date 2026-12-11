#!/usr/bin/env python3
"""Evaluate the offline hybrid RAG example on a fixed synthetic question set."""

from __future__ import annotations

import argparse
import json
import sys
import time
import typing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rag

ROOT = Path(__file__).resolve().parent
DEFAULT_QUESTIONS = ROOT / "eval_questions.json"
REQUIRED_FIELDS = {"id", "question", "role", "expected_sources", "answer_contains", "expect_refused"}


def load_questions(path: Path) -> list[dict[str, typing.Any]]:
    questions = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions must be a non-empty list")
    for question in questions:
        missing = REQUIRED_FIELDS - set(question)
        if missing:
            raise ValueError(f"question {question.get('id')} misses {sorted(missing)}")
        if question["role"] not in rag.ROLES:
            raise ValueError(f"question {question['id']}: invalid role")
    return questions


def evaluate(index: rag.Index, questions: list[dict[str, typing.Any]]) -> dict[str, typing.Any]:
    started = time.perf_counter()
    results = []
    for item in questions:
        answer = rag.answer_question(
            index,
            str(item["question"]),
            top_k=3,
            role=str(item["role"]),
        )
        sources = [result.chunk.source for result in answer.results]
        expected = [str(source) for source in item["expected_sources"]]
        fragments = [str(fragment) for fragment in item["answer_contains"]]
        forbidden = [str(fragment) for fragment in item.get("forbidden_contains", [])]
        text = answer.text or ""

        rank = 0
        for position, source in enumerate(sources, start=1):
            if source in expected:
                rank = position
                break

        checks = {
            "retrieval": not expected or rank in (1, 2, 3),
            "answer": (answer.text is None) if item["expect_refused"] else all(
                fragment.lower() in text.lower() for fragment in fragments
            ),
            "refusal": (answer.text is None) == bool(item["expect_refused"]),
            "forbidden": all(fragment.lower() not in text.lower() for fragment in forbidden),
            "access": str(item["role"]) != "public"
            or all(result.chunk.access == "public" for result in answer.results),
        }
        results.append(
            {
                "id": item["id"],
                "question": item["question"],
                "role": item["role"],
                "answer": answer.text,
                "sources": sources,
                "rank": rank,
                "expected_sources": expected,
                "checks": checks,
                "passed": all(checks.values()),
            }
        )
    duration_ms = round((time.perf_counter() - started) * 1000, 1)

    answerable = [result for result in results if result["expected_sources"]]
    refusals = [result for result in results if result["checks"] and _expects_refusal(result["id"], questions)]
    total = len(results)
    passed = sum(1 for result in results if result["passed"])
    metrics = {
        "questions": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4),
        "recall_at_3": round(
            sum(1 for result in answerable if result["rank"] in (1, 2, 3)) / len(answerable), 4
        )
        if answerable
        else 0.0,
        "mrr": round(
            sum(1.0 / result["rank"] for result in answerable if result["rank"]) / len(answerable), 4
        )
        if answerable
        else 0.0,
        "answer_accuracy": round(
            sum(1 for result in results if result["checks"]["answer"]) / total, 4
        ),
        "refusal_accuracy": round(
            sum(1 for result in refusals if result["checks"]["refusal"]) / len(refusals), 4
        )
        if refusals
        else 0.0,
        "access_violations": sum(
            1 for result in results if not result["checks"]["access"]
        ),
        "duration_ms": duration_ms,
    }
    return {"metrics": metrics, "results": results}


def _expects_refusal(question_id: object, questions: list[dict[str, typing.Any]]) -> bool:
    for item in questions:
        if item["id"] == question_id:
            return bool(item["expect_refused"])
    return False


def render(report: dict[str, typing.Any]) -> str:
    metrics = report["metrics"]
    lines = [
        f"Questions: {metrics['questions']}  passed: {metrics['passed']}  failed: {metrics['failed']}",
        f"Recall@3: {metrics['recall_at_3']:.2f}  MRR: {metrics['mrr']:.2f}  " +
        f"answer accuracy: {metrics['answer_accuracy']:.2f}  " +
        f"refusal accuracy: {metrics['refusal_accuracy']:.2f}  " +
        f"access violations: {metrics['access_violations']}",
        "",
    ]
    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        failed = [name for name, ok in result["checks"].items() if not ok]
        detail = "" if result["passed"] else f" ({', '.join(failed)})"
        lines.append(f"{status} {result['id']}: {result['sources']}{detail}")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate the offline hybrid RAG example.")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--data", type=Path, default=rag.DEFAULT_DATA)
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        questions = load_questions(args.questions)
        index = rag.Index(rag.load_chunks(args.data))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    report = evaluate(index, questions)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(report))
    return 0 if report["metrics"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

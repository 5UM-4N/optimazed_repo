from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "cost-harness"))

import harness  # noqa: E402


def record(**overrides: object) -> dict[str, object]:
    base = {
        "run_id": "r1",
        "task_id": "task-1",
        "attempt": 1,
        "status": "ok",
        "prompt_tokens": 100,
        "completion_tokens": 20,
        "duration_ms": 50,
    }
    base.update(overrides)
    return base


def write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(item) for item in records) + "\n", encoding="utf-8")


class SampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.records = harness.load_records(harness.DEFAULT_RUNS)
        cls.summary = harness.summarize(cls.records)

    def test_sample_counts_retries_and_success(self) -> None:
        self.assertEqual(self.summary["records"], 6)
        self.assertEqual(self.summary["tasks"], 5)
        self.assertEqual(self.summary["attempts"], 6)
        self.assertEqual(self.summary["retries"], 1)
        self.assertEqual(self.summary["retried_tasks"], 1)
        self.assertEqual(self.summary["successful_tasks"], 4)
        self.assertEqual(self.summary["failed_tasks"], 1)
        self.assertEqual(self.summary["success_rate"], 0.8)
        self.assertEqual(self.summary["failed_attempts"], 2)

    def test_sample_tokens_and_time(self) -> None:
        self.assertEqual(self.summary["prompt_tokens"], 5800)
        self.assertEqual(self.summary["completion_tokens"], 850)
        self.assertEqual(self.summary["total_tokens"], 6650)
        self.assertEqual(self.summary["avg_tokens_per_task"], 1330)
        self.assertEqual(self.summary["total_duration_ms"], 3900)
        self.assertEqual(self.summary["avg_duration_ms"], 650)

    def test_success_uses_last_attempt(self) -> None:
        task_one = [item for item in self.records if item.task_id == "task-1"]
        self.assertEqual([item.status for item in task_one], ["failed", "ok"])

    def test_report_has_no_prices_or_currency(self) -> None:
        text = harness.render(self.summary)
        for marker in ("$", "€", "₽", "USD", "RUB"):
            self.assertNotIn(marker, text)
        self.assertIn("No prices or currency are computed.", text)

    def test_json_summary_has_no_price_fields(self) -> None:
        payload = json.dumps(self.summary)
        for key in self.summary:
            self.assertNotIn("price", key)
            self.assertNotIn("cost", key)
        self.assertNotIn("usd", payload.lower())
        self.assertNotIn("rub", payload.lower())


class ValidationTests(unittest.TestCase):
    def test_invalid_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            harness.parse_record(record(status="retry"), "test:1")

    def test_negative_tokens_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            harness.parse_record(record(prompt_tokens=-1), "test:1")
        with self.assertRaises(ValueError):
            harness.parse_record(record(completion_tokens=-5), "test:1")

    def test_boolean_and_zero_attempt_are_rejected(self) -> None:
        for value in (True, 0, -1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    harness.parse_record(record(attempt=value), "test:1")

    def test_missing_field_is_rejected(self) -> None:
        raw = record()
        del raw["duration_ms"]
        with self.assertRaises(ValueError):
            harness.parse_record(raw, "test:1")

    def test_empty_ids_are_rejected(self) -> None:
        for field in ("run_id", "task_id"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    harness.parse_record(record(**{field: "  "}), "test:1")

    def test_duplicate_run_and_attempt_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            write_jsonl(path, [record(), record()])
            with self.assertRaises(ValueError):
                harness.load_records(path)
            write_jsonl(path, [record(), record(run_id="r2")])
            with self.assertRaises(ValueError):
                harness.load_records(path)

    def test_attempts_must_be_contiguous(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            write_jsonl(path, [record(attempt=2, status="failed"), record(run_id="r2", attempt=3)])
            with self.assertRaises(ValueError):
                harness.load_records(path)

    def test_empty_and_malformed_files_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            path.write_text("\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                harness.load_records(path)
            path.write_text("{not json}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                harness.load_records(path)


class CliTests(unittest.TestCase):
    def test_default_run_exits_zero(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = harness.main([])
        self.assertEqual(code, 0)
        self.assertIn("Tasks: 5", stream.getvalue())

    def test_json_mode_is_valid(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = harness.main(["--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stream.getvalue())["total_tokens"], 6650)

    def test_failure_threshold_exits_one(self) -> None:
        with redirect_stdout(io.StringIO()):
            self.assertEqual(harness.main(["--fail-under-success", "0.9"]), 1)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(harness.main(["--fail-under-success", "0.8"]), 0)

    def test_invalid_threshold_exits_two(self) -> None:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(harness.main(["--fail-under-success", "1.5"]), 2)

    def test_missing_file_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "absent.jsonl"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(harness.main([str(missing)]), 2)


if __name__ == "__main__":
    unittest.main()

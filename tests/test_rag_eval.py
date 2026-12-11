from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "rag-offline"))

import eval_rag  # noqa: E402
import rag  # noqa: E402


class BundledEvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.questions = eval_rag.load_questions(eval_rag.DEFAULT_QUESTIONS)
        cls.report = eval_rag.evaluate(
            rag.Index(rag.load_chunks()),
            cls.questions,
        )

    def test_question_set_is_complete(self) -> None:
        self.assertEqual(len(self.questions), 12)
        self.assertEqual(self.report["metrics"]["questions"], 12)

    def test_all_questions_pass(self) -> None:
        self.assertEqual(self.report["metrics"]["failed"], 0)
        self.assertEqual(self.report["metrics"]["pass_rate"], 1.0)
        self.assertEqual(self.report["metrics"]["recall_at_3"], 1.0)
        self.assertEqual(self.report["metrics"]["mrr"], 1.0)
        self.assertEqual(self.report["metrics"]["answer_accuracy"], 1.0)
        self.assertEqual(self.report["metrics"]["refusal_accuracy"], 1.0)

    def test_public_role_has_no_access_violations(self) -> None:
        self.assertEqual(self.report["metrics"]["access_violations"], 0)
        restricted = next(
            result for result in self.report["results"] if result["id"] == "restricted-public"
        )
        self.assertTrue(restricted["passed"])
        self.assertNotIn("access-policy.md", restricted["sources"])
        self.assertNotIn("42", restricted["answer"] or "")

    def test_json_report_is_machine_readable(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = eval_rag.main(["--json"])
        self.assertEqual(code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload["metrics"]["failed"], 0)
        self.assertEqual(len(payload["results"]), 12)


class RegressionTests(unittest.TestCase):
    def test_wrong_expectation_exits_one(self) -> None:
        question = {
            "id": "broken",
            "question": "Какой таймаут у запроса к векторному индексу?",
            "role": "internal",
            "expected_sources": ["absent.md"],
            "answer_contains": ["двумя секундами"],
            "expect_refused": False,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            path.write_text(json.dumps([question]), encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = eval_rag.main(["--questions", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL broken", stream.getvalue())

    def test_invalid_question_file_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            path.write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                code = eval_rag.main(["--questions", str(path)])
        self.assertEqual(code, 2)

    def test_invalid_role_is_rejected(self) -> None:
        question = {
            "id": "role",
            "question": "вопрос",
            "role": "admin",
            "expected_sources": [],
            "answer_contains": [],
            "expect_refused": True,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            path.write_text(json.dumps([question]), encoding="utf-8")
            with self.assertRaises(ValueError):
                eval_rag.load_questions(path)

    def test_empty_question_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                eval_rag.load_questions(path)


if __name__ == "__main__":
    unittest.main()

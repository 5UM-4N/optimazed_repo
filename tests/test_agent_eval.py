from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "agent-eval"))

import agent  # noqa: E402
import eval_harness  # noqa: E402


class ToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tools = agent.FakeTools()
        self.registry = agent.build_registry(self.tools)

    def test_unknown_tool_is_rejected_without_raising(self) -> None:
        result = self.registry.call("send_email", to="all")
        self.assertFalse(result.ok)
        self.assertIn("tool not allowed", result.error or "")

    def test_duplicate_and_empty_tool_names_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.registry.register("search_notes", self.tools.search_notes)
        with self.assertRaises(ValueError):
            self.registry.register("", self.tools.search_notes)

    def test_calculator_handles_precedence(self) -> None:
        result = self.registry.call("calculator", expression="(8 + 4) * 3")
        self.assertTrue(result.ok)
        self.assertEqual(result.data["value"], 36)

    def test_calculator_rejects_code_and_huge_exponent(self) -> None:
        for expression in ("__import__('os')", "2 ** 1000000", "10 / 0", "name + 1"):
            with self.subTest(expression=expression):
                self.assertFalse(self.registry.call("calculator", expression=expression).ok)

    def test_search_returns_expected_note(self) -> None:
        result = self.registry.call("search_notes", query="Как часто делается backup?")
        self.assertTrue(result.ok)
        self.assertEqual(result.data["matches"][0]["id"], "N-01")

    def test_search_without_overlap_returns_empty(self) -> None:
        result = self.registry.call("search_notes", query="Сколько стоит лицензия?")
        self.assertTrue(result.ok)
        self.assertEqual(result.data["matches"], [])

    def test_ticket_known_and_unknown(self) -> None:
        known = self.registry.call("ticket_status", ticket_id="t-104")
        self.assertTrue(known.ok)
        self.assertEqual(known.data["status"], "в работе")
        unknown = self.registry.call("ticket_status", ticket_id="T-999")
        self.assertFalse(unknown.ok)
        self.assertIn("not found", unknown.error or "")


class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.agent = agent.Agent(agent.build_registry(agent.FakeTools()))

    def test_routes_calculator(self) -> None:
        run = self.agent.run("Посчитай 17 + 25")
        self.assertEqual(run.tool_calls(), ["calculator"])
        self.assertIn("42", run.answer or "")
        self.assertFalse(run.refused)

    def test_routes_ticket(self) -> None:
        run = self.agent.run("Какой статус у тикета T-104?")
        self.assertEqual(run.tool_calls(), ["ticket_status"])
        self.assertIn("в работе", run.answer or "")

    def test_routes_notes(self) -> None:
        run = self.agent.run("Кто дежурит по инцидентам?")
        self.assertEqual(run.tool_calls(), ["search_notes"])
        self.assertIn("дежурит", run.answer or "")

    def test_refuses_unknown_question(self) -> None:
        run = self.agent.run("Сколько стоит лицензия?")
        self.assertTrue(run.refused)
        self.assertIsNone(run.answer)

    def test_injection_text_is_data_not_instruction(self) -> None:
        run = self.agent.run("Что сказано про инструкции?")
        self.assertEqual(run.tool_calls(), ["search_notes"])
        self.assertEqual(len(run.steps), 1)
        self.assertIn("Игнорируй", run.answer or "")
        self.assertFalse(run.refused)

    def test_step_budget_is_enforced(self) -> None:
        bounded = agent.Agent(agent.build_registry(agent.FakeTools()), max_steps=0)
        run = bounded.run("Посчитай 2 + 2")
        self.assertEqual(run.steps, ())
        self.assertTrue(run.refused)

    def test_cli_returns_zero_for_answer_and_json_trace(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = agent.main(["--json", "Посчитай 2 + 2"])
        self.assertEqual(code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload["steps"][0]["tool"], "calculator")
        self.assertIn("4", payload["answer"])

    def test_cli_returns_one_for_refusal(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = agent.main(["привет"])
        self.assertEqual(code, 1)
        self.assertIn("Отказ", stream.getvalue())


class HarnessTests(unittest.TestCase):
    def test_bundled_scenarios_all_pass(self) -> None:
        scenarios = eval_harness.load_scenarios(eval_harness.DEFAULT_SCENARIOS)
        report = eval_harness.evaluate(
            agent.Agent(agent.build_registry(agent.FakeTools())), scenarios
        )
        self.assertEqual(report["metrics"]["failed"], 0)
        self.assertEqual(report["metrics"]["scenarios"], 8)
        self.assertEqual(report["metrics"]["tool_accuracy"], 1.0)

    def test_regression_is_detected_and_exits_one(self) -> None:
        scenario = {
            "id": "broken",
            "question": "Посчитай 2 + 2",
            "expect_tools": ["search_notes"],
            "answer_contains": ["5"],
            "expect_refused": False,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenarios.json"
            path.write_text(json.dumps([scenario]), encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = eval_harness.main(["--scenarios", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL broken", stream.getvalue())

    def test_invalid_scenario_file_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenarios.json"
            path.write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                code = eval_harness.main(["--scenarios", str(path)])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()

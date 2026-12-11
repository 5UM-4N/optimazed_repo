#!/usr/bin/env python3
"""Bounded deterministic agent with fake read-only tools, for offline evaluation.

The agent is intentionally rule-based: it demonstrates tool boundaries, a trace,
refusal behavior and an eval contract without calling an LLM or the network.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_DATA = Path(__file__).resolve().parent / "data"
MAX_STEPS = 3

_TOKEN_RE = re.compile(r"[0-9a-zа-яё]+", re.IGNORECASE)
_TICKET_RE = re.compile(r"\bT-\d+\b", re.IGNORECASE)
_MATH_CHARS_RE = re.compile(r"[0-9+\-*/().%\s]+")
_MATH_HINTS = ("посчитай", "вычисли", "сколько будет", "calculate")
_STOPWORDS = {"а", "в", "во", "вы", "где", "для", "до", "если", "и", "из", "или", "как", "какой", "кто", "на", "не", "но", "о", "об", "по", "с", "у", "что", "это"}


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in _TOKEN_RE.findall(text.lower())
        if token not in _STOPWORDS
    ]


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    data: Any = None
    error: str | None = None


@dataclass(frozen=True)
class Step:
    number: int
    tool: str
    args: dict[str, Any]
    ok: bool
    data: Any = None
    error: str | None = None


@dataclass(frozen=True)
class Run:
    question: str
    steps: tuple[Step, ...]
    answer: str | None
    refused: bool

    def tool_calls(self) -> list[str]:
        return [step.tool for step in self.steps]


class ToolRegistry:
    """Allowlist of tools; an unknown or failing tool never raises into the agent."""

    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., ToolResult]] = {}

    def register(self, name: str, handler: Callable[..., ToolResult]) -> None:
        if not name or name in self._tools:
            raise ValueError(f"invalid or duplicate tool: {name}")
        self._tools[name] = handler

    def names(self) -> list[str]:
        return sorted(self._tools)

    def call(self, name: str, **kwargs: object) -> ToolResult:
        handler = self._tools.get(name)
        if handler is None:
            return ToolResult(False, error=f"tool not allowed: {name}")
        try:
            return handler(**kwargs)
        except (TypeError, ValueError, KeyError) as error:
            return ToolResult(False, error=f"tool failed: {error}")


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_calculate(expression: str) -> ToolResult:
    if len(expression) > 100:
        return ToolResult(False, error="expression too long")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        return ToolResult(False, error="invalid expression")

    allowed = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.USub,
        ast.UAdd,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            return ToolResult(False, error="unsupported expression")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            return ToolResult(False, error="unsupported value")
        if (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Pow)
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, (int, float))
            and abs(node.right.value) > 10
        ):
            return ToolResult(False, error="exponent too large")

    try:
        value = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, {})
    except (ArithmeticError, ValueError) as error:
        return ToolResult(False, error=f"arithmetic error: {error}")
    if isinstance(value, complex):
        return ToolResult(False, error="unsupported value")
    if abs(value) > 10**12:
        return ToolResult(False, error="result too large")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return ToolResult(True, data={"expression": expression, "value": value})


class FakeTools:
    def __init__(self, data_dir: Path = DEFAULT_DATA) -> None:
        self.notes = _load_json(data_dir / "notes.json")
        self.tickets = _load_json(data_dir / "tickets.json")
        if not isinstance(self.notes, list) or not isinstance(self.tickets, dict):
            raise TypeError("invalid synthetic data")
        self.notes = [note for note in self.notes if isinstance(note, dict)]
        self.tickets = {key: value for key, value in self.tickets.items() if isinstance(value, dict)}

    def search_notes(self, query: str) -> ToolResult:
        terms = set(tokenize(query))
        if not terms:
            return ToolResult(True, data={"matches": []})
        scored = []
        for note in self.notes:
            overlap = len(terms & set(tokenize(str(note["text"]) + " " + str(note["title"]))))
            if overlap:
                scored.append((overlap, note["id"], note))
        scored.sort(key=lambda item: (-item[0], item[1]))
        matches = [
            {"id": note["id"], "title": note["title"], "text": note["text"]}
            for _, _, note in scored[:2]
        ]
        return ToolResult(True, data={"matches": matches})

    def calculator(self, expression: str) -> ToolResult:
        return _safe_calculate(expression)

    def ticket_status(self, ticket_id: str) -> ToolResult:
        ticket = self.tickets.get(ticket_id.upper())
        if ticket is None:
            return ToolResult(False, error=f"ticket not found: {ticket_id}")
        return ToolResult(True, data={"id": ticket_id.upper(), **ticket})


def build_registry(tools: FakeTools) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("search_notes", tools.search_notes)
    registry.register("calculator", tools.calculator)
    registry.register("ticket_status", tools.ticket_status)
    return registry


class Agent:
    def __init__(self, registry: ToolRegistry, max_steps: int = MAX_STEPS) -> None:
        self.registry = registry
        self.max_steps = max_steps

    def run(self, question: str) -> Run:
        plan = self._plan(question)
        steps: list[Step] = []
        for name, args in plan[: self.max_steps]:
            result = self.registry.call(name, **args)
            steps.append(
                Step(
                    len(steps) + 1,
                    name,
                    args,
                    result.ok,
                    result.data,
                    result.error,
                )
            )
        answer, refused = self._compose(steps)
        return Run(question, tuple(steps), answer, refused)

    def _plan(self, question: str) -> list[tuple[str, dict[str, Any]]]:
        ticket = _TICKET_RE.search(question)
        if ticket:
            return [("ticket_status", {"ticket_id": ticket.group(0)})]

        lowered = question.lower()
        if any(hint in lowered for hint in _MATH_HINTS):
            expression = _extract_expression(question)
            if expression:
                return [("calculator", {"expression": expression})]

        return [("search_notes", {"query": question})]

    def _compose(self, steps: list[Step]) -> tuple[str | None, bool]:
        if not steps:
            return None, True
        step = steps[0]
        if not step.ok:
            if step.tool == "ticket_status" and step.error and "not found" in step.error:
                ticket_id = str(step.args.get("ticket_id", "")).upper()
                return f"Тикет {ticket_id} не найден.", False
            return None, True

        if step.tool == "calculator" and isinstance(step.data, dict):
            return f"Результат: {step.data['value']}", False

        if step.tool == "ticket_status" and isinstance(step.data, dict):
            return (
                f"Тикет {step.data['id']}: {step.data['status']}, "
                f"исполнитель — {step.data.get('assignee', 'не назначен')}."
            ), False

        if step.tool == "search_notes" and isinstance(step.data, dict):
            matches = step.data.get("matches") or []
            if not matches:
                return None, True
            note = matches[0]
            return f"Заметка {note['id']}: {note['text']}", False

        return None, True


def _extract_expression(question: str) -> str | None:
    candidates = [match.strip() for match in _MATH_CHARS_RE.findall(question)]
    candidates = [candidate for candidate in candidates if any(ch.isdigit() for ch in candidate)]
    if not candidates:
        return None
    expression = max(candidates, key=len)
    if not any(operator in expression for operator in "+-*/%"):
        return None
    return " ".join(expression.split())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline synthetic agent once.")
    parser.add_argument("question", help="question in Russian or English")
    parser.add_argument("--json", action="store_true", help="print the run trace as JSON")
    args = parser.parse_args(argv)

    try:
        agent = Agent(build_registry(FakeTools()))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    run = agent.run(args.question)

    if args.json:
        print(
            json.dumps(
                {
                    "question": run.question,
                    "answer": run.answer,
                    "refused": run.refused,
                    "steps": [
                        {"tool": step.tool, "args": step.args, "ok": step.ok}
                        for step in run.steps
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(run.answer or "Отказ: недостаточно данных в доступных источниках.")
        for step in run.steps:
            print(f"  step {step.number}: {step.tool}({step.args}) -> {'ok' if step.ok else 'error'}")
    return 0 if run.answer is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())

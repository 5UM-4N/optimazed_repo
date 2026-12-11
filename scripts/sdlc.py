#!/usr/bin/env python3
"""Scaffold and validate AI SDLC task workspaces."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import TypeGuard

__version__ = "0.1.0"

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "docs" / "sdlc" / "templates"
DEFAULT_WORK_DIR = ROOT / "work"
DEFAULT_EXAMPLE_DIR = ROOT / "examples"
TASK_SCHEMA = TEMPLATE_DIR.parent / "task.schema.json"

TASK_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
RISK_LEVELS = {"low", "medium", "high"}
AUTONOMY_LEVELS = {"suggest", "approve", "act-with-audit", "autonomous"}
SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
STAGES = (
    "intake",
    "discovery",
    "design",
    "plan",
    "implementation",
    "verification",
    "review",
    "release",
    "operate",
    "learn",
)
GATES = ("intake", "design", "plan", "implementation", "verification", "review", "release")
GATE_STATUSES = {"pending", "pass", "fail", "waived"}
GATE_EVIDENCE_HINTS = {
    "intake": ("task-contract.md",),
    "design": ("design.md", "system-card.md"),
    "plan": ("task-contract.md",),
    "implementation": ("decision-log.md",),
    "verification": ("eval-plan.md",),
    "review": ("risk-register.md",),
    "release": ("release-checklist.md",),
}
ARTIFACTS = (
    "task-contract.md",
    "context-pack.md",
    "design.md",
    "system-card.md",
    "autonomy-plan.md",
    "risk-register.md",
    "eval-plan.md",
    "release-checklist.md",
    "decision-log.md",
)
REQUIRED_HEADINGS = {
    "task-contract.md": (
        "## Goal",
        "## Users",
        "## Acceptance criteria",
        "## Non-goals",
        "## Risks",
        "## Plan",
        "## Stop conditions",
    ),
    "context-pack.md": (
        "## Task",
        "## Relevant context",
        "## Constraints",
        "## Commands",
        "## Out of scope",
        "## Refresh triggers",
    ),
    "design.md": ("## Context", "## Decision", "## Alternatives", "## Risks", "## Rollback"),
    "system-card.md": (
        "## Идентификация",
        "## Назначение и границы",
        "## Данные",
        "## Модель и tools",
        "## Оценка",
        "## Human oversight",
        "## Security и privacy",
        "## Эксплуатация",
    ),
    "autonomy-plan.md": (
        "## Autonomy level",
        "## Task scope",
        "## Allowed tools and actions",
        "## Explicitly denied",
        "## Budgets",
        "## Human approval",
        "## Stop conditions",
        "## Kill switch and recovery",
        "## Audit and results",
    ),
    "risk-register.md": ("## Risks",),
    "eval-plan.md": ("## Criteria", "## Evidence", "## Results"),
    "release-checklist.md": ("## Checks", "## Rollback", "## Owner"),
    "decision-log.md": ("## Decisions",),
}
OPTIONAL_HEADINGS = {
    "learning-record.md": (
        "## Trigger",
        "## Observation",
        "## Evidence",
        "## Lesson",
        "## Proposed change",
        "## Scope and expiry",
        "## Verification",
        "## Decision",
    ),
    "task-brief.md": (
        "## Task",
        "## Context",
        "## Constraints",
        "## Acceptance criteria",
        "## Verification",
        "## Stop conditions",
        "## Report",
    ),
    "review-package.md": (
        "## What changed",
        "## Requirements",
        "## Base and head",
        "## Tests",
        "## Reviewer focus",
        "## Known limitations",
        "## Review rules",
    ),
}


def display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return f"<external>/{path.name}"


def clean_text(value: str, limit: int) -> str:
    value = value.replace("\x00", "").replace("{{", "").replace("}}", "")
    value = " ".join(value.split())
    return value[:limit].strip()


def default_autonomy(risk: str, owner: str) -> dict:
    return {
        "level": "suggest" if risk == "high" else "approve",
        "owner": owner,
        "max_steps": 20,
        "max_tool_calls": 40,
        "max_retries": 2,
        "max_runtime_minutes": 30,
        "network_access": "disabled",
        "network_allowlist": [],
        "filesystem_scope": ["task workspace"],
        "approval_points": [
            "external publication",
            "production",
            "irreversible data changes",
            "credentials or permissions",
        ],
        "human_approver": "",
        "approval_evidence": "",
        "kill_switch": "Stop the run, revoke active credentials, and preserve the audit record.",
    }


def is_nonempty_str(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value.strip())


def validate_task_id(task_id: str) -> None:
    if not TASK_ID.fullmatch(task_id):
        raise ValueError("task id must match ^[a-z0-9][a-z0-9-]{0,63}$")


def render_template(name: str, values: dict[str, str]) -> str:
    path = TEMPLATE_DIR / name
    if path.is_symlink():
        raise ValueError(f"template must not be a symlink: {path.name}")
    text = path.read_text(encoding="utf-8")
    return PLACEHOLDER.sub(lambda match: values.get(match.group(1), match.group(0)), text)


def without_fenced_code(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None and stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            lines.append("")
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            lines.append("")
            continue
        lines.append(line)
    return "\n".join(lines)


def has_heading(text: str, heading: str) -> bool:
    pattern = r"^" + re.escape(heading) + r"\s*$"
    return re.search(pattern, without_fenced_code(text), re.MULTILINE) is not None


def create_task(
    output: Path,
    task_id: str,
    title: str,
    owner: str,
    risk: str = "medium",
    today: str | None = None,
) -> list[Path]:
    validate_task_id(task_id)
    if risk not in RISK_LEVELS:
        raise ValueError(f"risk must be one of {sorted(RISK_LEVELS)}")
    title = clean_text(title, 200)
    owner = clean_text(owner, 100)
    if not title:
        raise ValueError("title must not be empty")
    if not owner:
        raise ValueError("owner must not be empty")

    if output.is_symlink():
        raise ValueError(f"{display(output)} must not be a symlink")
    if output.exists():
        existing = [path for path in output.iterdir() if path.name != ".DS_Store"]
        if existing:
            raise FileExistsError(f"{display(output)} is not empty")
    today = today or date.today().isoformat()

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "id": task_id,
        "title": title,
        "owner": owner,
        "risk_level": risk,
        "autonomy": default_autonomy(risk, owner),
        "stage": "intake",
        "created_at": today,
        "updated_at": today,
        "gates": {
            gate: {"status": "pending", "owner": "", "evidence": ""}
            for gate in GATES
        },
    }
    values = {
        "id": task_id,
        "title": title,
        "owner": owner,
        "risk": risk,
        "date": today,
        "goal": "Опишите цель и ожидаемый результат.",
        "users": "Опишите пользователей и затронутых лиц.",
    }

    rendered = {artifact: render_template(artifact, values) for artifact in ARTIFACTS}
    written: list[Path] = []
    created_here = False
    try:
        try:
            output.mkdir(parents=True, exist_ok=False)
            created_here = True
        except FileExistsError:
            existing = [path for path in output.iterdir() if path.name != ".DS_Store"]
            if existing:
                raise FileExistsError(f"{display(output)} is not empty") from None
        manifest_path = output / "task.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        written.append(manifest_path)
        for artifact, text in rendered.items():
            path = output / artifact
            path.write_text(text, encoding="utf-8")
            written.append(path)
    except BaseException:
        if created_here:
            shutil.rmtree(output, ignore_errors=True)
        else:
            for path in written:
                path.unlink(missing_ok=True)
        raise
    return written


def load_manifest(task_dir: Path) -> dict:
    path = task_dir / "task.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("task.json must contain an object")
    return data


def load_task_schema(path: Path | None = None) -> dict:
    path = path or TASK_SCHEMA
    if path.is_symlink():
        raise ValueError("task schema must not be a symlink")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("task schema must contain an object")
    return data


def _matches_type(value: object, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def _json_equal(left: object, right: object) -> bool:
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    return left == right


def _resolve_schema_ref(root: dict, reference: str) -> dict:
    if not reference.startswith("#/"):
        raise ValueError(f"unsupported schema reference: {reference}")
    node: object = root
    for raw_part in reference[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"unresolved schema reference: {reference}")
        node = node[part]
    if not isinstance(node, dict):
        raise TypeError(f"schema reference is not an object: {reference}")
    return node


def _validate_schema_value(
    value: object,
    schema: dict,
    json_path: str,
    root: dict,
    manifest_path: Path,
    errors: list[str],
) -> list[str]:
    if "$ref" in schema:
        target = _resolve_schema_ref(root, str(schema["$ref"]))
        return _validate_schema_value(value, target, json_path, root, manifest_path, errors)

    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(isinstance(option, str) and _matches_type(value, option) for option in options):
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be {expected}")
            return errors

    if "enum" in schema and isinstance(schema["enum"], list) and not any(
        _json_equal(value, allowed) for allowed in schema["enum"]
    ):
        errors.append(
            f"{display(manifest_path)}: schema: {json_path} must be one of {schema['enum']}"
        )

    if isinstance(value, dict):
        required = schema.get("required", [])
        if isinstance(required, list):
            for key in required:
                if isinstance(key, str) and key not in value:
                    errors.append(f"{display(manifest_path)}: schema: {json_path}.{key} is required")
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            properties = {}
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            child_path = f"{json_path}.{key}"
            if key in properties and isinstance(properties[key], dict):
                _validate_schema_value(item, properties[key], child_path, root, manifest_path, errors)
            elif additional is False:
                errors.append(
                    f"{display(manifest_path)}: schema: {child_path} is not an allowed property"
                )
            elif isinstance(additional, dict):
                _validate_schema_value(item, additional, child_path, root, manifest_path, errors)
    elif isinstance(value, list):
        minimum_items = schema.get("minItems")
        if isinstance(minimum_items, int) and len(value) < minimum_items:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at least {minimum_items} item(s)"
            )
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                _validate_schema_value(item, items, f"{json_path}[{index}]", root, manifest_path, errors)
        if schema.get("uniqueItems") is True:
            for index, item in enumerate(value):
                if any(_json_equal(item, other) for other in value[:index]):
                    errors.append(
                        f"{display(manifest_path)}: schema: {json_path}[{index}] must be unique"
                    )
    elif isinstance(value, str):
        minimum_length = schema.get("minLength")
        if isinstance(minimum_length, int) and len(value) < minimum_length:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at least {minimum_length} character(s)"
            )
        maximum_length = schema.get("maxLength")
        if isinstance(maximum_length, int) and len(value) > maximum_length:
            errors.append(
                f"{display(manifest_path)}: schema: {json_path} must have at most {maximum_length} character(s)"
            )
        pattern = schema.get("pattern")
        if isinstance(pattern, str) and re.search(pattern, value) is None:
            errors.append(f"{display(manifest_path)}: schema: {json_path} does not match {pattern}")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        if isinstance(minimum, (int, float)) and value < minimum:
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be >= {minimum}")
        maximum = schema.get("maximum")
        if isinstance(maximum, (int, float)) and value > maximum:
            errors.append(f"{display(manifest_path)}: schema: {json_path} must be <= {maximum}")

    return errors


def validate_manifest_schema(manifest: dict, manifest_path: Path, schema: dict | None = None) -> list[str]:
    root = schema if schema is not None else load_task_schema()
    try:
        return _validate_schema_value(manifest, root, "$", root, manifest_path, [])
    except ValueError as error:
        return [f"{display(manifest_path)}: schema: {error}"]


def validate_task(task_dir: Path) -> tuple[list[str], list[str], dict | None]:
    errors: list[str] = []
    warnings: list[str] = []
    if task_dir.is_symlink():
        return [f"{display(task_dir)}: symlink not allowed"], warnings, None
    manifest_path = task_dir / "task.json"
    if manifest_path.is_symlink():
        return [f"{display(manifest_path)}: symlink not allowed"], warnings, None
    if not manifest_path.is_file():
        return [f"{display(task_dir)}: missing task.json"], warnings, None
    try:
        manifest = load_manifest(task_dir)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        return [f"{display(manifest_path)}: invalid task.json: {error}"], warnings, None

    try:
        task_schema = load_task_schema()
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        errors.append(f"{display(TASK_SCHEMA)}: cannot load task schema: {error}")
    else:
        errors.extend(validate_manifest_schema(manifest, manifest_path, task_schema))

    schema = manifest.get("schema_version")
    if not (
        isinstance(schema, int)
        and not isinstance(schema, bool)
        and schema in {LEGACY_SCHEMA_VERSION, SCHEMA_VERSION}
    ):
        errors.append(f"{display(manifest_path)}: unsupported schema_version")
    for key in ("id", "title", "owner", "created_at", "updated_at"):
        if not is_nonempty_str(manifest.get(key)):
            errors.append(f"{display(manifest_path)}: {key} must be a non-empty string")
    if is_nonempty_str(manifest.get("id")) and manifest["id"] != task_dir.name:
        errors.append(
            f"{display(manifest_path)}: id {manifest['id']!r} does not match directory {task_dir.name!r}"
        )
    risk_level = manifest.get("risk_level")
    if not is_nonempty_str(risk_level) or risk_level not in RISK_LEVELS:
        errors.append(f"{display(manifest_path)}: risk_level must be low, medium, or high")
    if schema == LEGACY_SCHEMA_VERSION:
        warnings.append(
            "task.json uses schema v1; autonomy is treated as approve/suggest compatibility default. "
            "Run `python3 scripts/sdlc.py migrate <task-dir>` to write schema v2."
        )
    autonomy = manifest.get("autonomy")
    if not isinstance(autonomy, dict):
        if schema == LEGACY_SCHEMA_VERSION and is_nonempty_str(risk_level):
            autonomy = default_autonomy(risk_level, str(manifest.get("owner") or ""))
            manifest = {**manifest, "autonomy": autonomy}
        else:
            errors.append(f"{display(manifest_path)}: autonomy must be an object")
            autonomy = {}
    autonomy_level = autonomy.get("level")
    if not is_nonempty_str(autonomy_level) or autonomy_level not in AUTONOMY_LEVELS:
        errors.append(
            f"{display(manifest_path)}: autonomy.level must be one of {sorted(AUTONOMY_LEVELS)}"
        )
    if not is_nonempty_str(autonomy.get("owner")):
        errors.append(f"{display(manifest_path)}: autonomy.owner must be a non-empty string")
    for limit in ("max_steps", "max_tool_calls", "max_runtime_minutes"):
        value = autonomy.get(limit)
        if not (isinstance(value, int) and not isinstance(value, bool) and value > 0):
            errors.append(f"{display(manifest_path)}: autonomy.{limit} must be a positive integer")
    max_retries = autonomy.get("max_retries")
    if not (isinstance(max_retries, int) and not isinstance(max_retries, bool) and max_retries >= 0):
        errors.append(f"{display(manifest_path)}: autonomy.max_retries must be a non-negative integer")
    network_access = autonomy.get("network_access")
    if not is_nonempty_str(network_access) or network_access not in {
        "disabled",
        "allowlisted",
        "required",
    }:
        errors.append(
            f"{display(manifest_path)}: autonomy.network_access must be disabled, allowlisted, or required"
        )
        network_access = None
    filesystem_scope = autonomy.get("filesystem_scope")
    if not isinstance(filesystem_scope, list) or not filesystem_scope or not all(
        is_nonempty_str(item) for item in filesystem_scope
    ):
        errors.append(f"{display(manifest_path)}: autonomy.filesystem_scope must be a non-empty string list")
    approval_points = autonomy.get("approval_points")
    if not isinstance(approval_points, list) or not approval_points or not all(
        is_nonempty_str(item) for item in approval_points
    ):
        errors.append(f"{display(manifest_path)}: autonomy.approval_points must be a non-empty string list")
    if not is_nonempty_str(autonomy.get("kill_switch")):
        errors.append(f"{display(manifest_path)}: autonomy.kill_switch must be documented")
    network_allowlist = autonomy.get("network_allowlist")
    if not isinstance(network_allowlist, list) or not all(
        is_nonempty_str(item) for item in network_allowlist
    ):
        errors.append(f"{display(manifest_path)}: autonomy.network_allowlist must be a string list")
    elif network_access in {"allowlisted", "required"} and not network_allowlist:
        errors.append(
            f"{display(manifest_path)}: network allowlist is required when network access is enabled"
        )
    requires_explicit_approval = autonomy_level == "autonomous" or (
        risk_level == "high" and autonomy_level == "act-with-audit"
    )
    if requires_explicit_approval and (
        not is_nonempty_str(autonomy.get("human_approver"))
        or not is_nonempty_str(autonomy.get("approval_evidence"))
    ):
        errors.append(f"{display(manifest_path)}: this autonomy/risk combination requires human approval evidence")
    stage = manifest.get("stage")
    if not is_nonempty_str(stage) or stage not in STAGES:
        errors.append(f"{display(manifest_path)}: unknown stage {stage!r}")

    gates = manifest.get("gates")
    if not isinstance(gates, dict):
        errors.append(f"{display(manifest_path)}: gates must be an object")
    else:
        for gate in GATES:
            entry = gates.get(gate)
            if not isinstance(entry, dict):
                errors.append(f"{display(manifest_path)}: missing gate {gate}")
                continue
            status = entry.get("status")
            if not is_nonempty_str(status) or status not in GATE_STATUSES:
                errors.append(f"{display(manifest_path)}: gate {gate} has invalid status {status!r}")
                continue
            if status in {"pass", "waived"}:
                owner = entry.get("owner")
                evidence = entry.get("evidence")
                if not is_nonempty_str(owner):
                    errors.append(f"{display(manifest_path)}: gate {gate} is {status} but owner is empty")
                if not is_nonempty_str(evidence):
                    errors.append(f"{display(manifest_path)}: gate {gate} is {status} but evidence is empty")
                elif not any(hint in evidence.lower() for hint in GATE_EVIDENCE_HINTS[gate]):
                    hints = ", ".join(GATE_EVIDENCE_HINTS[gate])
                    errors.append(
                        f"{display(manifest_path)}: gate {gate} is {status} but evidence should reference one of: {hints}"
                    )
            if status == "waived" and not is_nonempty_str(entry.get("reason")):
                errors.append(f"{display(manifest_path)}: gate {gate} is waived but reason is empty")
            if status in {"pending", "fail"}:
                warnings.append(f"gate {gate} is {status}")
        release = gates.get("release")
        if isinstance(release, dict) and release.get("status") in {"pass", "waived"}:
            if release.get("status") == "pass":
                for gate in GATES[:-1]:
                    prior = gates.get(gate)
                    if not isinstance(prior, dict) or prior.get("status") not in {"pass", "waived"}:
                        errors.append(
                            f"{display(manifest_path)}: release gate is pass but {gate} gate is not pass/waived"
                        )
            if risk_level == "high" and release.get("status") in {"pass", "waived"} and (
                not is_nonempty_str(autonomy.get("human_approver"))
                or not is_nonempty_str(autonomy.get("approval_evidence"))
            ):
                errors.append(
                    f"{display(manifest_path)}: high-risk release decision requires human autonomy approval evidence"
                )

    for artifact in ARTIFACTS:
        path = task_dir / artifact
        if (
            artifact == "autonomy-plan.md"
            and schema == LEGACY_SCHEMA_VERSION
            and not path.exists()
        ):
            warnings.append(
                "autonomy-plan.md is absent in schema v1; migrate the workspace before enabling autonomous actions"
            )
            continue
        if path.is_symlink():
            errors.append(f"{display(path)}: symlink not allowed")
            continue
        if not path.is_file():
            errors.append(f"{display(task_dir)}: missing {artifact}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"{display(path)}: unreadable: {error}")
            continue
        for heading in REQUIRED_HEADINGS[artifact]:
            if not has_heading(text, heading):
                errors.append(f"{display(path)}: missing heading {heading}")
        if "{{" in text or "}}" in text:
            errors.append(f"{display(path)}: unreplaced placeholder")

    for artifact, headings in OPTIONAL_HEADINGS.items():
        path = task_dir / artifact
        if path.is_symlink():
            errors.append(f"{display(path)}: symlink not allowed")
            continue
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"{display(path)}: unreadable: {error}")
            continue
        for heading in headings:
            if not has_heading(text, heading):
                errors.append(f"{display(path)}: missing heading {heading}")
        if "{{" in text or "}}" in text:
            errors.append(f"{display(path)}: unreplaced placeholder")

    return errors, warnings, manifest


def gate_report(manifest: dict | None) -> dict[str, str]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("gates"), dict):
        return {}
    report: dict[str, str] = {}
    for gate in GATES:
        entry = manifest["gates"].get(gate)
        if isinstance(entry, dict) and isinstance(entry.get("status"), str):
            report[gate] = entry["status"]
        else:
            report[gate] = "invalid"
    return report


def next_gate(report: dict[str, str]) -> str | None:
    for gate in GATES:
        if report.get(gate) not in {"pass", "waived"}:
            return gate
    return None


def find_tasks(root: Path) -> list[Path]:
    return sorted(path.parent for path in root.glob("*/task.json"))


def find_all_tasks(roots: list[Path]) -> list[Path]:
    tasks = {task for root in roots for task in find_tasks(root)}
    return sorted(tasks)


def task_result(task_dir: Path) -> tuple[dict, dict | None]:
    errors, warnings, manifest = validate_task(task_dir)
    report = gate_report(manifest)
    open_gates = [gate for gate, status in report.items() if status not in {"pass", "waived"}]
    return {
        "path": str(task_dir),
        "errors": errors,
        "warnings": warnings,
        "gates": report,
        "open_gates": open_gates,
        "ready": not errors and not open_gates,
    }, manifest


def print_report(task_dir: Path, errors: list[str], warnings: list[str], manifest: dict | None) -> None:
    title = manifest.get("title", "unknown") if isinstance(manifest, dict) else "unknown"
    print(f"Task: {task_dir.name} — {title}")
    if isinstance(manifest, dict):
        print(
            f"Owner: {manifest.get('owner', 'unknown')}; "
            f"risk: {manifest.get('risk_level', 'unknown')}; "
            f"stage: {manifest.get('stage', 'unknown')}"
        )
    report = gate_report(manifest)
    for gate in GATES:
        print(f"  {gate:14} {report.get(gate, 'missing')}")
    upcoming = next_gate(report)
    if upcoming:
        print(f"Next gate: {upcoming}")
    else:
        print("All gates are pass or waived.")
    for warning in warnings:
        print(f"Warning: {warning}")
    for error in errors:
        print(f"Error: {error}", file=sys.stderr)


def cmd_new(args: argparse.Namespace) -> int:
    output = Path(args.output).expanduser() if args.output else DEFAULT_WORK_DIR / args.id
    try:
        written = create_task(output, args.id, args.title, args.owner, args.risk)
    except (ValueError, FileExistsError, OSError) as error:
        print(f"Cannot create task: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "path": str(output),
                    "schema_version": SCHEMA_VERSION,
                    "files": [str(path) for path in written],
                    "next": [
                        f"fill task-contract.md, then update gates in {output / 'task.json'}",
                        f"python3 scripts/sdlc.py check {output}",
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Created {display(output)} ({len(written)} files)")
    print(f"Next: fill task-contract.md, then update gates in {display(output / 'task.json')}.")
    print(f"Check: python3 scripts/sdlc.py check {display(output)}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    if args.all:
        roots = [Path(path).expanduser() for path in args.root] if args.root else [DEFAULT_EXAMPLE_DIR, DEFAULT_WORK_DIR]
        if args.root:
            missing = [root for root in roots if not root.is_dir()]
            if missing:
                if args.json:
                    print("[]")
                print(
                    f"Root does not exist: {', '.join(display(root) for root in missing)}",
                    file=sys.stderr,
                )
                return 1
        tasks = find_all_tasks(roots)
        if not tasks:
            if args.json:
                print("[]")
            else:
                print("No task workspaces found.")
            return 1
    else:
        if not args.path:
            print("Provide a task directory or use --all.", file=sys.stderr)
            return 2
        tasks = [Path(args.path).expanduser()]

    results: list[dict] = []
    failed = False
    for task_dir in tasks:
        payload, manifest = task_result(task_dir)
        task_failed = bool(payload["errors"]) or bool(payload["open_gates"])
        failed = failed or task_failed
        results.append(payload)
        if not args.json:
            print_report(task_dir, payload["errors"], payload["warnings"], manifest)
            if payload["open_gates"]:
                print(f"Open gates: {', '.join(payload['open_gates'])}", file=sys.stderr)
            if len(tasks) > 1:
                print()

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1 if failed else 0
    if failed:
        print("SDLC check failed: close errors and open gates.", file=sys.stderr)
        return 1
    print(f"SDLC check passed ({len(tasks)} task(s)).")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    payload, manifest = task_result(task_dir)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_report(task_dir, payload["errors"], payload["warnings"], manifest)
    if payload["errors"]:
        return 1
    if payload["open_gates"]:
        return 3
    return 0


def cmd_learn(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    errors, _, manifest = validate_task(task_dir)
    if errors or not isinstance(manifest, dict):
        print("Cannot create learning record: task has validation errors", file=sys.stderr)
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1
    record = task_dir / "learning-record.md"
    if record.is_symlink():
        print(f"{display(record)} is a symlink; refusing to write", file=sys.stderr)
        return 1
    if record.exists() and not args.force:
        print(f"{display(record)} already exists; use --force to overwrite", file=sys.stderr)
        return 1
    values = {
        "id": clean_text(str(manifest.get("id", task_dir.name)), 64),
        "title": clean_text(str(manifest["title"]), 200),
        "owner": clean_text(str(manifest["owner"]), 100),
        "risk": clean_text(str(manifest.get("risk_level", "medium")), 20),
        "date": date.today().isoformat(),
    }
    temp_path: Path | None = None
    try:
        text = render_template("learning-record.md", values)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=task_dir,
            prefix=".learning-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(text)
            temp_path = Path(handle.name)
        temp_path.replace(record)
    except (OSError, ValueError) as error:
        print(f"Cannot write learning record: {error}", file=sys.stderr)
        return 1
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    if args.json:
        print(
            json.dumps(
                {"path": str(record), "task": str(task_dir), "created": True},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Created {display(record)}")
    print("Fill trigger, evidence, lesson, target, scope/expiry, verification, and decision.")
    print("Then run: python3 scripts/sdlc.py check " + display(task_dir))
    return 0


def cmd_migrate(args: argparse.Namespace) -> int:
    task_dir = Path(args.path).expanduser()
    errors, _, manifest = validate_task(task_dir)
    migration_compatible_errors = [
        error
        for error in errors
        if "high-risk release decision requires human autonomy approval evidence" not in error
    ]
    if not isinstance(manifest, dict) or migration_compatible_errors:
        print("Cannot migrate task: fix validation errors first.", file=sys.stderr)
        for error in migration_compatible_errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1
    version = manifest.get("schema_version")
    if version == SCHEMA_VERSION:
        if args.json:
            print(
                json.dumps(
                    {
                        "path": str(task_dir),
                        "schema_version": SCHEMA_VERSION,
                        "migrated": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(f"{display(task_dir)} already uses schema v{SCHEMA_VERSION}.")
        return 0
    if version != LEGACY_SCHEMA_VERSION:
        print(f"Unsupported schema version: {version!r}", file=sys.stderr)
        return 1

    owner = manifest.get("owner")
    risk = manifest.get("risk_level")
    if not is_nonempty_str(owner) or not is_nonempty_str(risk) or risk not in RISK_LEVELS:
        print("Cannot migrate task: owner or risk_level is invalid.", file=sys.stderr)
        return 1
    autonomy = default_autonomy(risk, owner)
    updated = {
        **manifest,
        "schema_version": SCHEMA_VERSION,
        "updated_at": date.today().isoformat(),
        "autonomy": manifest.get("autonomy") if isinstance(manifest.get("autonomy"), dict) else autonomy,
    }

    manifest_path = task_dir / "task.json"
    autonomy_path = task_dir / "autonomy-plan.md"
    if manifest_path.is_symlink() or autonomy_path.is_symlink():
        print("Cannot migrate symlinked task artifacts.", file=sys.stderr)
        return 1

    values = {
        "id": str(manifest.get("id", task_dir.name)),
        "title": clean_text(str(manifest.get("title", "")), 200),
        "owner": clean_text(owner, 100),
        "risk": risk,
        "date": date.today().isoformat(),
    }
    new_plan = None
    if not autonomy_path.exists():
        new_plan = render_template("autonomy-plan.md", values)

    temp_paths: list[Path] = []
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=task_dir, prefix=".task-", suffix=".tmp", delete=False
        ) as handle:
            handle.write(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
            manifest_temp = Path(handle.name)
        temp_paths.append(manifest_temp)
        plan_temp = None
        if new_plan is not None:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=task_dir, prefix=".autonomy-", suffix=".tmp", delete=False
            ) as handle:
                handle.write(new_plan)
                plan_temp = Path(handle.name)
            temp_paths.append(plan_temp)
        if plan_temp is not None:
            plan_temp.replace(autonomy_path)
        manifest_temp.replace(manifest_path)
    except (OSError, ValueError) as error:
        print(f"Cannot migrate task: {error}", file=sys.stderr)
        return 1
    finally:
        for temp_path in temp_paths:
            temp_path.unlink(missing_ok=True)

    release_blocked = any(
        "high-risk release decision requires human autonomy approval evidence" in error
        for error in errors
    )
    if args.json:
        print(
            json.dumps(
                {
                    "path": str(task_dir),
                    "schema_version": SCHEMA_VERSION,
                    "migrated": True,
                    "autonomy_created": new_plan is not None,
                    "release_blocked": release_blocked,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"Migrated {display(task_dir)} to schema v{SCHEMA_VERSION}.")
    print("Default autonomy is approve (suggest for high risk); review autonomy-plan.md before execution.")
    if release_blocked:
        print("Release remains blocked until human approval and evidence are recorded.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Exit codes: 0 success; 1 validation or operational error; "
            "2 usage error; 3 open gates for status."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_parser = subparsers.add_parser(
        "init",
        aliases=["new"],
        help="create a task workspace from templates",
        description="Create a task workspace from templates. `new` is a compatibility alias.",
    )
    new_parser.add_argument("id")
    new_parser.add_argument("--title", required=True)
    new_parser.add_argument("--owner", required=True)
    new_parser.add_argument("--risk", choices=sorted(RISK_LEVELS), default="medium")
    new_parser.add_argument("--output")
    new_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    new_parser.set_defaults(func=cmd_new)

    check_parser = subparsers.add_parser("check", help="validate task workspaces and closed gates")
    check_parser.add_argument("path", nargs="?")
    check_parser.add_argument("--all", action="store_true", help="check examples and work, or --root")
    check_parser.add_argument("--root", action="append", help="root directory to scan; repeatable")
    check_parser.add_argument("--json", action="store_true")
    check_parser.set_defaults(func=cmd_check)

    status_parser = subparsers.add_parser("status", help="show gate status for one task")
    status_parser.add_argument("path")
    status_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    status_parser.set_defaults(func=cmd_status)

    learn_parser = subparsers.add_parser("learn", help="create a learning record for a task")
    learn_parser.add_argument("path")
    learn_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    learn_parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing learning record after preserving the prior version",
    )
    learn_parser.set_defaults(func=cmd_learn)

    migrate_parser = subparsers.add_parser("migrate", help="migrate a legacy task workspace")
    migrate_parser.add_argument("path")
    migrate_parser.add_argument("--json", action="store_true", help="print machine-readable result")
    migrate_parser.set_defaults(func=cmd_migrate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

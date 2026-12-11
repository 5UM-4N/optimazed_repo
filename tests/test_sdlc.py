import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import sdlc


def make_task(directory: Path, task_id: str = "demo") -> Path:
    output = directory / task_id
    sdlc.create_task(output, task_id, "Demo task", "owner", "low", today="2026-11-30")
    return output


def update_manifest(task_dir: Path, mutate) -> None:
    path = task_dir / "task.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def close_all_gates(task_dir: Path) -> None:
    evidence = {
        "intake": "task-contract.md: criteria",
        "design": "design.md: decision",
        "plan": "task-contract.md: plan",
        "implementation": "decision-log.md: diff/commit",
        "verification": "eval-plan.md: results",
        "review": "risk-register.md: findings",
        "release": "release-checklist.md: checks",
    }

    def mutate(data):
        for gate, value in evidence.items():
            data["gates"][gate] = {
                "status": "pass",
                "owner": "owner",
                "evidence": value,
            }

    update_manifest(task_dir, mutate)


class SdlcTests(unittest.TestCase):
    def test_create_task_writes_manifest_and_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["id"], "demo")
            self.assertEqual(manifest["stage"], "intake")
            self.assertEqual(set(manifest["gates"]), set(sdlc.GATES))
            for artifact in sdlc.ARTIFACTS:
                self.assertTrue((task_dir / artifact).is_file(), artifact)

    def test_new_task_has_warnings_but_no_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            errors, warnings, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])
            self.assertIn("gate intake is pending", warnings)

    def test_task_schema_matches_generated_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])

    def test_schema_rejects_unknown_properties(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["unexpected"] = True
                data["gates"]["intake"]["extra"] = "x"

            update_manifest(task_dir, mutate)
            errors = sdlc.validate_manifest_schema(
                sdlc.load_manifest(task_dir), task_dir / "task.json"
            )
            self.assertTrue(any("$.unexpected is not an allowed property" in error for error in errors))
            self.assertTrue(
                any("$.gates.intake.extra is not an allowed property" in error for error in errors)
            )

    def test_schema_rejects_invalid_types_ranges_and_arrays(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["title"] = 42
                data["autonomy"]["max_steps"] = 0
                data["autonomy"]["filesystem_scope"] = []
                data["autonomy"]["network_allowlist"] = [1]

            update_manifest(task_dir, mutate)
            errors = sdlc.validate_manifest_schema(
                sdlc.load_manifest(task_dir), task_dir / "task.json"
            )
            self.assertTrue(any("$.title must be string" in error for error in errors))
            self.assertTrue(any("$.autonomy.max_steps must be >= 1" in error for error in errors))
            self.assertTrue(any("$.autonomy.filesystem_scope must have at least 1 item" in error for error in errors))
            self.assertTrue(any("$.autonomy.network_allowlist[0] must be string" in error for error in errors))

    def test_schema_allows_legacy_manifest_without_autonomy(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])
            errors, warnings, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])
            self.assertTrue(any("schema v1" in warning for warning in warnings))

    def test_migrated_manifest_matches_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            with contextlib.redirect_stdout(io.StringIO()):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])

    def test_missing_task_schema_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            missing = Path(directory) / "missing.schema.json"
            with mock.patch.object(sdlc, "TASK_SCHEMA", missing):
                errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("cannot load task schema" in error for error in errors))

    def test_autonomy_defaults_are_conservative_and_machine_checkable(self):
        with tempfile.TemporaryDirectory() as directory:
            low_task = make_task(Path(directory), "low-task")
            sdlc.create_task(Path(directory) / "high-task", "high-task", "High task", "owner", "high")
            low = json.loads((low_task / "task.json").read_text(encoding="utf-8"))["autonomy"]
            high = json.loads((Path(directory) / "high-task" / "task.json").read_text(encoding="utf-8"))["autonomy"]
            self.assertEqual(low["level"], "approve")
            self.assertEqual(high["level"], "suggest")
            self.assertEqual(low["network_access"], "disabled")
            self.assertEqual(low["filesystem_scope"], ["task workspace"])
            self.assertIn("## Kill switch and recovery", (low_task / "autonomy-plan.md").read_text())

    def test_high_risk_release_requires_human_approval_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = Path(directory) / "high-task"
            sdlc.create_task(task_dir, "high-task", "High task", "owner", "high")
            close_all_gates(task_dir)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("high-risk release decision requires human autonomy approval evidence" in error for error in errors))

            def approve(data):
                data["autonomy"]["human_approver"] = "review-owner"
                data["autonomy"]["approval_evidence"] = "approval record: R-123"

            update_manifest(task_dir, approve)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_high_risk_release_waiver_also_requires_human_approval_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = Path(directory) / "high-task"
            sdlc.create_task(task_dir, "high-task", "High task", "owner", "high")
            close_all_gates(task_dir)

            def waive_release(data):
                data["gates"]["release"] = {
                    "status": "waived",
                    "owner": "owner",
                    "evidence": "release-checklist.md: deployment not in scope",
                    "reason": "No deployment in this task",
                }

            update_manifest(task_dir, waive_release)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("high-risk release decision requires human autonomy approval evidence" in error for error in errors))

    def test_autonomous_level_requires_explicit_approval_even_for_low_risk(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["autonomy"]["level"] = "autonomous"

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("requires human approval evidence" in error for error in errors))

    def test_network_allowlist_required_when_network_enabled(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["autonomy"]["network_access"] = "allowlisted"

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("network allowlist is required" in error for error in errors))

    def test_migrate_v1_adds_conservative_autonomy_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(manifest["schema_version"], sdlc.SCHEMA_VERSION)
            self.assertEqual(manifest["autonomy"]["level"], "approve")
            self.assertTrue((task_dir / "autonomy-plan.md").is_file())
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_pass_gate_requires_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"].update({"status": "pass", "owner": "owner"})

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("evidence is empty" in error for error in errors))

    def test_pass_gate_rejects_null_owner_and_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"] = {"status": "pass", "owner": None, "evidence": None}

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("owner is empty" in error for error in errors))
            self.assertTrue(any("evidence is empty" in error for error in errors))

    def test_pass_gate_evidence_must_reference_expected_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"].update(
                    {"status": "pass", "owner": "owner", "evidence": "looks good"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("should reference one of" in error for error in errors))

    def test_release_gate_requires_prior_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["release"].update(
                    {"status": "pass", "owner": "owner", "evidence": "release-checklist.md"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("release gate is pass but intake gate" in error for error in errors))

    def test_gate_report_handles_malformed_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"] = "pass"

            update_manifest(task_dir, mutate)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.gate_report(manifest)["intake"], "invalid")

    def test_unhashable_fields_are_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["risk_level"] = []
                data["stage"] = {}
                data["gates"]["intake"]["status"] = []

            update_manifest(task_dir, mutate)
            errors, _, manifest = sdlc.validate_task(task_dir)
            self.assertTrue(any("risk_level" in error for error in errors))
            self.assertTrue(any("unknown stage" in error for error in errors))
            self.assertTrue(any("invalid status" in error for error in errors))
            self.assertEqual(sdlc.gate_report(manifest)["intake"], "invalid")

    def test_evidence_hint_rejects_negated_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["review"].update(
                    {"status": "pass", "owner": "owner", "evidence": "no review performed"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("should reference one of" in error for error in errors))

    def test_status_returns_3_for_open_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["status", str(task_dir)])
            self.assertEqual(code, 3)

    def test_learn_creates_learning_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir)])
            self.assertEqual(code, 0)
            record = task_dir / "learning-record.md"
            self.assertTrue(record.is_file())
            text = record.read_text(encoding="utf-8")
            self.assertIn("## Trigger", text)
            self.assertIn("## Evidence", text)

    def test_learn_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 1)

    def test_learn_force_replaces_existing_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
            record = task_dir / "learning-record.md"
            record.write_text(record.read_text(encoding="utf-8") + "\nOLD\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir), "--force"]), 0)
            self.assertNotIn("OLD", record.read_text(encoding="utf-8"))

    def test_learn_rejects_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"] = {}

            update_manifest(task_dir, mutate)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertFalse((task_dir / "learning-record.md").exists())

    def test_learn_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = make_task(root, "source")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(source)]), 0)
            target = source / "learning-record.md"
            before = target.read_text(encoding="utf-8")
            task_dir = make_task(root, "target")
            (task_dir / "learning-record.md").symlink_to(target)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir), "--force"])
            self.assertEqual(code, 1)
            self.assertEqual(target.read_text(encoding="utf-8"), before)

    def test_learn_missing_path_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(Path(directory) / "missing")])
            self.assertEqual(code, 1)

    def test_generated_learning_record_is_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_unreplaced_placeholders_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "task-brief.md").write_text(
                sdlc.render_template("task-brief.md", {}),
                encoding="utf-8",
            )
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("unreplaced placeholder" in error for error in errors))

    def test_optional_task_brief_headings_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            text = sdlc.render_template(
                "task-brief.md",
                {
                    "id": "demo",
                    "title": "Demo",
                    "owner": "owner",
                    "risk": "low",
                    "date": "2026-11-30",
                },
            ).replace("## Context", "## Background")
            (task_dir / "task-brief.md").write_text(text, encoding="utf-8")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Context" in error for error in errors))

    def test_optional_learning_record_headings_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sdlc.main(["learn", str(task_dir)])
            record = task_dir / "learning-record.md"
            record.write_text(
                record.read_text(encoding="utf-8").replace("## Evidence", "## Proof"),
                encoding="utf-8",
            )
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Evidence" in error for error in errors))

    def test_json_with_missing_root_is_empty_list(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", str(missing), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout.getvalue()), [])

    def test_heading_inside_fence_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            design = task_dir / "design.md"
            text = design.read_text(encoding="utf-8").replace("## Rollback", "## Undo")
            design.write_text(text + "\n```text\n## Rollback\n```\n", encoding="utf-8")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Rollback" in error for error in errors))

    def test_check_cli_fails_with_open_gates_and_json_is_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", str(task_dir), "--json"])
            self.assertEqual(code, 1)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload[0]["open_gates"][0], "intake")
            self.assertFalse(payload[0]["ready"])

    def test_check_cli_passes_when_all_gates_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            close_all_gates(task_dir)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", str(task_dir)])
            self.assertEqual(code, 0)
            self.assertIn("SDLC check passed", stdout.getvalue())

    def test_check_all_fails_on_empty_root(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", directory])
            self.assertEqual(code, 1)
            self.assertIn("No task workspaces", stdout.getvalue())

    def test_template_placeholder_is_not_resubstituted(self):
        text = sdlc.render_template(
            "task-contract.md",
            {
                "id": "demo",
                "title": "{{date}}",
                "owner": "owner",
                "risk": "low",
                "date": "2026-11-30",
            },
        )
        self.assertIn("# Task contract: {{date}}", text)

    def test_create_refuses_non_empty_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "demo"
            output.mkdir()
            (output / "existing.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                sdlc.create_task(output, "demo", "Demo", "owner")

    def test_create_refuses_symlink_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "real"
            real.mkdir()
            link = root / "link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                sdlc.create_task(link, "demo", "Demo", "owner")

    def test_symlink_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            target = task_dir / "task-contract.md"
            design = task_dir / "design.md"
            design.unlink()
            design.symlink_to(target)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_symlink_task_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = make_task(root, "real")
            link = root / "link"
            link.symlink_to(real, target_is_directory=True)
            errors, _, _ = sdlc.validate_task(link)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_symlink_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = task_dir / "task.json"
            real = task_dir / "task.json.real"
            manifest.rename(real)
            manifest.symlink_to(real)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_invalid_task_id_is_rejected(self):
        with self.assertRaises(ValueError):
            sdlc.create_task(Path("/tmp/does-not-matter"), "Bad ID", "Demo", "owner")

    def test_version_and_help_exit_zero(self):
        for argv in (["--version"], ["--help"]):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    sdlc.main(argv)
            self.assertEqual(caught.exception.code, 0)
            self.assertTrue(stdout.getvalue().strip())
        version_stdout = io.StringIO()
        with contextlib.redirect_stdout(version_stdout), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sdlc.main(["--version"])
        self.assertIn(sdlc.__version__, version_stdout.getvalue())
        help_stdout = io.StringIO()
        with contextlib.redirect_stdout(help_stdout), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sdlc.main(["--help"])
        self.assertIn("init", help_stdout.getvalue())

    def test_init_json_creates_workspace_and_reports_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "init-task"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(
                    [
                        "init",
                        "init-task",
                        "--title",
                        "Init task",
                        "--owner",
                        "owner",
                        "--output",
                        str(output),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["path"], str(output))
            self.assertEqual(payload["schema_version"], sdlc.SCHEMA_VERSION)
            self.assertTrue(payload["files"])
            self.assertTrue((output / "task.json").is_file())
            for item in payload["files"]:
                self.assertTrue(Path(item).exists(), item)

    def test_new_alias_still_creates_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "alias-task"
            with contextlib.redirect_stdout(io.StringIO()):
                code = sdlc.main(
                    [
                        "new",
                        "alias-task",
                        "--title",
                        "Alias task",
                        "--owner",
                        "owner",
                        "--output",
                        str(output),
                    ]
                )
            self.assertEqual(code, 0)
            self.assertTrue((output / "task.json").is_file())

    def test_status_json_matches_check_json_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            check_stdout = io.StringIO()
            with contextlib.redirect_stdout(check_stdout):
                check_code = sdlc.main(["check", str(task_dir), "--json"])
            status_stdout = io.StringIO()
            with contextlib.redirect_stdout(status_stdout):
                status_code = sdlc.main(["status", str(task_dir), "--json"])
            self.assertEqual(check_code, 1)
            self.assertEqual(status_code, 3)
            check_payload = json.loads(check_stdout.getvalue())[0]
            status_payload = json.loads(status_stdout.getvalue())
            self.assertEqual(set(status_payload), set(check_payload))
            self.assertEqual(status_payload["path"], check_payload["path"])

    def test_status_exit_codes_are_stable(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 3)
            close_all_gates(task_dir)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 0)

            def break_manifest(data):
                data["id"] = "different"

            update_manifest(task_dir, break_manifest)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 1)

    def test_learn_json_reports_created_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["learn", str(task_dir), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["created"])
            self.assertTrue(Path(payload["path"]).is_file())

    def test_migrate_json_reports_schema_version(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["migrate", str(task_dir), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["migrated"])
            self.assertEqual(payload["schema_version"], sdlc.SCHEMA_VERSION)

    def test_demo_example_is_valid_and_complete(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "sdlc-demo"
        if not example.exists():
            self.skipTest("demo example is not created yet")
        errors, warnings, manifest = sdlc.validate_task(example)
        self.assertEqual(errors, [])
        self.assertIsNotNone(manifest)
        self.assertEqual(sdlc.next_gate(sdlc.gate_report(manifest)), None)
        self.assertTrue(all(status in {"pass", "waived"} for status in sdlc.gate_report(manifest).values()))


if __name__ == "__main__":
    unittest.main()

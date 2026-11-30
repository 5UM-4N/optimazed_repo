import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import automate


class AutomateTests(unittest.TestCase):
    def test_collect_roadmap_items_only_open(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ROADMAP.md"
            path.write_text(
                "## План\n- [ ] Первый пункт\n- [x] Закрытый пункт\n- [ ] Второй\n",
                encoding="utf-8",
            )
            self.assertEqual(
                automate.collect_roadmap_items(path),
                ["Первый пункт", "Второй"],
            )

    def test_collect_human_items_from_sdlc_and_reference(self):
        checks = [
            {
                "name": "sdlc",
                "stdout": json.dumps(
                    [
                        {
                            "path": "examples/demo",
                            "open_gates": ["release"],
                            "errors": [],
                        }
                    ]
                ),
                "returncode": 1,
            },
            {
                "name": "reference",
                "stdout": json.dumps(
                    {
                        "changed": [{"source_id": "docs-a"}],
                        "new": [],
                        "missing": [],
                        "not_synced": [],
                        "pending_review": [{"source_id": "docs-b"}],
                    }
                ),
                "returncode": 0,
            },
        ]
        items = automate.collect_human_items(checks)
        self.assertIn("SDLC examples/demo: закрыть gate `release`", items)
        self.assertIn("Reference review: changed `docs-a`", items)
        self.assertIn("Reference review: 1 source(s) без содержательного review", items)
        self.assertTrue(any("security/privacy" in item for item in items))

    def test_render_markdown_contains_sections(self):
        report = {
            "generated_at": "2026-11-30T00:00:00+00:00",
            "automated_checks": "pass",
            "failed_checks": [],
            "human_review": ["Проверить release"],
            "repo_map": {"files": 3, "truncated": False, "tests": 1, "docs": 1, "languages": {"Python": 2}},
            "checks": [
                {
                    "name": "docs",
                    "command": "python scripts/check_docs.py",
                    "returncode": 0,
                    "duration_seconds": 0.1,
                    "stdout": "ok",
                    "stderr": "",
                }
            ],
        }
        text = automate.render_markdown(report)
        self.assertIn("Automated checks: **PASS**", text)
        self.assertIn("Human review queue", text)
        self.assertIn("Проверить release", text)
        self.assertIn("Repository map", text)

    def test_build_report_fails_on_nonzero_check(self):
        checks = [
            {"name": "ok", "returncode": 0, "duration_seconds": 0, "stdout": "", "stderr": ""},
            {"name": "bad", "returncode": 1, "duration_seconds": 0, "stdout": "", "stderr": ""},
        ]
        report = automate.build_report(checks, [], {})
        self.assertEqual(report["automated_checks"], "fail")
        self.assertEqual(report["failed_checks"], ["bad"])

    def test_timeout_bytes_are_decoded(self):
        subprocess_timeout = automate.subprocess.TimeoutExpired(
            cmd=["fake"], timeout=1, output=b"partial output"
        )
        with patch.object(automate.subprocess, "run", side_effect=subprocess_timeout):
            check = automate.run_check("timeout", ["-c", "pass"], 1)
        self.assertEqual(check["returncode"], -1)
        self.assertIn("partial output", check["stdout"])

    def test_markdown_output_cannot_close_command_fence(self):
        report = {
            "generated_at": "2026-11-30T00:00:00+00:00",
            "automated_checks": "pass",
            "failed_checks": [],
            "human_review": [],
            "repo_map": {},
            "checks": [
                {
                    "name": "hostile-output",
                    "command": "python test",
                    "returncode": 0,
                    "duration_seconds": 0.1,
                    "stdout": "```\n# Forged heading\n```",
                    "stderr": "",
                }
            ],
        }
        text = automate.render_markdown(report)
        self.assertIn("````text", text)
        self.assertIn("````\n", text)
        self.assertIn("Automated checks: **PASS**", text)
        self.assertIn("not a release approval", text)

    def test_untrusted_inline_values_cannot_inject_markdown(self):
        report = {
            "generated_at": "2026-11-30T00:00:00+00:00",
            "automated_checks": "pass",
            "failed_checks": [],
            "human_review": ["item\n# forged heading | `code` <tag>"],
            "repo_map": {
                "files": 1,
                "truncated": False,
                "tests": 0,
                "docs": 0,
                "languages": {"Python\n# forged": 1},
            },
            "checks": [],
        }
        text = automate.render_markdown(report)
        self.assertNotIn("item\n# forged heading", text)
        self.assertNotIn("Languages: Python\n# forged", text)
        self.assertIn("&#124;", text)
        self.assertIn("&lt;tag&gt;", text)

    def test_positive_timeout_parser(self):
        self.assertEqual(automate.positive_int("5"), 5)
        for value in ("0", "-1", "x"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                automate.positive_int(value)

    def test_run_check_captures_exit_code(self):
        ok = automate.run_check("ok", ["-c", "print('ok')"], 10)
        self.assertEqual(ok["returncode"], 0)
        self.assertIn("ok", ok["stdout"])
        bad = automate.run_check("bad", ["-c", "raise SystemExit(2)"], 10)
        self.assertEqual(bad["returncode"], 2)

    def test_run_check_does_not_forward_ambient_secrets(self):
        completed = automate.subprocess.CompletedProcess(["fake"], 0, stdout="ok", stderr="")
        with patch.dict(os.environ, {"PATH": "/bin", "OPENAI_API_KEY": "do-not-forward"}, clear=True):
            with patch.object(automate.subprocess, "run", return_value=completed) as run:
                automate.run_check("env", ["-c", "pass"], 1)
        env = run.call_args.kwargs["env"]
        self.assertEqual(env["PATH"], "/bin")
        self.assertNotIn("OPENAI_API_KEY", env)

    def test_run_check_replaces_invalid_utf8_output(self):
        completed = automate.subprocess.CompletedProcess(["fake"], 0, stdout=b"\xff", stderr=b"")
        with patch.object(automate.subprocess, "run", return_value=completed):
            check = automate.run_check("encoding", ["-c", "pass"], 1)
        self.assertEqual(check["returncode"], 0)
        self.assertIn("\ufffd", check["stdout"])

    def test_write_report_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target.md"
            target.write_text("safe", encoding="utf-8")
            link = Path(directory) / "status.md"
            link.symlink_to(target)
            with self.assertRaises(ValueError):
                automate.write_report(link, "report")
            self.assertEqual(target.read_text(encoding="utf-8"), "safe")

    def test_main_writes_report(self):
        fake = {
            "command": "python fake",
            "returncode": 0,
            "duration_seconds": 0,
            "stdout": "{}",
            "stderr": "",
        }

        def fake_run(name, args, timeout):
            return {**fake, "name": name}

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.md"
            with patch.object(automate, "run_check", side_effect=fake_run):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = automate.main(["--write", str(path), "--timeout", "60"])
            self.assertEqual(code, 0)
            self.assertTrue(path.is_file())
            self.assertIn("# Project status", path.read_text(encoding="utf-8"))

    def test_json_with_write_keeps_stdout_machine_readable(self):
        fake = {
            "command": "python fake",
            "returncode": 0,
            "duration_seconds": 0,
            "stdout": "{}",
            "stderr": "",
        }

        def fake_run(name, args, timeout):
            return {**fake, "name": name}

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.md"
            stdout = io.StringIO()
            stderr = io.StringIO()
            with patch.object(automate, "run_check", side_effect=fake_run):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    code = automate.main(["--write", str(path), "--json", "--timeout", "60"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["automated_checks"], "pass")
            self.assertIn("Wrote", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

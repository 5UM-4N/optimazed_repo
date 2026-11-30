import contextlib
import io
import json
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
            "overall": "pass",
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
        self.assertIn("Overall: **PASS**", text)
        self.assertIn("Human review queue", text)
        self.assertIn("Проверить release", text)
        self.assertIn("Repository map", text)

    def test_build_report_fails_on_nonzero_check(self):
        checks = [
            {"name": "ok", "returncode": 0, "duration_seconds": 0, "stdout": "", "stderr": ""},
            {"name": "bad", "returncode": 1, "duration_seconds": 0, "stdout": "", "stderr": ""},
        ]
        report = automate.build_report(checks, [], {})
        self.assertEqual(report["overall"], "fail")
        self.assertEqual(report["failed_checks"], ["bad"])

    def test_run_check_captures_exit_code(self):
        ok = automate.run_check("ok", ["-c", "print('ok')"], 10)
        self.assertEqual(ok["returncode"], 0)
        self.assertIn("ok", ok["stdout"])
        bad = automate.run_check("bad", ["-c", "raise SystemExit(2)"], 10)
        self.assertEqual(bad["returncode"], 2)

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


if __name__ == "__main__":
    unittest.main()

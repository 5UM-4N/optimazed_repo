import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import reference_review


class ReferenceReviewTests(unittest.TestCase):
    def test_compare_reports_changed_new_missing_and_pending(self):
        current = {
            "a": {"source_id": "a", "sha256": "1", "characters": 10, "topic": "t"},
            "b": {"source_id": "b", "sha256": "2", "characters": 20, "topic": "t"},
            "c": {"source_id": "c", "sha256": "3", "characters": 30, "topic": "t"},
        }
        baseline = {
            "a": {"source_id": "a", "sha256": "1", "status": "reviewed"},
            "b": {"source_id": "b", "sha256": "0", "status": "baseline", "baseline_at": "2026-01-01"},
            "d": {"source_id": "d", "sha256": "4", "status": "baseline"},
        }
        report = reference_review.compare(current, baseline)
        self.assertEqual([entry["source_id"] for entry in report["changed"]], ["b"])
        self.assertEqual([entry["source_id"] for entry in report["new"]], ["c"])
        self.assertEqual([entry["source_id"] for entry in report["missing"]], ["d"])
        self.assertEqual([entry["source_id"] for entry in report["pending_review"]], ["b", "c"])

    def test_write_baseline_rejects_symlink_log(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target.json"
            target.write_text("safe", encoding="utf-8")
            log = Path(directory) / "review-log.json"
            log.symlink_to(target)
            with self.assertRaises(ValueError):
                reference_review.write_baseline({}, log)
            self.assertEqual(target.read_text(encoding="utf-8"), "safe")

    def test_write_baseline_rejects_symlinked_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "real"
            real.mkdir()
            link = root / "link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                reference_review.write_baseline({}, link / "review-log.json")
            self.assertFalse((real / "review-log.json").exists())

    def test_write_baseline_preserves_reviewed_entry_and_resets_changed_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "review-log.json"
            log.write_text(
                json.dumps(
                    {
                        "sources": [
                            {
                                "source_id": "a",
                                "sha256": "1",
                                "status": "reviewed",
                                "baseline_at": "2026-01-01",
                                "reviewed_at": "2026-01-02",
                                "reviewer": "reviewer",
                                "notes": "checked",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            current = {
                "a": {"source_id": "a", "sha256": "1", "characters": 10, "topic": "t"},
                "b": {"source_id": "b", "sha256": "2", "characters": 20, "topic": "t"},
            }
            reference_review.write_baseline(current, log, today="2026-02-01")
            entries = {entry["source_id"]: entry for entry in json.loads(log.read_text())["sources"]}
            self.assertEqual(entries["a"]["status"], "reviewed")
            self.assertEqual(entries["a"]["reviewed_at"], "2026-01-02")
            self.assertEqual(entries["b"]["status"], "baseline")
            self.assertIsNone(entries["b"]["reviewed_at"])

            current["a"]["sha256"] = "9"
            reference_review.write_baseline(current, log, today="2026-03-01")
            entries = {entry["source_id"]: entry for entry in json.loads(log.read_text())["sources"]}
            self.assertEqual(entries["a"]["status"], "baseline")
            self.assertIsNone(entries["a"]["reviewed_at"])
            self.assertEqual(entries["a"]["baseline_at"], "2026-03-01")
            self.assertIn("changed", entries["a"]["notes"])


if __name__ == "__main__":
    unittest.main()

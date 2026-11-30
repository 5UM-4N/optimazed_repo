import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import repo_map


class RepoMapTests(unittest.TestCase):
    def make_repo(self, root: Path) -> None:
        (root / "README.md").write_text("# Repo\n", encoding="utf-8")
        (root / "docs").mkdir()
        (root / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
        (root / "scripts").mkdir()
        (root / "scripts" / "tool.py").write_text("print('x')\n", encoding="utf-8")
        (root / "tests").mkdir()
        (root / "tests" / "test_tool.py").write_text("def test_x(): pass\n", encoding="utf-8")
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "ci.yml").write_text("name: CI\n", encoding="utf-8")
        (root / "harness2").mkdir()
        (root / "harness2" / "hidden.py").write_text("secret\n", encoding="utf-8")
        (root / "work").mkdir()
        (root / "work" / "task.md").write_text("# Task\n", encoding="utf-8")

    def test_build_map_counts_and_skips_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repo(root)
            result = repo_map.build_map(root)
            self.assertEqual(result["files"], 5)
            self.assertEqual(result["languages"]["Markdown"], 2)
            self.assertEqual(result["languages"]["Python"], 2)
            self.assertIn("README.md", result["entry_points"])
            self.assertIn(".github/workflows/ci.yml", result["entry_points"])
            self.assertEqual(result["tests"], 1)
            self.assertFalse(any("harness2" in path for path in result["doc_files"]))
            self.assertFalse(any("work/" in path for path in result["doc_files"]))

    def test_nested_build_and_work_directories_are_included(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            (root / "src" / "build").mkdir(parents=True)
            (root / "src" / "work").mkdir(parents=True)
            (root / "README.md").write_text("# Repo\n", encoding="utf-8")
            (root / "src" / "build" / "x.py").write_text("x\n", encoding="utf-8")
            (root / "src" / "work" / "y.py").write_text("y\n", encoding="utf-8")
            result = repo_map.build_map(root)
            self.assertEqual(result["files"], 3)
            self.assertEqual(result["languages"]["Python"], 2)

    def test_absolute_parent_named_tests_does_not_mark_every_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "tests" / "repo"
            root.mkdir(parents=True)
            self.make_repo(root)
            result = repo_map.build_map(root)
            self.assertEqual(result["tests"], 1)

    def test_symlink_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repo(root)
            target = root / "outside.md"
            target.write_text("# Outside\n", encoding="utf-8")
            (root / "docs" / "link.md").symlink_to(target)
            result = repo_map.build_map(root)
            self.assertFalse(any("link.md" in path for path in result["doc_files"]))

    def test_cli_json_and_missing_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repo(root)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = repo_map.main(["--root", str(root), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["files"], 5)

            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(repo_map.main(["--root", str(root / "missing")]), 2)


if __name__ == "__main__":
    unittest.main()

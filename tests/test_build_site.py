import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_site


def make_root(root: Path) -> None:
    (root / "docs").mkdir()
    (root / "README.md").write_text(
        "# Project\n\nIntro [guide](docs/guide.md) and <script>alert(1)</script>.\n\n"
        "- one\n- two\n  - nested\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```python\nprint('hi')\n```\n",
        encoding="utf-8",
    )
    (root / "docs" / "guide.md").write_text(
        "# Guide\n\nDetails with [back link](../README.md#project).\n\n- item one\n- item two\n",
        encoding="utf-8",
    )


class BuildSiteTests(unittest.TestCase):
    def test_builds_pages_nav_and_search_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            original_root = build_site.ROOT
            original_files = build_site.CORPUS_FILES
            original_dirs = build_site.CORPUS_DIRS
            try:
                build_site.ROOT = root
                build_site.CORPUS_FILES = ("README.md",)
                build_site.CORPUS_DIRS = ("docs",)
                out = root / "site"
                result = build_site.build(out, quiet=True)
            finally:
                build_site.ROOT = original_root
                build_site.CORPUS_FILES = original_files
                build_site.CORPUS_DIRS = original_dirs
            self.assertEqual(result["pages"], 2)
            self.assertTrue((out / "index.html").is_file())
            self.assertTrue((out / "docs" / "guide.html").is_file())
            self.assertTrue((out / "search-index.json").is_file())
            self.assertTrue((out / "style.css").is_file())
            self.assertTrue((out / "search.js").is_file())

            index_page = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("docs/guide.html", index_page)
            self.assertIn("&lt;script&gt;", index_page)
            self.assertNotIn("<script>alert", index_page)
            self.assertIn("<li>one\n</li>", index_page)
            self.assertIn("<li>nested\n</li>", index_page)
            self.assertIn("<table><tbody>", index_page)
            self.assertIn("<pre><code>", index_page)

            guide = (out / "docs" / "guide.html").read_text(encoding="utf-8")
            self.assertIn("../index.html#project", guide)

            payload = json.loads((out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual(len(payload), 2)
            self.assertTrue(any("guide" in entry["url"] for entry in payload))
            self.assertTrue(any(entry["title"] == "Project" for entry in payload))

    def test_refuses_repository_root_output(self) -> None:
        with self.assertRaises(ValueError):
            build_site.build(build_site.ROOT, quiet=True)

    def test_main_reports_error_for_missing_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            code = build_site.main(["--out", str(Path(directory) / "site")])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()

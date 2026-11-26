import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync_reference_docs.py"
SPEC = importlib.util.spec_from_file_location("sync_reference_docs", SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(SYNC)


class ValidateSourcesTests(unittest.TestCase):
    def test_accepts_public_https_sources(self):
        sources = [{"id": "docs-a", "topic": "guides", "url": "https://docs.example.test/"}]
        self.assertEqual(SYNC.validate_sources(sources), sources)

    def test_rejects_non_https_and_credentials(self):
        for url in ("http://docs.example.test", "https://user:pass@docs.example.test"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                SYNC.validate_sources([{"id": "docs-a", "topic": "guides", "url": url}])

    def test_rejects_unsafe_or_duplicate_ids(self):
        for ids in (("../escape",), ("same", "same")):
            sources = [
                {"id": source_id, "topic": "guides", "url": "https://docs.example.test/"}
                for source_id in ids
            ]
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                SYNC.validate_sources(sources)


class TextExtractionTests(unittest.TestCase):
    def test_excludes_executable_and_style_content(self):
        parser = SYNC.TextExtractor()
        parser.feed("<p>Useful <b>text</b></p><script>alert(1)</script><style>.x{}</style>")
        extracted = "".join(parser.parts)
        self.assertIn("Useful", extracted)
        self.assertNotIn("alert", extracted)
        self.assertNotIn(".x", extracted)

    def test_snapshot_stores_only_fingerprint_metadata(self):
        source = {"id": "docs-a", "topic": "guides", "url": "https://docs.example.test/"}
        output = SYNC.render(source, "Reference text").decode("utf-8")
        self.assertIn("source_id=docs-a", output)
        self.assertIn("normalized_text_sha256=", output)
        self.assertNotIn("Reference text", output)
        self.assertNotIn(source["url"], output)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.output_dir = root / "generated"
        self.output_dir.mkdir()
        self.sources_file = root / "sources.json"
        self.sources = [
            {"id": "docs-a", "topic": "guides", "url": "https://a.example.test/"},
            {"id": "docs-b", "topic": "guides", "url": "https://b.example.test/"},
        ]
        self.sources_file.write_text(json.dumps(self.sources), encoding="utf-8")
        SYNC.SOURCES_FILE = self.sources_file
        SYNC.OUTPUT_DIR = self.output_dir

    def test_keeps_previous_copy_when_one_source_fails(self):
        previous = (
            b"source_id=docs-b\n"
            b"topic=guides\n"
            b"normalized_text_sha256=old\n"
            b"normalized_text_characters=5\n"
        )
        (self.output_dir / "docs-b.txt").write_bytes(previous)
        (self.output_dir / "removed.txt").write_bytes(b"stale")
        errors = io.StringIO()
        with patch.object(SYNC, "fetch_text", side_effect=["new source", RuntimeError("offline")]):
            with contextlib.redirect_stderr(errors):
                SYNC.sync()
        self.assertIn("docs-b: offline", errors.getvalue())
        self.assertTrue((self.output_dir / "docs-a.txt").exists())
        self.assertEqual((self.output_dir / "docs-b.txt").read_bytes(), previous)
        self.assertFalse((self.output_dir / "removed.txt").exists())

    def test_all_failures_leave_existing_files_untouched(self):
        previous = (
            b"source_id=docs-a\n"
            b"topic=guides\n"
            b"normalized_text_sha256=old\n"
            b"normalized_text_characters=5\n"
        )
        existing = self.output_dir / "docs-a.txt"
        existing.write_bytes(previous)
        with patch.object(SYNC, "fetch_text", side_effect=RuntimeError("offline")):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(RuntimeError):
                SYNC.sync()
        self.assertEqual(existing.read_bytes(), previous)
        self.assertFalse((self.output_dir / "docs-b.txt").exists())

    def test_migrates_legacy_copied_content_even_when_fetch_fails(self):
        legacy = self.output_dir / "docs-a.txt"
        legacy.write_text("Full third-party documentation", encoding="utf-8")
        with patch.object(SYNC, "fetch_text", side_effect=RuntimeError("offline")):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(RuntimeError):
                SYNC.sync()
        migrated = legacy.read_text(encoding="utf-8")
        self.assertIn("state=awaiting_fingerprint_refresh", migrated)
        self.assertNotIn("Full third-party documentation", migrated)


if __name__ == "__main__":
    unittest.main()

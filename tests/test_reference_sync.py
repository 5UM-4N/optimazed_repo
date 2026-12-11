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
assert SPEC is not None
assert SPEC.loader is not None
SYNC = importlib.util.module_from_spec(SPEC)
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


class RedirectTests(unittest.TestCase):
    def test_rejects_redirect_to_other_scheme_host_or_port(self):
        handler = SYNC.SafeRedirectHandler()
        request = SYNC.urllib.request.Request("https://docs.example.test/a")
        for target in (
            "http://docs.example.test/b",
            "https://127.0.0.1/b",
            "https://docs.example.test:8443/b",
            "https://user:pass@docs.example.test/b",
        ):
            with self.subTest(target=target), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "Found", {}, target)

    def test_allows_same_host_and_port(self):
        handler = SYNC.SafeRedirectHandler()
        request = SYNC.urllib.request.Request("https://docs.example.test/a")
        result = handler.redirect_request(
            request, None, 302, "Found", {}, "https://docs.example.test/b"
        )
        self.assertIsNotNone(result)


class PublicHostTests(unittest.TestCase):
    def test_accepts_public_address(self):
        info = [(2, 1, 6, "", ("93.184.216.34", 443))]
        with patch.object(SYNC.socket, "getaddrinfo", return_value=info):
            SYNC.ensure_public_host({"id": "docs-a", "url": "https://docs.example.test/"})

    def test_rejects_non_public_addresses(self):
        for address in ("127.0.0.1", "10.0.0.1", "169.254.169.254", "::1", "fe80::1"):
            info = [(2, 1, 6, "", (address, 443))]
            with self.subTest(address=address), patch.object(
                SYNC.socket, "getaddrinfo", return_value=info
            ):
                with self.assertRaises(ValueError):
                    SYNC.ensure_public_host({"id": "docs-a", "url": "https://docs.example.test/"})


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
        SYNC.PATH_ROOT = root  # type: ignore[attr-defined]
        self.output_dir = root / "generated"
        self.output_dir.mkdir()
        self.sources_file = root / "sources.json"
        self.sources = [
            {"id": "docs-a", "topic": "guides", "url": "https://a.example.test/"},
            {"id": "docs-b", "topic": "guides", "url": "https://b.example.test/"},
        ]
        self.sources_file.write_text(json.dumps(self.sources), encoding="utf-8")
        SYNC.SOURCES_FILE = self.sources_file  # type: ignore[attr-defined]
        SYNC.OUTPUT_DIR = self.output_dir  # type: ignore[attr-defined]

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

    def test_does_not_follow_symlinked_generated_file(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("safe", encoding="utf-8")
        target = self.output_dir / "docs-a.txt"
        target.symlink_to(outside)
        with patch.object(SYNC, "fetch_text", return_value="new source"):
            SYNC.sync()
        self.assertEqual(outside.read_text(encoding="utf-8"), "safe")
        self.assertFalse(target.is_symlink())
        self.assertTrue(target.is_file())

    def test_refuses_symlinked_generated_directory(self):
        real = Path(self.temp.name) / "real"
        real.mkdir()
        link = Path(self.temp.name) / "link"
        link.symlink_to(real, target_is_directory=True)
        SYNC.OUTPUT_DIR = link  # type: ignore[attr-defined]
        with self.assertRaises(RuntimeError):
            SYNC.sync()

    def test_refuses_symlinked_sources_file(self):
        link = Path(self.temp.name) / "sources-link.json"
        link.symlink_to(self.sources_file)
        SYNC.SOURCES_FILE = link  # type: ignore[attr-defined]
        with self.assertRaises(RuntimeError):
            SYNC.sync()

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

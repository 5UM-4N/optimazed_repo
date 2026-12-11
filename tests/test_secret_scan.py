from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import secret_scan  # noqa: E402


def fake_github_token() -> str:
    return "gh" + "p_" + "a" * 36


def fake_private_key() -> str:
    return "-----BEGIN " + "RSA PRIVATE KEY-----"


class ScanTextTests(unittest.TestCase):
    def test_detects_github_token(self) -> None:
        findings = secret_scan.scan_text("config.py", f"token = '{fake_github_token()}'\n")
        self.assertEqual([finding["rule"] for finding in findings], ["github-token"])

    def test_detects_private_key_header(self) -> None:
        findings = secret_scan.scan_text("key.pem", fake_private_key() + "\n")
        self.assertEqual([finding["rule"] for finding in findings], ["private-key"])

    def test_detects_anthropic_key(self) -> None:
        key = "sk-" + "ant-" + "b" * 24
        findings = secret_scan.scan_text("notes.md", key + "\n")
        self.assertEqual([finding["rule"] for finding in findings], ["anthropic-key"])

    def test_ignores_short_and_placeholder_values(self) -> None:
        text = "api_key = '<your-key-here>'\nsk-short\nBEGIN PRIVATE KEY\n"
        self.assertEqual(secret_scan.scan_text("doc.md", text), [])

    def test_reports_line_and_column(self) -> None:
        findings = secret_scan.scan_text("a.txt", "first\n" + fake_github_token() + "\n")
        self.assertEqual(findings[0]["line"], 2)
        self.assertEqual(findings[0]["column"], 1)


class ScanPathsTests(unittest.TestCase):
    def test_scans_directory_and_skips_binary_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "leak.txt").write_text(fake_github_token() + "\n", encoding="utf-8")
            (root / "image.png").write_bytes(fake_github_token().encode())
            files = secret_scan.walk_files(root)
            findings = secret_scan.scan_paths(files, root)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["path"], "leak.txt")


class MainTests(unittest.TestCase):
    def test_clean_file_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ok.py"
            path.write_text("print('hello')\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path)])
            self.assertEqual(code, 0)
            self.assertIn("Secret scan passed", stream.getvalue())

    def test_leak_exits_one_without_echoing_value(self) -> None:
        token = fake_github_token()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "leak.txt"
            path.write_text(token + "\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path)])
            self.assertEqual(code, 1)
            self.assertNotIn(token, stream.getvalue())

    def test_json_output_shape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "leak.txt"
            path.write_text(fake_github_token() + "\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path), "--json"])
            self.assertEqual(code, 1)
            payload = json.loads(stream.getvalue())
            self.assertEqual(payload["findings"][0]["rule"], "github-token")


if __name__ == "__main__":
    unittest.main()

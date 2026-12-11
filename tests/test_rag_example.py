from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "rag-offline"))

import rag  # noqa: E402


class CorpusTests(unittest.TestCase):
    def test_bundled_corpus_is_synthetic_and_loads(self) -> None:
        chunks = rag.load_chunks()
        sources = {chunk.source for chunk in chunks}
        self.assertEqual(
            sources,
            {"access-policy.md", "architecture.md", "faq.md", "limits.md", "runbook.md"},
        )
        self.assertGreaterEqual(len(chunks), 8)
        for chunk in chunks:
            self.assertTrue(chunk.section)
            self.assertTrue(chunk.body)
            self.assertNotIn("http://", chunk.text)
            self.assertNotIn("https://", chunk.text)

    def test_tokenize_drops_stopwords_and_normalizes_endings(self) -> None:
        self.assertEqual(rag.tokenize("Какой запроса к индексу?"), ["запрос", "индекс"])

    def test_frontmatter_marks_restricted_documents_and_links(self) -> None:
        restricted = [chunk for chunk in rag.load_chunks() if chunk.source == "access-policy.md"]
        self.assertTrue(restricted)
        self.assertTrue(all(chunk.access == "internal" for chunk in restricted))
        limits = [chunk for chunk in rag.load_chunks() if chunk.source == "limits.md"]
        self.assertTrue(all(chunk.access == "public" for chunk in limits))
        self.assertTrue(all(chunk.related == ("runbook.md",) for chunk in limits))

    def test_invalid_access_value_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "note.md"
            path.write_text("---\naccess: secret\n---\n# Note\n\nText long enough for a chunk.\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                rag.load_chunks(Path(directory))

    def test_missing_data_directory_raises(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "absent"
            with self.assertRaises(FileNotFoundError):
                rag.load_chunks(missing)

    def test_empty_data_directory_raises(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                rag.load_chunks(Path(directory))


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = rag.Index(rag.load_chunks())

    def test_timeout_question_prefers_limits_document(self) -> None:
        results = self.index.search("Какой таймаут у запроса к векторному индексу?")
        self.assertTrue(results)
        self.assertEqual(results[0].chunk.source, "limits.md")
        self.assertEqual(results[0].chunk.section, "Таймауты")
        self.assertGreaterEqual(results[0].score, rag.MIN_SCORE)

    def test_runbook_question_prefers_runbook_document(self) -> None:
        results = self.index.search("Что делать при деградации индекса?")
        self.assertEqual(results[0].chunk.source, "runbook.md")

    def test_search_is_deterministic(self) -> None:
        first = self.index.search("персональные данные")
        second = self.index.search("персональные данные")
        self.assertEqual(
            [(item.chunk.source, item.chunk.section, item.score) for item in first],
            [(item.chunk.source, item.chunk.section, item.score) for item in second],
        )

    def test_unknown_question_has_no_answer(self) -> None:
        answer = rag.answer_question(self.index, "Сколько стоит лицензия?")
        self.assertIsNone(answer.text)
        self.assertEqual(answer.citations, [])

    def test_hybrid_components_both_return_candidates(self) -> None:
        query = "Какой таймаут у запроса к векторному индексу?"
        self.assertTrue(self.index.lexical_search(query))
        self.assertTrue(self.index.vector_search(query))
        self.assertEqual(self.index.search(query)[0].chunk.source, "limits.md")

    def test_results_are_ordered_by_final_score(self) -> None:
        results = self.index.search("Что делать при деградации индекса?")
        scores = [result.score for result in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_public_role_filters_internal_document(self) -> None:
        internal = self.index.search("Какой код доступа у закрытого контура?", role="internal")
        public = self.index.search("Какой код доступа у закрытого контура?", role="public")
        self.assertEqual(internal[0].chunk.source, "access-policy.md")
        self.assertNotIn("access-policy.md", [result.chunk.source for result in public])
        self.assertTrue(all(result.chunk.access == "public" for result in public))
        self.assertNotIn("42", rag.answer_question(
            self.index,
            "Какой код доступа у закрытого контура?",
            role="public",
        ).text or "")

    def test_unknown_role_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.index.search("таймаут", role="admin")

    def test_graph_expansion_adds_linked_document(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "alpha.md").write_text(
                "---\nrelated: beta.md\n---\n# Alpha\n\n## Кварц\n\n"
                "Кварцевый резонатор используется в синтетическом примере.\n",
                encoding="utf-8",
            )
            (root / "beta.md").write_text(
                "# Beta\n\n## Фон\n\nЭтот раздел не содержит искомого слова.\n",
                encoding="utf-8",
            )
            index = rag.Index(rag.load_chunks(root))
            results = index.search("кварцевый резонатор", top_k=2)
            self.assertEqual(results[0].chunk.source, "alpha.md")
            self.assertIn("beta.md", [result.chunk.source for result in results])

    def test_char_ngrams_are_stable(self) -> None:
        self.assertEqual(rag.char_ngrams("abc"), rag.char_ngrams("abc"))
        self.assertEqual(len(rag.char_ngrams("abc")), 3)


class CliTests(unittest.TestCase):
    def test_answer_has_citation_and_exit_zero(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = rag.main(["Какой таймаут у запроса к векторному индексу?"])
        self.assertEqual(code, 0)
        output = stream.getvalue()
        self.assertIn("limits.md — Таймауты", output)
        self.assertNotIn("# Ограничения", output)

    def test_json_mode_is_machine_readable(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = rag.main(["--json", "Что делать при деградации индекса?"])
        self.assertEqual(code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload["question"], "Что делать при деградации индекса?")
        self.assertTrue(payload["answer"])
        self.assertEqual(payload["citations"][0], "runbook.md — Деградация индекса")
        self.assertEqual(payload["results"][0]["source"], "runbook.md")

    def test_no_match_exits_one(self) -> None:
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = rag.main(["Сколько стоит лицензия?"])
        self.assertEqual(code, 1)
        self.assertIn("Ответ не найден", stream.getvalue())

    def test_invalid_top_k_exits_two(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = rag.main(["--top-k", "0", "вопрос"])
        self.assertEqual(code, 2)
        self.assertIn("--top-k", stderr.getvalue())

    def test_missing_custom_data_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = rag.main(["--data", str(Path(directory) / "absent"), "вопрос"])
            self.assertEqual(code, 2)
            self.assertIn("data directory not found", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

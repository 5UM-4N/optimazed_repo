import contextlib
import importlib.util
import io
import json
import os
import platform
import shutil
import sys
import tempfile
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAG_DIR = ROOT / "examples" / "rag-real"
sys.path.insert(0, str(RAG_DIR))

import corpus as real_corpus
import embedders as real_embedders
import store as real_store

SPEC = importlib.util.spec_from_file_location("rag_real_cli", RAG_DIR / "rag.py")
assert SPEC is not None
assert SPEC.loader is not None
rag = importlib.util.module_from_spec(SPEC)
sys.modules["rag_real_cli"] = rag
SPEC.loader.exec_module(rag)


class FakeEmbedder:
    """Deterministic char-histogram embedder for tests."""

    name = "fake"

    def __init__(self, dimension: int = 16) -> None:
        self.dimension = dimension

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * self.dimension
            for char in text.lower():
                vector[ord(char) % self.dimension] += 1.0
            norm = sum(value * value for value in vector) ** 0.5
            vectors.append([value / norm for value in vector] if norm else vector)
        return vectors


def write_corpus(directory: Path) -> Path:
    root = directory / "corpus"
    root.mkdir()
    (root / "alpha.md").write_text(
        "# Метрики и оценка\n\n"
        "## Выбор метрик\n\n"
        "Метрики precision и recall используют для классификации. "
        "Сравнивайте baseline и hybrid retrieval.\n\n"
        "## Наблюдаемость\n\n"
        "Сигналы, traces и spans описывают работу модели.\n",
        encoding="utf-8",
    )
    (root / "beta.md").write_text(
        "# Данные\n\n"
        "## Минимизация\n\n"
        "Минимизация персональных данных и разделение train и test.\n\n"
        "## Воспроизводимость\n\n"
        "Храните версию набора, источника и преобразований.\n",
        encoding="utf-8",
    )
    return root


def record(chunk_id: str, source: str, text: str, vector: list[float], entities=None) -> dict:
    return {
        "chunk_id": chunk_id,
        "source": source,
        "section": source,
        "ordinal": 0,
        "text": text,
        "vector": vector,
        "entities": entities or [],
    }


class CorpusTests(unittest.TestCase):
    def test_chunks_keep_heading_path_and_unique_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            chunks = real_corpus.load_chunks(root)
            sections = {chunk.section for chunk in chunks}
            self.assertTrue(any("Метрики и оценка" in section for section in sections))
            self.assertTrue(any("Выбор метрик" in section for section in sections))
            self.assertEqual(len({chunk.id for chunk in chunks}), len(chunks))
            self.assertTrue(any(chunk.entities for chunk in chunks))

    def test_entities_cover_code_acronyms_and_phrases(self):
        chunk = real_corpus.Chunk("id", "doc.md", "Раздел", 0, "Запустите `sdlc.py` и GPT-4 через Model Context Protocol.")
        entities = real_corpus.extract_entities(chunk)
        joined = " ".join(entities)
        self.assertIn("sdlc.py", joined)
        self.assertIn("GPT-4", joined)
        self.assertIn("Model Context Protocol", joined)

    def test_frequent_terms_require_repetition(self):
        chunks = [
            real_corpus.Chunk(str(index), "doc.md", "Раздел", index, "наблюдаемость и метрики")
            for index in range(5)
        ]
        terms = real_corpus.corpus_terms(chunks)
        self.assertIn("наблюдаемость", terms)
        self.assertNotIn("редкое", terms)

    def test_missing_corpus_is_rejected(self):
        with self.assertRaises(ValueError):
            real_corpus.load_chunks(Path("/definitely/missing/corpus"))


class StoreTests(unittest.TestCase):
    def test_vectors_survive_reopen_and_stats(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.sqlite3"
            with real_store.VectorStore(path) as store:
                store.set_meta({"dimension": "2", "embedder": "test"})
                store.add_chunks(
                    [
                        record("a", "a.md", "alpha beta", [1.0, 0.0], ["alpha", "beta"]),
                        record("b", "b.md", "beta gamma", [0.0, 1.0], ["beta", "gamma"]),
                    ]
                )
                self.assertEqual(store.stats()["chunks"], 2)
            with real_store.VectorStore(path, create=False) as reopened:
                self.assertEqual(reopened.meta()["embedder"], "test")
                self.assertEqual(reopened.chunk_count(), 2)
                self.assertEqual(reopened.stats()["entities"], 3)
                self.assertEqual(reopened.stats()["relations"], 2)

    def test_vector_search_orders_by_cosine(self):
        with tempfile.TemporaryDirectory() as directory:
            with real_store.VectorStore(Path(directory) / "index.sqlite3") as store:
                store.set_meta({"dimension": "2"})
                store.add_chunks(
                    [
                        record("near", "near.md", "near", [1.0, 0.0]),
                        record("diagonal", "diagonal.md", "diagonal", [0.7, 0.7]),
                        record("far", "far.md", "far", [0.0, 1.0]),
                    ]
                )
                results = store.search_vector([1.0, 0.0], top_k=2)
                self.assertEqual([item["chunk_id"] for item in results], ["near", "diagonal"])

    def test_lexical_search_normalizes_russian_endings(self):
        with tempfile.TemporaryDirectory() as directory:
            with real_store.VectorStore(Path(directory) / "index.sqlite3") as store:
                store.set_meta({"dimension": "2"})
                store.add_chunks(
                    [
                        record("metrics", "metrics.md", "метрики качества", [1.0, 0.0]),
                        record("data", "data.md", "персональные данные", [0.0, 1.0]),
                    ]
                )
                results = store.search_lexical("метрика", top_k=1)
                self.assertEqual(results[0]["chunk_id"], "metrics")

    def test_hybrid_uses_both_channels(self):
        with tempfile.TemporaryDirectory() as directory:
            with real_store.VectorStore(Path(directory) / "index.sqlite3") as store:
                store.set_meta({"dimension": "2"})
                store.add_chunks(
                    [
                        record("vector", "vector.md", "совсем другой текст", [1.0, 0.0]),
                        record("lexical", "lexical.md", "метрики качества", [0.0, 1.0]),
                    ]
                )
                results = store.search_hybrid([1.0, 0.0], "метрики", top_k=2)
                self.assertEqual({item["chunk_id"] for item in results}, {"vector", "lexical"})

    def test_graph_expands_shared_entities(self):
        with tempfile.TemporaryDirectory() as directory:
            with real_store.VectorStore(Path(directory) / "index.sqlite3") as store:
                store.set_meta({"dimension": "2"})
                store.add_chunks(
                    [
                        record("a", "a.md", "alpha", [1.0, 0.0], ["alpha", "beta"]),
                        record("b", "b.md", "gamma", [0.0, 1.0], ["beta", "gamma"]),
                    ]
                )
                self.assertIn("beta", store.match_entities("Что такое beta?"))
                self.assertIn("gamma", store.graph_neighbours(["beta"]))
                self.assertIn("b", [chunk_id for chunk_id, _ in store.chunks_for_entities(["gamma"])])

    def test_dimension_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with real_store.VectorStore(Path(directory) / "index.sqlite3") as store:
                store.set_meta({"dimension": "2"})
                with self.assertRaises(ValueError):
                    store.add_chunks([record("a", "a.md", "alpha", [1.0])])
                with self.assertRaises(ValueError):
                    store.search_vector([1.0])


class PipelineTests(unittest.TestCase):
    def test_build_index_retrieves_and_evaluates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            stats = rag.build_index(root, db, FakeEmbedder(), batch_size=2)
            self.assertEqual(stats["meta"]["embedder"], "fake")
            self.assertGreater(stats["chunks"], 2)
            with real_store.VectorStore(db, create=False) as store:
                results = rag.search(store, FakeEmbedder(), "метрики качества", mode="hybrid", top_k=3)
                self.assertTrue(results)
                self.assertTrue(all(set(item) >= {"chunk_id", "source", "score"} for item in results))
                questions = [
                    {"id": "metrics", "question": "метрики качества", "expected_sources": ["alpha.md"]},
                ]
                report = rag.evaluate(store, FakeEmbedder(), questions, ("hybrid",), 3)
            self.assertEqual(report["modes"]["hybrid"]["hit_at_k"], 1.0)
            self.assertEqual(report["questions"], 1)

    def test_eval_reports_misses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            rag.build_index(root, db, FakeEmbedder())
            with real_store.VectorStore(db, create=False) as store:
                questions = [
                    {"id": "impossible", "question": "квантовая хромодинамика", "expected_sources": ["missing.md"]},
                ]
                report = rag.evaluate(store, FakeEmbedder(), questions, ("hybrid",), 3)
            self.assertEqual(report["modes"]["hybrid"]["misses"], ["impossible"])


class CliTests(unittest.TestCase):
    def test_index_and_query_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            with unittest.mock.patch.object(rag, "get_embedder", return_value=FakeEmbedder()):
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                    code = rag.main(["index", "--corpus", str(root), "--db", str(db), "--json"])
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(stdout.getvalue())["meta"]["embedder"], "fake")

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                    code = rag.main(["query", "метрики", "--db", str(db), "--json"])
                self.assertEqual(code, 0)
                payload = json.loads(stdout.getvalue())
                self.assertTrue(payload)
                self.assertIn("source", payload[0])

    def test_query_without_results_returns_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            rag.build_index(root, db, FakeEmbedder())
            with unittest.mock.patch.object(rag, "get_embedder", return_value=FakeEmbedder()):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    code = rag.main(["query", "квантовая хромодинамика", "--db", str(db), "--mode", "lexical"])
            self.assertEqual(code, 1)

    def test_eval_strict_passes_when_all_modes_hit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            rag.build_index(root, db, FakeEmbedder())
            questions = Path(directory) / "questions.json"
            questions.write_text(
                json.dumps([{"id": "q", "question": "метрики", "expected_sources": ["alpha.md"]}]),
                encoding="utf-8",
            )
            with unittest.mock.patch.object(rag, "get_embedder", return_value=FakeEmbedder()):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    strict = rag.main(
                        [
                            "eval",
                            "--db",
                            str(db),
                            "--questions",
                            str(questions),
                            "--modes",
                            "lexical,hybrid",
                            "--strict",
                        ]
                    )
            self.assertEqual(strict, 0)

    def test_missing_index_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            with unittest.mock.patch.object(rag, "get_embedder", return_value=FakeEmbedder()):
                with contextlib.redirect_stderr(io.StringIO()):
                    code = rag.main(["stats", "--db", str(Path(directory) / "missing.sqlite3")])
            self.assertEqual(code, 1)

    def test_index_refuses_existing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            root = write_corpus(Path(directory))
            db = Path(directory) / "index.sqlite3"
            rag.build_index(root, db, FakeEmbedder())
            with self.assertRaises(ValueError):
                rag.build_index(root, db, FakeEmbedder())


class ProviderTests(unittest.TestCase):
    def test_remote_embedder_requires_environment(self):
        with unittest.mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(real_embedders.EmbedderUnavailable):
                real_embedders.RemoteEmbedder()

    def test_remote_embedder_rejects_plain_http(self):
        with unittest.mock.patch.dict(
            os.environ,
            {
                "RAG_EMBEDDING_BASE_URL": "http://example.com/v1",
                "RAG_EMBEDDING_MODEL": "model",
                "RAG_EMBEDDING_API_KEY": "key",
            },
            clear=True,
        ), self.assertRaises(real_embedders.EmbedderUnavailable):
            real_embedders.RemoteEmbedder()

    def test_apple_embedder_rejects_non_macos(self):
        with unittest.mock.patch.object(real_embedders.sys, "platform", "linux"):
            with self.assertRaises(real_embedders.EmbedderUnavailable):
                real_embedders.AppleContextualEmbedder()

    @unittest.skipUnless(
        sys.platform == "darwin" and platform.machine() == "arm64" and shutil.which("swift"),
        "requires macOS arm64 with Swift",
    )
    def test_swift_helper_returns_normalized_vectors(self):
        embedder = real_embedders.AppleContextualEmbedder()
        vectors = embedder.embed(["Проверка входа", "Retrieval augmented generation"])
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), len(vectors[1]))
        for vector in vectors:
            norm = sum(value * value for value in vector) ** 0.5
            self.assertAlmostEqual(norm, 1.0, places=5)


if __name__ == "__main__":
    unittest.main()

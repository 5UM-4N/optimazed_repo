"""SQLite-backed vector store with exact search and an entity graph.

This is a durable index, not an in-memory toy: vectors and graph edges are
stored in SQLite and survive process restarts. Search is exact cosine
similarity over all chunks; production systems need an ANN index such as
sqlite-vec, pgvector, or a dedicated vector database.
"""

from __future__ import annotations

import heapq
import math
import re
import sqlite3
import struct
from collections import Counter, defaultdict
from pathlib import Path
from typing import Self

TOKEN = re.compile(r"[0-9a-zа-яё]+")
RRF_K = 60
BM25_K1 = 1.5
BM25_B = 0.75
VECTOR_WEIGHT = 0.2
LEXICAL_WEIGHT = 1.0
GRAPH_BOOST = 0.05
STEM_LENGTH = 5


def stem(token: str) -> str:
    """Crude prefix normalization, not full morphological analysis.

    Russian inflection changes word endings; truncating to a common prefix
    keeps ``метрики``/``метрик`` together. It can merge unrelated words,
    which is why the eval reports lexical and hybrid results separately.
    """
    return token[:STEM_LENGTH] if len(token) > STEM_LENGTH else token


def pack_vector(vector: list[float]) -> bytes:
    return struct.pack(f"<{len(vector)}f", *vector)


def unpack_vector(blob: bytes) -> list[float]:
    return list(struct.unpack(f"<{len(blob) // 4}f", blob))


class VectorStore:
    def __init__(self, path: Path, create: bool = True) -> None:
        self.path = path
        if not create and not path.exists():
            raise ValueError(f"index not found: {path}")
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        if create:
            self._create_schema()
        self._tokens: dict[str, list[str]] | None = None

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _create_schema(self) -> None:
        self.connection.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                section TEXT NOT NULL,
                ordinal INTEGER NOT NULL,
                text TEXT NOT NULL,
                vector BLOB NOT NULL
            );
            CREATE INDEX IF NOT EXISTS chunks_source ON chunks(source);
            CREATE TABLE IF NOT EXISTS entities (
                name TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS mentions (
                entity TEXT NOT NULL REFERENCES entities(name) ON DELETE CASCADE,
                chunk_id TEXT NOT NULL REFERENCES chunks(chunk_id) ON DELETE CASCADE,
                weight INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (entity, chunk_id)
            );
            CREATE INDEX IF NOT EXISTS mentions_chunk ON mentions(chunk_id);
            CREATE TABLE IF NOT EXISTS relations (
                src TEXT NOT NULL REFERENCES entities(name) ON DELETE CASCADE,
                dst TEXT NOT NULL REFERENCES entities(name) ON DELETE CASCADE,
                weight INTEGER NOT NULL,
                PRIMARY KEY (src, dst)
            );
            CREATE INDEX IF NOT EXISTS relations_src ON relations(src);
            """
        )
        self.connection.commit()

    def set_meta(self, values: dict[str, str]) -> None:
        with self.connection:
            self.connection.executemany(
                "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", values.items()
            )

    def meta(self) -> dict[str, str]:
        rows = self.connection.execute("SELECT key, value FROM meta").fetchall()
        return {row["key"]: row["value"] for row in rows}

    def dimension(self) -> int | None:
        value = self.meta().get("dimension")
        return int(value) if value else None

    def add_chunks(self, records: list[dict]) -> None:
        if not records:
            return
        dimension = self.dimension()
        rows = []
        for record in records:
            vector = record["vector"]
            if dimension is None:
                dimension = len(vector)
            if len(vector) != dimension:
                raise ValueError("vector dimension does not match the index")
            rows.append(
                (
                    record["chunk_id"],
                    record["source"],
                    record["section"],
                    record["ordinal"],
                    record["text"],
                    pack_vector(vector),
                )
            )
        with self.connection:
            self.connection.executemany(
                "INSERT OR REPLACE INTO chunks(chunk_id, source, section, ordinal, text, vector)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
            for record in records:
                for entity in record.get("entities", []):
                    name = entity.strip().casefold()
                    if not name:
                        continue
                    self.connection.execute("INSERT OR IGNORE INTO entities(name) VALUES (?)", (name,))
                    self.connection.execute(
                        "INSERT INTO mentions(entity, chunk_id, weight) VALUES (?, ?, 1)"
                        " ON CONFLICT(entity, chunk_id) DO UPDATE SET weight = weight + 1",
                        (name, record["chunk_id"]),
                    )
        self._tokens = None
        self._rebuild_relations()

    def _rebuild_relations(self) -> None:
        mentioned: dict[str, list[str]] = defaultdict(list)
        for row in self.connection.execute("SELECT entity, chunk_id FROM mentions"):
            mentioned[row["chunk_id"]].append(row["entity"])
        weights: Counter[tuple[str, str]] = Counter()
        for entities in mentioned.values():
            unique = sorted(set(entities))
            for index, left in enumerate(unique):
                for right in unique[index + 1 :]:
                    weights[(left, right)] += 1
        with self.connection:
            self.connection.execute("DELETE FROM relations")
            self.connection.executemany(
                "INSERT INTO relations(src, dst, weight) VALUES (?, ?, ?)",
                ((left, right, weight) for (left, right), weight in weights.items()),
            )

    def chunk_count(self) -> int:
        row = self.connection.execute("SELECT COUNT(*) AS total FROM chunks").fetchone()
        return int(row["total"])

    def all_chunks(self) -> list[sqlite3.Row]:
        return list(
            self.connection.execute(
                "SELECT chunk_id, source, section, ordinal, text, vector FROM chunks"
                " ORDER BY source, ordinal"
            )
        )

    def search_vector(self, vector: list[float], top_k: int = 5) -> list[dict]:
        dimension = self.dimension()
        if dimension is not None and len(vector) != dimension:
            raise ValueError(f"query vector has {len(vector)} dimensions, index expects {dimension}")
        scored = []
        for row in self.all_chunks():
            candidate = unpack_vector(row["vector"])
            if len(candidate) != len(vector):
                continue
            score = sum(left * right for left, right in zip(vector, candidate))
            scored.append((score, row))
        ranked = heapq.nlargest(top_k, scored, key=lambda item: item[0])
        return [self._result(row, score) for score, row in ranked]

    def _tokens_by_chunk(self) -> dict[str, list[str]]:
        if self._tokens is None:
            self._tokens = {
                row["chunk_id"]: [
                    stem(token) for token in TOKEN.findall(f"{row['section']}\n{row['text']}".lower())
                ]
                for row in self.all_chunks()
            }
        return self._tokens

    def search_lexical(self, query: str, top_k: int = 5) -> list[dict]:
        tokens = [stem(token) for token in TOKEN.findall(query.lower())]
        if not tokens:
            return []
        documents = self._tokens_by_chunk()
        if not documents:
            return []
        average_length = sum(len(words) for words in documents.values()) / len(documents)
        document_frequency: Counter[str] = Counter()
        for words in documents.values():
            document_frequency.update(set(words))
        scores: dict[str, float] = {}
        for chunk_id, words in documents.items():
            length = len(words)
            frequencies = Counter(words)
            score = 0.0
            for token in set(tokens):
                frequency = frequencies.get(token, 0)
                if not frequency:
                    continue
                inverse = math.log(1 + (len(documents) - document_frequency[token] + 0.5) / (document_frequency[token] + 0.5))
                denominator = frequency + BM25_K1 * (1 - BM25_B + BM25_B * length / average_length)
                score += inverse * frequency * (BM25_K1 + 1) / denominator
            if score > 0:
                scores[chunk_id] = score
        by_id = {row["chunk_id"]: row for row in self.all_chunks()}
        top = heapq.nlargest(top_k, scores.items(), key=lambda item: item[1])
        return [self._result(by_id[chunk_id], score) for chunk_id, score in top]

    @staticmethod
    def _normalized(results: list[dict]) -> dict[str, float]:
        if not results:
            return {}
        scores = {result["chunk_id"]: result["score"] for result in results}
        low, high = min(scores.values()), max(scores.values())
        if high == low:
            return {chunk_id: 1.0 for chunk_id in scores}
        return {chunk_id: (score - low) / (high - low) for chunk_id, score in scores.items()}

    def search_hybrid(self, vector: list[float], query: str, top_k: int = 5) -> list[dict]:
        """Weighted fusion of normalized cosine and BM25 scores.

        Lexical weight is higher because exact identifiers and Russian word
        forms dominate this corpus; the vector channel still contributes on
        paraphrases. The eval reports each channel separately.
        """
        candidate_count = max(top_k * 6, 30)
        vector_results = self.search_vector(vector, top_k=candidate_count)
        lexical_results = self.search_lexical(query, top_k=candidate_count)
        vector_scores = self._normalized(vector_results)
        lexical_scores = self._normalized(lexical_results)
        by_id = {result["chunk_id"]: result for result in vector_results + lexical_results}
        fused = {
            chunk_id: VECTOR_WEIGHT * vector_scores.get(chunk_id, 0.0)
            + LEXICAL_WEIGHT * lexical_scores.get(chunk_id, 0.0)
            for chunk_id in set(vector_scores) | set(lexical_scores)
        }
        ranked = sorted(fused.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [dict(by_id[chunk_id], score=score) for chunk_id, score in ranked]

    def match_entities(self, text: str) -> list[str]:
        matches = []
        for row in self.connection.execute("SELECT name FROM entities"):
            name = row["name"]
            pattern = rf"(?<![\w-]){re.escape(name)}(?![\w-])"
            if re.search(pattern, text, re.IGNORECASE):
                matches.append(name)
        return matches

    def graph_neighbours(self, names: list[str], limit: int = 10) -> list[str]:
        if not names:
            return []
        placeholders = ",".join("?" for _ in names)
        rows = self.connection.execute(
            f"SELECT dst AS name, weight FROM relations WHERE src IN ({placeholders})"
            f" UNION ALL SELECT src AS name, weight FROM relations WHERE dst IN ({placeholders})",
            (*names, *names),
        ).fetchall()
        weights: Counter[str] = Counter()
        for row in rows:
            weights[row["name"]] += int(row["weight"])
        return [name for name, _ in weights.most_common(limit) if name not in names]

    def chunks_for_entities(self, names: list[str], limit: int = 20) -> list[tuple[str, int]]:
        if not names:
            return []
        placeholders = ",".join("?" for _ in names)
        rows = self.connection.execute(
            f"SELECT chunk_id, SUM(weight) AS weight FROM mentions"
            f" WHERE entity IN ({placeholders}) GROUP BY chunk_id"
            f" ORDER BY weight DESC LIMIT ?",
            (*names, limit),
        ).fetchall()
        return [(row["chunk_id"], int(row["weight"])) for row in rows]

    def search_graph(self, vector: list[float], query: str, top_k: int = 5) -> list[dict]:
        """Hybrid retrieval plus a small boost for chunks linked to query entities.

        The boost is deliberately small: entity extraction is rule-based, and
        graph expansion should reorder near-ties rather than override lexical
        or vector evidence.
        """
        base = self.search_hybrid(vector, query, top_k=max(top_k * 4, 20))
        fused: dict[str, dict] = {
            result["chunk_id"]: dict(result, score=result["score"]) for result in base
        }
        query_entities = self.match_entities(query)
        neighbours = self.graph_neighbours(query_entities)
        expanded = self.chunks_for_entities(query_entities + neighbours)
        for rank, (chunk_id, weight) in enumerate(expanded, start=1):
            boost = GRAPH_BOOST / (RRF_K + rank) + min(weight, 5) * 0.0002
            entry = fused.get(chunk_id)
            if entry is None:
                row = self.connection.execute(
                    "SELECT chunk_id, source, section, ordinal, text, vector FROM chunks WHERE chunk_id = ?",
                    (chunk_id,),
                ).fetchone()
                if row is None:
                    continue
                entry = self._result(row, 0.0)
                entry["score"] = boost
                fused[chunk_id] = entry
            else:
                entry["score"] += boost
        ranked = sorted(fused.values(), key=lambda item: item["score"], reverse=True)
        return ranked[:top_k]

    def stats(self) -> dict:
        entities = self.connection.execute("SELECT COUNT(*) AS total FROM entities").fetchone()["total"]
        relations = self.connection.execute("SELECT COUNT(*) AS total FROM relations").fetchone()["total"]
        top_entities = [
            {"name": row["name"], "mentions": row["total"]}
            for row in self.connection.execute(
                "SELECT entity AS name, COUNT(*) AS total FROM mentions GROUP BY entity"
                " ORDER BY total DESC LIMIT 10"
            )
        ]
        top_relations = [
            {"src": row["src"], "dst": row["dst"], "weight": row["weight"]}
            for row in self.connection.execute(
                "SELECT src, dst, weight FROM relations ORDER BY weight DESC LIMIT 10"
            )
        ]
        return {
            "chunks": self.chunk_count(),
            "entities": int(entities),
            "relations": int(relations),
            "top_entities": top_entities,
            "top_relations": top_relations,
            "meta": self.meta(),
        }

    @staticmethod
    def _result(row: sqlite3.Row, score: float) -> dict:
        return {
            "chunk_id": row["chunk_id"],
            "source": row["source"],
            "section": row["section"],
            "ordinal": int(row["ordinal"]),
            "text": row["text"],
            "score": float(score),
        }

#!/usr/bin/env python3
"""Offline hybrid RAG over a synthetic corpus, using only the standard library.

The example is intentionally small and deterministic:

- documents are Markdown files split into sections;
- retrieval fuses lexical TF-IDF with a character n-gram vector proxy;
- a lightweight reranker blends fusion, query coverage and section match;
- explicit document links add one graph-expansion hop;
- answers are extracted from the best section and always carry a citation;
- documents marked ``access: internal`` are filtered by role.

It is a teaching example, not a production retrieval or generation system.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import typing
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA = Path(__file__).resolve().parent / "data"
DEFAULT_TOP_K = 3
MIN_SCORE = 0.05
VECTOR_MIN_SCORE = 0.12
RRF_K = 60
ROLES = ("public", "internal")

_TOKEN_RE = re.compile(r"[0-9a-zа-яё]+", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
_SECTION_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)

_STOPWORDS = {
    "а",
    "без",
    "бы",
    "в",
    "во",
    "вот",
    "вы",
    "где",
    "да",
    "для",
    "до",
    "его",
    "ее",
    "если",
    "есть",
    "же",
    "за",
    "и",
    "из",
    "или",
    "им",
    "их",
    "к",
    "как",
    "какая",
    "какие",
    "какой",
    "ко",
    "когда",
    "кто",
    "ли",
    "мне",
    "может",
    "можно",
    "мы",
    "на",
    "над",
    "надо",
    "не",
    "него",
    "нее",
    "нет",
    "ни",
    "но",
    "ну",
    "о",
    "об",
    "от",
    "по",
    "при",
    "с",
    "со",
    "так",
    "также",
    "то",
    "у",
    "уже",
    "что",
    "чтобы",
    "это",
    "я",
}

_SUFFIXES = (
    "ами",
    "ями",
    "ого",
    "его",
    "ому",
    "ему",
    "ыми",
    "ими",
    "ой",
    "ей",
    "ый",
    "ий",
    "ая",
    "яя",
    "ое",
    "ее",
    "ые",
    "ие",
    "ов",
    "ев",
    "ам",
    "ям",
    "ах",
    "ях",
    "ом",
    "ем",
    "а",
    "я",
    "ы",
    "и",
    "о",
    "е",
    "у",
    "ю",
)


@dataclass(frozen=True)
class Chunk:
    source: str
    section: str
    text: str
    body: str
    access: str = "public"
    related: tuple[str, ...] = ()


@dataclass(frozen=True)
class Result:
    chunk: Chunk
    score: float
    matched_terms: tuple[str, ...]

    def citation(self) -> str:
        return f"{self.chunk.source} — {self.chunk.section}"


@dataclass(frozen=True)
class Answer:
    question: str
    text: str | None
    results: tuple[Result, ...]

    @property
    def citations(self) -> list[str]:
        return [result.citation() for result in self.results if result.score >= MIN_SCORE]


def normalize(token: str) -> str:
    """Strip a common Russian ending; a toy normalizer, not a lemmatizer."""
    if len(token) <= 3:
        return token
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    tokens = []
    for raw in _TOKEN_RE.findall(text.lower()):
        if raw in _STOPWORDS:
            continue
        tokens.append(normalize(raw))
    return tokens


def char_ngrams(text: str, size: int = 3) -> list[str]:
    normalized = " " + " ".join(text.lower().split()) + " "
    return [normalized[index : index + size] for index in range(len(normalized) - size + 1)]


def _strip_frontmatter(content: str) -> tuple[dict[str, str], str]:
    if not content.startswith("---\n"):
        return {}, content
    end = content.find("\n---\n", 4)
    if end == -1:
        return {}, content
    meta: dict[str, str] = {}
    for line in content[4:end].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip()
    return meta, content[end + 5 :]


def _parse_related(value: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in value.split(",") if item.strip())


def load_chunks(data_dir: Path = DEFAULT_DATA) -> list[Chunk]:
    if not data_dir.is_dir():
        raise FileNotFoundError(f"data directory not found: {data_dir}")

    chunks: list[Chunk] = []
    for path in sorted(data_dir.glob("*.md")):
        meta, content = _strip_frontmatter(path.read_text(encoding="utf-8").strip())
        access = meta.get("access", "public")
        if access not in ROLES:
            raise ValueError(f"{path.name}: access must be one of {list(ROLES)}")
        related = _parse_related(meta.get("related", ""))
        content = content.strip()
        if not content:
            continue
        parts = _SECTION_RE.split(content)
        if len(parts) == 1:
            chunks.append(Chunk(path.name, path.stem, content, content, access, related))
            continue
        preamble = parts[0].strip()
        for index in range(1, len(parts), 2):
            section = parts[index].strip()
            body = parts[index + 1].strip() if index + 1 < len(parts) else ""
            text = (section + "\n\n" + body).strip()
            if index == 1 and preamble:
                text = (preamble + "\n\n" + text).strip()
            if len(text) >= 40:
                chunks.append(Chunk(path.name, section, text, body, access, related))
    if not chunks:
        raise ValueError(f"no chunks found in {data_dir}")
    return chunks


def _tfidf_space(documents: Iterable[list[str]]) -> tuple[list[dict[str, float]], list[float], dict[str, float]]:
    counts = [Counter(document) for document in documents]
    total = len(counts)
    document_frequency: Counter[str] = Counter()
    for count in counts:
        document_frequency.update(count.keys())
    idf = {
        term: math.log((1 + total) / (1 + frequency)) + 1
        for term, frequency in document_frequency.items()
    }
    vectors: list[dict[str, float]] = []
    norms: list[float] = []
    for count in counts:
        size = sum(count.values()) or 1
        vector = {term: (value / size) * idf.get(term, 0.0) for term, value in count.items()}
        vectors.append(vector)
        norms.append(math.sqrt(sum(value * value for value in vector.values())))
    return vectors, norms, idf


def _cosine(
    query: Counter[str],
    idf: dict[str, float],
    vector: dict[str, float],
    norm: float,
) -> float:
    if not norm:
        return 0.0
    size = sum(query.values())
    query_vector = {term: (count / size) * idf.get(term, 0.0) for term, count in query.items()}
    query_norm = math.sqrt(sum(value * value for value in query_vector.values()))
    if not query_norm:
        return 0.0
    dot = sum(value * vector.get(term, 0.0) for term, value in query_vector.items())
    return dot / (query_norm * norm)


class Index:
    def __init__(self, chunks: Iterable[Chunk]) -> None:
        self.chunks = list(chunks)
        self.word_vectors, self.word_norms, self.word_idf = _tfidf_space(
            tokenize(chunk.text) for chunk in self.chunks
        )
        self.gram_vectors, self.gram_norms, self.gram_idf = _tfidf_space(
            char_ngrams(chunk.text) for chunk in self.chunks
        )

    def _allowed(self, chunk: Chunk, role: str) -> bool:
        if role not in ROLES:
            raise ValueError(f"role must be one of {list(ROLES)}")
        return role == "internal" or chunk.access == "public"

    def _ranked(
        self,
        query_counts: Counter[str],
        vectors: list[dict[str, float]],
        norms: list[float],
        idf: dict[str, float],
        role: str,
        top_k: int,
        matched_terms: tuple[str, ...] = (),
    ) -> list[Result]:
        results: list[Result] = []
        for chunk, vector, norm in zip(self.chunks, vectors, norms):
            if not self._allowed(chunk, role):
                continue
            score = _cosine(query_counts, idf, vector, norm)
            if score <= 0:
                continue
            results.append(Result(chunk, round(score, 4), matched_terms))
        results.sort(key=lambda item: (-item.score, item.chunk.source, item.chunk.section))
        return results[:top_k]

    def lexical_search(self, query: str, top_k: int = DEFAULT_TOP_K, role: str = "internal") -> list[Result]:
        terms = Counter(tokenize(query))
        if not terms:
            return []
        results = self._ranked(terms, self.word_vectors, self.word_norms, self.word_idf, role, top_k)
        return [
            Result(
                result.chunk,
                result.score,
                tuple(sorted(set(terms) & set(tokenize(result.chunk.text)))),
            )
            for result in results
        ]

    def vector_search(self, query: str, top_k: int = DEFAULT_TOP_K, role: str = "internal") -> list[Result]:
        grams = Counter(char_ngrams(query))
        if not grams:
            return []
        return self._ranked(grams, self.gram_vectors, self.gram_norms, self.gram_idf, role, top_k)

    def search(self, query: str, top_k: int = DEFAULT_TOP_K, role: str = "internal") -> list[Result]:
        if role not in ROLES:
            raise ValueError(f"role must be one of {list(ROLES)}")
        pool = max(top_k * 3, 10)
        lexical = self.lexical_search(query, pool, role)
        vector = self.vector_search(query, pool, role)
        if not lexical and (not vector or vector[0].score < VECTOR_MIN_SCORE):
            return []

        fused: dict[int, float] = {}
        by_id: dict[int, Result] = {}
        for ranked in (lexical, vector):
            for rank, result in enumerate(ranked):
                key = id(result.chunk)
                fused[key] = fused.get(key, 0.0) + 1.0 / (RRF_K + rank + 1)
                by_id.setdefault(key, result)

        terms = set(tokenize(query))
        max_rrf = max(fused.values())
        reranked: list[Result] = []
        for key, rrf in fused.items():
            chunk = by_id[key].chunk
            text_terms = set(tokenize(chunk.text))
            matched = terms & text_terms
            coverage = len(matched) / len(terms) if terms else 0.0
            section_match = 1.0 if terms & set(tokenize(chunk.section)) else 0.0
            score = 0.7 * (rrf / max_rrf) + 0.2 * coverage + 0.1 * section_match
            reranked.append(Result(chunk, round(score, 4), tuple(sorted(matched))))

        reranked.sort(key=lambda item: (-item.score, item.chunk.source, item.chunk.section))
        reranked = self._expand_graph(reranked, terms, role)
        return sorted(
            reranked,
            key=lambda item: (-item.score, item.chunk.source, item.chunk.section),
        )[:top_k]

    def _expand_graph(self, ranked: list[Result], terms: set[str], role: str) -> list[Result]:
        """One-hop expansion over explicit ``related:`` document links."""
        seen = {id(result.chunk) for result in ranked}
        expanded = list(ranked)
        for parent in ranked[:2]:
            for source in parent.chunk.related:
                candidates = [
                    chunk
                    for chunk in self.chunks
                    if chunk.source == source and id(chunk) not in seen and self._allowed(chunk, role)
                ]
                if not candidates:
                    continue
                best = max(
                    candidates,
                    key=lambda chunk: len(terms & set(tokenize(chunk.text))),
                )
                seen.add(id(best))
                matched = tuple(sorted(terms & set(tokenize(best.text))))
                expanded.append(Result(best, round(parent.score * 0.5, 4), matched))
        return expanded


def _sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in _SENTENCE_RE.split(text) if sentence.strip()]


def extract_answer(question: str, results: list[Result]) -> str | None:
    if not results or results[0].score < MIN_SCORE:
        return None

    best = results[0]
    terms = set(tokenize(question))
    scored: list[tuple[int, int, str]] = []
    for position, sentence in enumerate(_sentences(best.chunk.body)):
        overlap = len(terms & set(tokenize(sentence)))
        if overlap:
            scored.append((overlap, position, sentence))
    if not scored:
        return best.chunk.body
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored[0][2]


def answer_question(
    index: Index,
    question: str,
    top_k: int = DEFAULT_TOP_K,
    role: str = "internal",
) -> Answer:
    results = index.search(question, top_k=top_k, role=role)
    return Answer(question, extract_answer(question, results), tuple(results))


def build_payload(answer: Answer) -> dict[str, typing.Any]:
    return {
        "question": answer.question,
        "answer": answer.text,
        "citations": answer.citations,
        "results": [
            {
                "source": result.chunk.source,
                "section": result.chunk.section,
                "score": result.score,
                "access": result.chunk.access,
                "matched_terms": list(result.matched_terms),
                "text": result.chunk.text,
            }
            for result in answer.results
        ],
    }


def render(answer: Answer) -> str:
    if answer.text is None:
        return (
            "Ответ не найден в корпусе.\n"
            "Ни один раздел не преодолел порог релевантности; уточните вопрос."
        )
    lines = [answer.text, ""]
    lines.append("Источники:")
    for result in answer.results:
        if result.score < MIN_SCORE:
            continue
        lines.append(f"- {result.citation()} (score {result.score:.3f})")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Offline hybrid RAG over synthetic Markdown documents.",
    )
    parser.add_argument("question", help="question in Russian or English")
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help="directory with Markdown documents (default: bundled synthetic corpus)",
    )
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help="number of chunks to return")
    parser.add_argument(
        "--role",
        choices=ROLES,
        default="internal",
        help="access role: public hides documents marked internal",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.top_k < 1:
        print("error: --top-k must be positive", file=sys.stderr)
        return 2
    try:
        index = Index(load_chunks(args.data))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    answer = answer_question(index, args.question, top_k=args.top_k, role=args.role)
    if args.json:
        print(json.dumps(build_payload(answer), ensure_ascii=False, indent=2))
    else:
        print(render(answer))
    return 0 if answer.text is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())

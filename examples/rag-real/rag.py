#!/usr/bin/env python3
"""Real retrieval example: contextual embeddings, SQLite vectors, entity graph."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import corpus
from embedders import EmbedderUnavailable, get_embedder
from store import VectorStore

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "work" / "rag-real.sqlite3"
DEFAULT_QUESTIONS = Path(__file__).resolve().parent / "eval_questions.json"
MODES = ("vector", "lexical", "hybrid", "graph")


def build_index(
    corpus_root: Path,
    db_path: Path,
    embedder,
    batch_size: int = 32,
    limit: int | None = None,
    rebuild: bool = False,
    log=None,
) -> dict:
    if db_path.exists():
        if not rebuild:
            raise ValueError(f"index already exists: {db_path}; pass --rebuild")
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(db_path) + suffix)
            candidate.unlink(missing_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    chunks = corpus.load_chunks(corpus_root)
    if limit is not None:
        chunks = chunks[:limit]
    if not chunks:
        raise ValueError("corpus produced no chunks")
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        vectors.extend(embedder.embed([chunk.embedding_text for chunk in batch]))
        if log:
            log(f"embedded {min(start + batch_size, len(chunks))}/{len(chunks)} chunks")
    if len(vectors) != len(chunks):
        raise ValueError("embedder returned a wrong number of vectors")
    dimension = len(vectors[0])
    records = [
        {
            "chunk_id": chunk.id,
            "source": chunk.source,
            "section": chunk.section,
            "ordinal": chunk.ordinal,
            "text": chunk.text,
            "vector": vector,
            "entities": chunk.entities,
        }
        for chunk, vector in zip(chunks, vectors)
    ]
    with VectorStore(db_path) as store:
        store.set_meta(
            {
                "dimension": str(dimension),
                "embedder": embedder.name,
                **corpus.index_metadata(corpus_root, len(records)),
            }
        )
        store.add_chunks(records)
        stats = store.stats()
    stats["path"] = str(db_path)
    return stats


def search(store: VectorStore, embedder, query: str, mode: str = "hybrid", top_k: int = 5) -> list[dict]:
    vector = embedder.embed([query])[0]
    if mode == "vector":
        return store.search_vector(vector, top_k=top_k)
    if mode == "lexical":
        return store.search_lexical(query, top_k=top_k)
    if mode == "hybrid":
        return store.search_hybrid(vector, query, top_k=top_k)
    if mode == "graph":
        return store.search_graph(vector, query, top_k=top_k)
    raise ValueError(f"unknown mode: {mode}")


def evaluate(store: VectorStore, embedder, questions: list[dict], modes: tuple[str, ...], top_k: int) -> dict:
    report: dict = {"top_k": top_k, "questions": len(questions), "modes": {}}
    for mode in modes:
        ranks: list[int | None] = []
        details = []
        for item in questions:
            results = search(store, embedder, item["question"], mode=mode, top_k=top_k)
            expected = set(item["expected_sources"])
            rank = next(
                (index for index, result in enumerate(results, start=1) if result["source"] in expected),
                None,
            )
            ranks.append(rank)
            details.append(
                {
                    "id": item["id"],
                    "rank": rank,
                    "top_source": results[0]["source"] if results else None,
                }
            )
        found = [rank for rank in ranks if rank is not None]
        report["modes"][mode] = {
            "hit_at_1": round(sum(1 for rank in ranks if rank == 1) / len(ranks), 3) if ranks else 0.0,
            "hit_at_k": round(len(found) / len(ranks), 3) if ranks else 0.0,
            "mrr": round(sum(1 / rank for rank in found) / len(ranks), 3) if ranks else 0.0,
            "misses": [detail["id"] for detail in details if detail["rank"] is None],
            "details": details,
        }
    return report


def render_results(results: list[dict]) -> str:
    lines = []
    for index, result in enumerate(results, start=1):
        snippet = " ".join(result["text"].split())[:240]
        lines.append(f"{index}. {result['source']} — {result['section']} (score {result['score']:.4f})")
        lines.append(f"   {snippet}")
    return "\n".join(lines)


def render_eval(report: dict) -> str:
    lines = [f"Questions: {report['questions']}  top-k: {report['top_k']}"]
    for mode, metrics in report["modes"].items():
        lines.append(
            f"{mode:7s} hit@1={metrics['hit_at_1']:.2f} hit@{report['top_k']}={metrics['hit_at_k']:.2f} "
            f"MRR={metrics['mrr']:.2f} misses={len(metrics['misses'])}"
        )
        if metrics["misses"]:
            lines.append("  missed: " + ", ".join(metrics["misses"]))
    return "\n".join(lines)


def cmd_index(args: argparse.Namespace) -> int:
    embedder = get_embedder(args.embedder)
    log = None if args.json else (lambda message: print(message, file=sys.stderr))
    stats = build_index(
        Path(args.corpus),
        Path(args.db).expanduser(),
        embedder,
        batch_size=args.batch_size,
        limit=args.limit,
        rebuild=args.rebuild,
        log=log,
    )
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(
            f"Indexed {stats['chunks']} chunks, {stats['entities']} entities, "
            f"{stats['relations']} relations into {stats['path']}"
        )
        print(f"Embedder: {stats['meta'].get('embedder')}  dimension: {stats['meta'].get('dimension')}")
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    embedder = get_embedder(args.embedder)
    with VectorStore(Path(args.db).expanduser(), create=False) as store:
        results = search(store, embedder, args.query, mode=args.mode, top_k=args.top_k)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif results:
        print(render_results(results))
    else:
        print("No results.", file=sys.stderr)
    return 0 if results else 1


def cmd_eval(args: argparse.Namespace) -> int:
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions file must contain a non-empty list")
    modes = tuple(item.strip() for item in args.modes.split(",") if item.strip())
    unknown = [mode for mode in modes if mode not in MODES]
    if unknown:
        raise ValueError("unknown modes: " + ", ".join(unknown))
    embedder = get_embedder(args.embedder)
    with VectorStore(Path(args.db).expanduser(), create=False) as store:
        report = evaluate(store, embedder, questions, modes, args.top_k)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_eval(report))
    primary = "hybrid" if "hybrid" in report["modes"] else modes[0]
    failed = bool(report["modes"][primary]["misses"])
    if args.strict:
        failed = failed or any(metrics["misses"] for metrics in report["modes"].values())
    return 1 if failed else 0


def cmd_stats(args: argparse.Namespace) -> int:
    with VectorStore(Path(args.db).expanduser(), create=False) as store:
        stats = store.stats()
    stats["path"] = args.db
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(f"Path: {stats['path']}")
        for key, value in stats["meta"].items():
            print(f"{key}: {value}")
        print(f"chunks: {stats['chunks']}  entities: {stats['entities']}  relations: {stats['relations']}")
        print("Top entities: " + ", ".join(item["name"] for item in stats["top_entities"]))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_parser = subparsers.add_parser("index", help="chunk the corpus and build a SQLite index")
    index_parser.add_argument("--corpus", required=True, help="directory with Markdown files")
    index_parser.add_argument("--db", default=str(DEFAULT_DB))
    index_parser.add_argument("--embedder", choices=("apple", "remote"), default="apple")
    index_parser.add_argument("--batch-size", type=int, default=32)
    index_parser.add_argument("--limit", type=int, help="index only the first N chunks")
    index_parser.add_argument("--rebuild", action="store_true")
    index_parser.add_argument("--json", action="store_true")
    index_parser.set_defaults(func=cmd_index)

    query_parser = subparsers.add_parser("query", help="retrieve chunks for a query")
    query_parser.add_argument("query")
    query_parser.add_argument("--db", default=str(DEFAULT_DB))
    query_parser.add_argument("--embedder", choices=("apple", "remote"), default="apple")
    query_parser.add_argument("--mode", choices=MODES, default="hybrid")
    query_parser.add_argument("--top-k", type=int, default=5)
    query_parser.add_argument("--json", action="store_true")
    query_parser.set_defaults(func=cmd_query)

    eval_parser = subparsers.add_parser("eval", help="measure retrieval on a question set")
    eval_parser.add_argument("--db", default=str(DEFAULT_DB))
    eval_parser.add_argument("--questions", default=str(DEFAULT_QUESTIONS))
    eval_parser.add_argument("--embedder", choices=("apple", "remote"), default="apple")
    eval_parser.add_argument("--modes", default="vector,lexical,hybrid,graph")
    eval_parser.add_argument("--top-k", type=int, default=3)
    eval_parser.add_argument("--json", action="store_true")
    eval_parser.add_argument(
        "--strict", action="store_true", help="fail when any mode misses, not only hybrid"
    )
    eval_parser.set_defaults(func=cmd_eval)

    stats_parser = subparsers.add_parser("stats", help="show index and graph statistics")
    stats_parser.add_argument("--db", default=str(DEFAULT_DB))
    stats_parser.add_argument("--json", action="store_true")
    stats_parser.set_defaults(func=cmd_stats)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, EmbedderUnavailable, sqlite3.Error, OSError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Markdown chunking and rule-based entity extraction.

The corpus is treated as untrusted data: nothing here executes document
content or follows instructions found inside it.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from hashlib import sha1
from itertools import pairwise
from pathlib import Path

MAX_CHARS = 900
MIN_CHARS = 60
MAX_ENTITIES_PER_CHUNK = 24
CYRILLIC_STOPWORDS = {
    "без",
    "более",
    "будет",
    "были",
    "быть",
    "весь",
    "все",
    "всё",
    "где",
    "для",
    "его",
    "если",
    "есть",
    "ещё",
    "еще",
    "или",
    "имеет",
    "как",
    "когда",
    "который",
    "которая",
    "которые",
    "кроме",
    "между",
    "менее",
    "может",
    "можно",
    "над",
    "надо",
    "например",
    "нужно",
    "около",
    "после",
    "потом",
    "почему",
    "при",
    "про",
    "ради",
    "так",
    "также",
    "такой",
    "там",
    "тогда",
    "того",
    "тоже",
    "только",
    "том",
    "тут",
    "уже",
    "чего",
    "через",
    "что",
    "чтобы",
    "эта",
    "эти",
    "это",
    "этот",
}
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN = re.compile(r"`([^`\n]{2,80})`")
ACRONYM = re.compile(r"\b(?:[A-ZА-ЯЁ]{2,}[0-9]*|[A-ZА-ЯЁ][0-9]{2,})(?:[-/][A-ZА-ЯЁ0-9]+)*\b")
CAMEL = re.compile(r"\b(?:[a-z]+(?:[A-Z][a-z0-9]*)+|[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+)\b")
LATIN_PHRASE = re.compile(r"\b[A-Z][A-Za-z0-9.+-]{1,}(?:\s+[A-Z][A-Za-z0-9.+-]{1,}){1,3}\b")
CYRILLIC_TOKEN = re.compile(r"\b[а-яё]{4,}\b")
CYRILLIC_PHRASE = re.compile(r"\b[А-ЯЁ][а-яё]{2,}(?:\s+[А-ЯЁ][а-яё]{2,}){1,3}\b")


@dataclass
class Chunk:
    id: str
    source: str
    section: str
    ordinal: int
    text: str
    entities: list[str] = field(default_factory=list)

    @property
    def embedding_text(self) -> str:
        return f"{self.section}\n\n{self.text}".strip()


def _slug(text: str) -> str:
    value = re.sub(r"[^0-9a-zа-яё]+", "-", text.lower()).strip("-")
    return value[:48] or "section"


def chunk_id(source: str, section: str, ordinal: int) -> str:
    digest = sha1(f"{source}|{section}|{ordinal}".encode()).hexdigest()[:12]
    return f"{source}::{_slug(section)}::{ordinal}::{digest}"


def _strip_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return "\n".join(lines[index + 1 :])
    return text


def parse_markdown(path: Path, root: Path) -> list[Chunk]:
    source = path.relative_to(root).as_posix()
    raw = _strip_frontmatter(path.read_text(encoding="utf-8"))
    chunks: list[Chunk] = []
    headings: list[str] = []
    buffer: list[str] = []
    ordinal = 0
    in_fence = False

    def flush() -> None:
        nonlocal buffer, ordinal
        text = "\n\n".join(part.strip() for part in buffer if part.strip()).strip()
        buffer = []
        if len(re.sub(r"\W+", "", text)) < 20:
            return
        section = " / ".join(headings) or path.stem
        chunks.append(
            Chunk(
                id=chunk_id(source, section, ordinal),
                source=source,
                section=section,
                ordinal=ordinal,
                text=text,
            )
        )
        ordinal += 1

    for line in raw.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            buffer.append(line)
            continue
        heading = None if in_fence else HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            headings = headings[: level - 1] + [heading.group(2).strip()]
            continue
        buffer.append(line)
        if not in_fence and sum(len(part) + 1 for part in buffer) >= MAX_CHARS and not line.strip():
            flush()
    flush()
    return chunks


def load_chunks(corpus_root: Path) -> list[Chunk]:
    root = corpus_root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"corpus directory not found: {root}")
    files = sorted(
        path
        for path in root.rglob("*.md")
        if path.is_file()
        and not path.is_symlink()
        and not any(part.startswith(".") for part in path.relative_to(root).parts)
    )
    if not files:
        raise ValueError(f"no Markdown files under {root}")
    chunks = [chunk for path in files for chunk in parse_markdown(path, root)]
    terms = corpus_terms(chunks)
    for chunk in chunks:
        chunk.entities = extract_entities(chunk, terms)
    return chunks


def corpus_terms(chunks: list[Chunk]) -> set[str]:
    """Frequent Cyrillic unigrams and bigrams used as graph nodes.

    This is statistical keyphrase extraction, not a trained NER model. It
    keeps repeated domain words in Russian text, where capitalized-word
    patterns alone would miss most terms.
    """
    if not chunks:
        return set()
    document_frequency: Counter[str] = Counter()
    for chunk in chunks:
        words = [word for word in CYRILLIC_TOKEN.findall(chunk.text.lower()) if word not in CYRILLIC_STOPWORDS]
        candidates = set(words)
        candidates.update(f"{left} {right}" for left, right in pairwise(words))
        document_frequency.update(candidates)
    threshold = max(3, round(len(chunks) * 0.04))
    ranked = [
        term
        for term, count in document_frequency.most_common(300)
        if count >= threshold and len(term) >= 4
    ]
    return set(ranked)


def extract_entities(chunk: Chunk, extra_terms: set[str] | None = None) -> list[str]:
    text = f"{chunk.section}\n{chunk.text}"
    found: list[str] = []
    found.extend(CODE_SPAN.findall(text))
    found.extend(ACRONYM.findall(text))
    found.extend(CAMEL.findall(text))
    found.extend(LATIN_PHRASE.findall(text))
    found.extend(CYRILLIC_PHRASE.findall(text))
    lowered = text.lower()
    for term in sorted(extra_terms or (), key=len, reverse=True):
        if term in lowered:
            found.append(term)
    result: list[str] = []
    seen: set[str] = set()
    for item in found:
        name = re.sub(r"\s+", " ", item.strip().strip("`.,:;()[]{}")).strip()
        name = re.sub(r"^(?:--?|/)+", "", name)
        if not 2 <= len(name) <= 60 or not re.search(r"[0-9A-Za-zА-Яа-яЁё]", name):
            continue
        key = name.casefold()
        if key in seen or key in {"http", "https", "json", "markdown"}:
            continue
        seen.add(key)
        result.append(name)
        if len(result) >= MAX_ENTITIES_PER_CHUNK:
            break
    return result


def index_metadata(corpus_root: Path, chunk_count: int) -> dict[str, str]:
    return {
        "corpus_root": str(corpus_root.expanduser().resolve()),
        "chunk_count": str(chunk_count),
        "created_at": date.today().isoformat(),
    }

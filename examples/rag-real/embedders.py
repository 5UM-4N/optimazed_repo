"""Embedding providers for the retrieval example.

Apple's provider runs an on-device contextual model through a small Swift
helper. The remote provider talks to any OpenAI-compatible embeddings
endpoint and is configured only through environment variables, so the
repository never contains a vendor URL or key.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Protocol

ROOT = Path(__file__).resolve().parents[2]
SWIFT_HELPER = Path(__file__).resolve().parent / "embedder.swift"
DEFAULT_TIMEOUT = 600


class EmbedderUnavailable(RuntimeError):
    """Raised when a provider cannot run in the current environment."""


class EmbeddingProvider(Protocol):
    name: str

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one normalized vector per input text."""

        raise NotImplementedError


def normalize(vector: list[float]) -> list[float]:
    norm = sum(value * value for value in vector) ** 0.5
    if norm == 0:
        return vector
    return [value / norm for value in vector]


class AppleContextualEmbedder:
    """On-device NLContextualEmbedding via the Swift helper.

    Requires macOS 14 or newer and the Swift toolchain. No network access.
    """

    name = "apple-nlcontextual"

    def __init__(self, language: str = "auto", helper: Path = SWIFT_HELPER) -> None:
        self.helper = helper
        self.language = language
        if sys.platform != "darwin":
            raise EmbedderUnavailable("Apple contextual embeddings require macOS")
        if platform.machine() not in {"arm64", "x86_64"}:
            raise EmbedderUnavailable(f"unsupported architecture: {platform.machine()}")
        if shutil.which("swift") is None:
            raise EmbedderUnavailable("swift is not installed; install Xcode command line tools")
        if not helper.is_file():
            raise EmbedderUnavailable(f"missing Swift helper: {helper}")
        self.helper = helper
        self.language = language

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = json.dumps({"texts": texts, "language": self.language}).encode("utf-8")
        try:
            completed = subprocess.run(
                ["swift", str(self.helper)],
                input=payload,
                capture_output=True,
                timeout=DEFAULT_TIMEOUT,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise EmbedderUnavailable(f"cannot run Swift helper: {error}") from error
        output = completed.stdout.decode("utf-8", "replace").strip()
        if completed.returncode != 0 or not output:
            detail = completed.stderr.decode("utf-8", "replace").strip() or output
            raise EmbedderUnavailable(f"Swift helper failed: {detail[:500]}")
        try:
            data = json.loads(output)
            vectors = data["vectors"]
            dimension = int(data["dimension"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise EmbedderUnavailable(f"invalid Swift helper output: {error}") from error
        if len(vectors) != len(texts):
            raise EmbedderUnavailable("Swift helper returned a wrong number of vectors")
        result: list[list[float]] = []
        for vector in vectors:
            if not isinstance(vector, list) or len(vector) != dimension:
                raise EmbedderUnavailable("Swift helper returned inconsistent vector dimensions")
            result.append(normalize([float(value) for value in vector]))
        return result


class RemoteEmbedder:
    """OpenAI-compatible embeddings endpoint configured by environment.

    Required variables: RAG_EMBEDDING_BASE_URL, RAG_EMBEDDING_MODEL,
    RAG_EMBEDDING_API_KEY. The base URL must include the API prefix, for
    example a self-hosted gateway; no vendor endpoint is hardcoded.
    """

    name = "remote"

    def __init__(self) -> None:
        base = os.environ.get("RAG_EMBEDDING_BASE_URL", "").strip()
        model = os.environ.get("RAG_EMBEDDING_MODEL", "").strip()
        key = os.environ.get("RAG_EMBEDDING_API_KEY", "").strip()
        missing = [
            name
            for name, value in (
                ("RAG_EMBEDDING_BASE_URL", base),
                ("RAG_EMBEDDING_MODEL", model),
                ("RAG_EMBEDDING_API_KEY", key),
            )
            if not value
        ]
        if missing:
            raise EmbedderUnavailable("missing environment: " + ", ".join(missing))
        if not base.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise EmbedderUnavailable("RAG_EMBEDDING_BASE_URL must use https or loopback http")
        self.base = base.rstrip("/")
        self.model = model
        self.key = key

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        request = urllib.request.Request(
            f"{self.base}/embeddings",
            data=json.dumps({"model": self.model, "input": texts}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise EmbedderUnavailable(f"embedding request failed: {error}") from error
        try:
            items = sorted(payload["data"], key=lambda item: item["index"])
            vectors = [normalize([float(value) for value in item["embedding"]]) for item in items]
        except (KeyError, TypeError, ValueError) as error:
            raise EmbedderUnavailable(f"invalid embedding response: {error}") from error
        if len(vectors) != len(texts):
            raise EmbedderUnavailable("embedding response returned a wrong number of vectors")
        return vectors


def get_embedder(kind: str = "apple") -> EmbeddingProvider:
    if kind == "apple":
        return AppleContextualEmbedder()
    if kind == "remote":
        return RemoteEmbedder()
    raise ValueError(f"unknown embedder: {kind}")

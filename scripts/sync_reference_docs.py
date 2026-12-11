#!/usr/bin/env python3
"""Refresh the allowlisted, generated upstream documentation snapshots."""

from __future__ import annotations

import hashlib
import html
import ipaddress
import json
import re
import socket
import sys
import typing
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH_ROOT = ROOT
SOURCES_FILE = ROOT / "docs" / "reference" / "sources.json"
OUTPUT_DIR = ROOT / "docs" / "reference" / "generated"
MAX_BYTES = 1_500_000
TIMEOUT_SECONDS = 30
USER_AGENT = "ai-engineering-reference-sync/1.0"


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects to another scheme, host, or port before following them."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urllib.parse.urlsplit(req.full_url)
        new = urllib.parse.urlsplit(newurl)
        if (
            new.scheme != "https"
            or new.username
            or new.password
            or new.hostname != old.hostname
            or (new.port or 443) != (old.port or 443)
        ):
            raise ValueError(f"Unsafe redirect: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SafeRedirectHandler())


class TextExtractor(HTMLParser):
    """Extract readable page text while excluding executable/style content."""

    IGNORED: typing.ClassVar[set[str]] = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.IGNORED:
            self.ignored_depth += 1
        elif tag in {"p", "br", "div", "li", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.IGNORED and self.ignored_depth:
            self.ignored_depth -= 1
        elif tag in {"p", "div", "li", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.ignored_depth:
            self.parts.append(data)


def validate_sources(raw: object) -> list[dict[str, str]]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("sources.json must contain a non-empty array")

    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict) or set(item) != {"id", "topic", "url"}:
            raise ValueError("Each source must contain exactly id, topic, and url")
        source_id, topic, url = item["id"], item["topic"], item["url"]
        if not all(isinstance(value, str) and value for value in (source_id, topic, url)):
            raise ValueError("Source fields must be non-empty strings")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", source_id):
            raise ValueError(f"Invalid source id: {source_id!r}")
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError(f"Source must be a public HTTPS URL: {source_id}")
        if source_id in seen:
            raise ValueError(f"Duplicate source id: {source_id}")
        seen.add(source_id)
        sources.append({"id": source_id, "topic": topic, "url": url})
    return sources


def ensure_public_host(source: dict[str, str]) -> None:
    parsed = urllib.parse.urlsplit(source["url"])
    host = parsed.hostname
    if not host:
        raise ValueError(f"Source has no hostname: {source['id']}")
    try:
        infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror as error:
        raise ValueError(f"Cannot resolve source host for {source['id']}: {error}") from error
    if not infos:
        raise ValueError(f"Source host did not resolve: {source['id']}")
    for info in infos:
        address = info[4][0]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as error:
            raise ValueError(f"Invalid resolved address for {source['id']}: {address}") from error
        if not ip.is_global:
            raise ValueError(
                f"Source host must resolve to public addresses: {source['id']} -> {address}"
            )


def fetch_text(source: dict[str, str]) -> str:
    ensure_public_host(source)
    request = urllib.request.Request(
        source["url"],
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain,text/markdown"},
    )
    try:
        with OPENER.open(request, timeout=TIMEOUT_SECONDS) as response:
            final = urllib.parse.urlsplit(response.geturl())
            original = urllib.parse.urlsplit(source["url"])
            if (
                final.scheme != "https"
                or final.username
                or final.password
                or final.hostname != original.hostname
                or (final.port or 443) != (original.port or 443)
            ):
                raise ValueError(f"Unexpected redirect target for {source['id']}")
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "text/plain", "text/markdown"}:
                raise ValueError(f"Unsupported content type for {source['id']}: {content_type}")
            body = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"Failed to fetch {source['id']}: {error}") from error
    if len(body) > MAX_BYTES:
        raise ValueError(f"Response too large for {source['id']} (limit {MAX_BYTES} bytes)")

    decoded = body.decode("utf-8", errors="replace")
    if content_type == "text/html":
        parser = TextExtractor()
        parser.feed(decoded)
        decoded = "".join(parser.parts)
    lines = [re.sub(r"\s+", " ", html.unescape(line)).strip() for line in decoded.splitlines()]
    text = "\n".join(line for line in lines if line)
    if not text:
        raise ValueError(f"No readable text extracted for {source['id']}")
    return text


def render(source: dict[str, str], text: str) -> bytes:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    # Do not mirror third-party documentation into the repository. Keep only
    # enough metadata to detect upstream changes; consult the source directly.
    content = (
        f"source_id={source['id']}\n"
        f"topic={source['topic']}\n"
        f"normalized_text_sha256={digest}\n"
        f"normalized_text_characters={len(text)}\n"
    )
    return content.encode("utf-8")


def sync() -> None:
    if SOURCES_FILE.is_symlink():
        raise RuntimeError("sources.json must not be a symlink")
    path_root = PATH_ROOT.resolve()
    for path in (SOURCES_FILE, OUTPUT_DIR):
        try:
            path.resolve().relative_to(path_root)
        except ValueError as error:
            raise RuntimeError(f"Reference path escapes repository: {path}") from error
    raw = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    sources = validate_sources(raw)
    if OUTPUT_DIR.is_symlink():
        raise RuntimeError("generated directory must not be a symlink")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Migrate files created by the earlier full-text snapshotter. Even when a
    # source is unavailable, never leave copied third-party page text behind.
    for source in sources:
        target = OUTPUT_DIR / f"{source['id']}.txt"
        if target.is_symlink():
            target.unlink()
            continue
        if target.exists():
            existing = target.read_text(encoding="utf-8", errors="replace")
            if not existing.startswith(f"source_id={source['id']}\n"):
                target.write_text(
                    f"source_id={source['id']}\n"
                    f"topic={source['topic']}\n"
                    "state=awaiting_fingerprint_refresh\n",
                    encoding="utf-8",
                )

    snapshots: dict[str, bytes] = {}
    failures: list[str] = []
    for source in sources:
        try:
            snapshots[source["id"]] = render(source, fetch_text(source))
        except (urllib.error.URLError, OSError, RuntimeError) as error:
            failures.append(f"{source['id']}: {error}")
            print(f"Warning: {failures[-1]}", file=sys.stderr)
    if not snapshots:
        raise RuntimeError("All source fetches failed; fingerprint metadata was retained")

    for stale in OUTPUT_DIR.glob("*.md"):
        stale.unlink()
    source_ids = {source["id"] for source in sources}
    for stale in OUTPUT_DIR.glob("*.txt"):
        if stale.stem not in snapshots and (stale.stem not in source_ids or stale.is_symlink()):
            stale.unlink()
    for source_id, content in snapshots.items():
        target = OUTPUT_DIR / f"{source_id}.txt"
        if target.is_symlink():
            target.unlink()
        target.write_bytes(content)
    print(f"Synchronized {len(snapshots)} reference pages; {len(failures)} source(s) unchanged.")


if __name__ == "__main__":
    try:
        sync()
    except Exception as error:
        print(f"Reference sync failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error

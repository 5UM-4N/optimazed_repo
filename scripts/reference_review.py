#!/usr/bin/env python3
"""Report reference fingerprints that changed since the recorded baseline."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "docs/reference/generated"
REGISTRY = ROOT / "docs/reference/sources.json"
LOG = ROOT / "docs/reference/review-log.json"


def parse_fingerprint(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", maxsplit=1)
            data[key.strip()] = value.strip()
    return data


def load_current(root: Path = GENERATED) -> dict[str, dict]:
    current: dict[str, dict] = {}
    for path in sorted(root.glob("*.txt")):
        if path.is_symlink():
            continue
        data = parse_fingerprint(path)
        source_id = data.get("source_id") or path.stem
        current[source_id] = {
            "source_id": source_id,
            "topic": data.get("topic", ""),
            "sha256": data.get("normalized_text_sha256", ""),
            "characters": int(data.get("normalized_text_characters", "0") or 0),
        }
    return current


def load_registry(path: Path = REGISTRY) -> dict[str, dict]:
    if not path.exists():
        return {}
    entries = json.loads(path.read_text(encoding="utf-8"))
    return {entry["id"]: entry for entry in entries}


def load_log(path: Path = LOG) -> dict[str, dict]:
    if path.is_symlink() or not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {entry["source_id"]: entry for entry in payload.get("sources", [])}


def compare(current: dict[str, dict], baseline: dict[str, dict]) -> dict[str, list[dict]]:
    changed: list[dict] = []
    new: list[dict] = []
    missing: list[dict] = []
    pending: list[dict] = []

    for source_id, entry in current.items():
        base = baseline.get(source_id)
        if base is None:
            new.append(entry)
        elif base.get("sha256") != entry["sha256"]:
            changed.append(
                {
                    **entry,
                    "baseline_sha256": base.get("sha256"),
                    "baseline_at": base.get("baseline_at"),
                }
            )
        if base is None or base.get("status") != "reviewed":
            pending.append(entry)

    for source_id, base in baseline.items():
        if source_id not in current:
            missing.append(base)

    return {
        "changed": changed,
        "new": new,
        "missing": missing,
        "pending_review": pending,
    }


def write_baseline(
    current: dict[str, dict],
    path: Path = LOG,
    today: str | None = None,
) -> None:
    if path.is_symlink():
        raise ValueError("review log must not be a symlink")
    if path.parent.is_symlink():
        raise ValueError("review log parent must not be a symlink")
    if path.exists() and not path.is_file():
        raise ValueError("review log must be a regular file")
    today = today or date.today().isoformat()
    previous = load_log(path)
    entries: list[dict] = []
    for source_id, entry in sorted(current.items()):
        old = previous.get(source_id, {})
        unchanged = old.get("sha256") == entry["sha256"]
        if not old:
            notes = "Fingerprint baseline; content review pending."
        elif unchanged:
            notes = old.get("notes", "Fingerprint baseline; content review pending.")
        else:
            notes = "Fingerprint changed; content review pending."
        entries.append(
            {
                "source_id": source_id,
                "topic": entry.get("topic", ""),
                "sha256": entry["sha256"],
                "characters": entry["characters"],
                "status": old.get("status", "baseline") if unchanged else "baseline",
                "baseline_at": old.get("baseline_at", today) if unchanged else today,
                "reviewed_at": old.get("reviewed_at") if unchanged else None,
                "reviewer": old.get("reviewer") if unchanged else None,
                "notes": notes,
            }
        )

    payload = {
        "updated_at": today,
        "note": (
            "Fingerprints are change signals, not approval. Set status to reviewed "
            "and reviewed_at only after checking the primary source."
        ),
        "sources": entries,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".review-log-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(text)
            temp_path = Path(handle.name)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 when fingerprints differ from the baseline")
    parser.add_argument("--write-baseline", action="store_true", help="record current fingerprints as the baseline")
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    parser.add_argument("--generated", type=Path, default=GENERATED)
    parser.add_argument("--log", type=Path, default=LOG)
    args = parser.parse_args(argv)

    current = load_current(args.generated)
    if args.write_baseline:
        try:
            write_baseline(current, args.log)
        except (OSError, ValueError) as error:
            print(f"Cannot write baseline: {error}", file=sys.stderr)
            return 1

    baseline = load_log(args.log)
    report = compare(current, baseline)
    registry = load_registry()
    not_synced = [entry for source_id, entry in registry.items() if source_id not in current]
    report["not_synced"] = not_synced

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("Reference review status")
        print(f"Fingerprints: {len(current)}; baseline entries: {len(baseline)}")
        print(f"Changed since baseline: {len(report['changed'])}")
        print(f"New without baseline: {len(report['new'])}")
        print(f"Missing from generated/: {len(report['missing'])}")
        print(f"Registry entries without fingerprint: {len(not_synced)}")
        print(f"Pending content review: {len(report['pending_review'])}")
        for entry in report["changed"]:
            print(f"  changed: {entry['source_id']} (baseline {entry.get('baseline_at')})")
        for entry in report["new"]:
            print(f"  new: {entry['source_id']}")
        for entry in report["missing"]:
            print(f"  missing: {entry['source_id']}")
        for entry in not_synced:
            print(f"  not synced: {entry['id']}")
        print("Run with --write-baseline to record current fingerprints; set status/reviewed_at after content review.")

    if args.check and (
        report["changed"] or report["new"] or report["missing"] or report["not_synced"]
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate the decoded TH04 function acceptance ledger.

Each row records an OP, MAINE or ZUN function that a historical replay proved
raw-identical to the original in a ReC98-based build. Those replays needed a
v489 ReC98 snapshot and DIET round trips of the originals under `.analysis/`,
which were deleted; their probes were retired on 2026-12-19, and the
`replay_backend` and evidence columns keep the record. The product itself is
compared with the original by `compare_th04_original_code.py`.

This check keeps the ledger consistent with the boundaries, units and
evidence: a row must own exactly its reviewed boundary and authored unit, and
a decoded-exact row needs its function-scoped raw and producer-scoped
evidence. It never claims packed-file exactness.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "config/th04_decoded_function_acceptance.csv"
HEADER = [
    "boundary_id", "artifact", "segment_identity", "payload_offset", "size",
    "producer_offset", "producer_size", "source", "decoded_state",
    "target_sha256", "replay_backend", "replay_evidence_id", "raw_evidence_id", "notes",
]
ARTIFACTS = {"th04-op", "th04-maine", "th04-zun"}
REQUIRED_PRODUCER_ORACLES = {
    "boundary-ownership", "toolchain-replay", "object-format-integrity",
    "cold-build-determinism", "layout-relocations",
    "cold-aggregate-replay",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def valid_digest(value: str) -> bool:
    return len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def rows(path: Path, expected_header: list[str] | None = None) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if expected_header is not None and reader.fieldnames != expected_header:
            raise ValueError(f"{path.name}: invalid column schema")
        result = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in result):
        raise ValueError(f"{path.name}: malformed CSV row")
    return result


def number(value: str, label: str) -> int:
    try:
        result = int(value, 0)
    except ValueError as error:
        raise ValueError(f"{label}: invalid integer {value!r}") from error
    if result < 0:
        raise ValueError(f"{label}: negative extent")
    return result


def validate(
    entries: list[dict[str, str]],
    boundaries: list[dict[str, str]],
    units: list[dict[str, str]],
    evidence: list[dict[str, str]],
    *,
    root: Path = ROOT,
) -> None:
    """Fail closed on false cross-artifact or packed-file acceptance."""

    boundary_by_id = {row["id"]: row for row in boundaries}
    evidence_by_id = {row["id"]: row for row in evidence}
    exact_boundaries = {
        row["id"] for row in boundaries
        if row["artifact"] in ARTIFACTS
        and row["work_queue"] == "reconstruct"
        and row["accepted_state"] == "exact"
    }
    seen: set[str] = set()
    ranges: dict[str, list[tuple[int, int]]] = {artifact: [] for artifact in ARTIFACTS}
    for entry in entries:
        ident = entry["boundary_id"]
        if ident in seen or ident not in boundary_by_id:
            raise ValueError(f"duplicate or unknown decoded boundary: {ident}")
        seen.add(ident)
        boundary = boundary_by_id[ident]
        artifact = entry["artifact"]
        if artifact not in ARTIFACTS or artifact != boundary["artifact"]:
            raise ValueError(f"{ident}: artifact identity mismatch")
        expected_segment = "com-payload" if artifact == "th04-zun" else "mz-load-module"
        start = number(entry["payload_offset"], ident)
        size = number(entry["size"], ident)
        producer_start = number(entry["producer_offset"], ident)
        producer_size = number(entry["producer_size"], ident)
        if (
            not size or not producer_size
            or entry["segment_identity"] != expected_segment
            or boundary["segment_identity"] != expected_segment
            or start != number(boundary["payload_offset"], ident)
            or size != number(boundary["body_size"], ident)
            or size != number(boundary["body_span"], ident)
            or start < producer_start or start + size > producer_start + producer_size
            or boundary["boundary_state"] != "reviewed"
            or boundary["origin"] != "authored"
            or boundary["work_queue"] != "reconstruct"
        ):
            raise ValueError(f"{ident}: physical decoded ownership mismatch")
        if any(start < end and previous < start + size for previous, end in ranges[artifact]):
            raise ValueError(f"{ident}: overlapping decoded function extent")
        ranges[artifact].append((start, start + size))
        source_name = entry["source"]
        source_path = root / source_name
        if (
            not source_name.startswith("src/")
            or ".." in Path(source_name).parts
            or source_path.is_symlink()
            or not source_path.is_file()
            or not source_path.resolve().is_relative_to((root / "src").resolve())
            or source_name != boundary["source_ref"]
        ):
            raise ValueError(f"{ident}: missing or mismatched maintained source")
        owners = [
            unit for unit in units
            if unit["artifact"] == artifact
            and unit["offset"] and number(unit["offset"], ident) == start
            and number(unit["size"], ident) == size
            and unit["source"] == source_name
        ]
        if len(owners) != 1 or owners[0]["origin"] != "authored":
            raise ValueError(f"{ident}: expected one matching authored unit")
        owner = owners[0]
        if (owner["segment"] != f"{expected_segment}/{boundary['map_segment']}"):
            raise ValueError(f"{ident}: unit segment disagrees with physical boundary")
        if owner["file_offset"] or owner["state"] != "source-present":
            raise ValueError(f"{ident}: decoded owner must not claim packed-file exactness")
        digest = entry["target_sha256"]
        if not valid_digest(digest):
            raise ValueError(f"{ident}: invalid target slice SHA-256")
        if not entry["replay_backend"]:
            raise ValueError(f"{ident}: missing replay backend record")
        evidence_id = entry["replay_evidence_id"]
        if evidence_id not in evidence_by_id or evidence_by_id[evidence_id]["artifact"] != artifact:
            raise ValueError(f"{ident}: missing artifact-local replay evidence")
        state = entry["decoded_state"]
        if state not in {"decoded-exact", "source-present"}:
            raise ValueError(f"{ident}: invalid decoded acceptance state")
        if state == "decoded-exact":
            if boundary["accepted_state"] != "exact" or evidence_id not in owner["evidence_ids"].split(";"):
                raise ValueError(f"{ident}: decoded exact conflicts with existing ledgers")
            raw_id = entry["raw_evidence_id"]
            raw = evidence_by_id.get(raw_id)
            if (
                raw is None or raw["oracle"] != "raw-bytes"
                or raw["artifact"] != artifact or raw["unit_id"] != owner["id"]
                or raw["result"] != "pass" or raw["evidence_class"] != "binary"
                or not raw["extent_start"] or not raw["extent_size"]
                or number(raw["extent_start"], raw_id) != start
                or number(raw["extent_size"], raw_id) != size
                or raw["input_sha256"] != digest or raw["output_sha256"] != digest
                or not all(raw[field] for field in ("location", "tool", "command", "observed_utc"))
            ):
                raise ValueError(f"{ident}: missing exact function-scoped raw evidence")
            supporting = {
                ev["oracle"] for eid in owner["evidence_ids"].split(";")
                if (ev := evidence_by_id.get(eid)) is not None
                and ev["artifact"] == artifact and ev["result"] == "pass"
                and valid_digest(ev["input_sha256"])
                and valid_digest(ev["output_sha256"])
                and ev["extent_start"] and ev["extent_size"]
                and number(ev["extent_start"], eid) == producer_start
                and number(ev["extent_size"], eid) == producer_size
            }
            if not REQUIRED_PRODUCER_ORACLES.issubset(supporting):
                raise ValueError(f"{ident}: missing producer-scoped exact evidence")
        elif boundary["accepted_state"] == "exact":
            raise ValueError(f"{ident}: exact boundary cannot be diagnostic")
        elif entry["raw_evidence_id"]:
            raise ValueError(f"{ident}: diagnostic row cannot claim raw equality")
    if seen & exact_boundaries != exact_boundaries:
        raise ValueError(f"missing decoded-exact boundary rows: {sorted(exact_boundaries - seen)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    entries = rows(LEDGER, HEADER)
    validate(
        entries,
        rows(ROOT / "config/th04_function_boundaries.csv"),
        rows(ROOT / "config/units.csv"),
        rows(ROOT / "config/evidence.csv"),
    )
    print(f"decoded function ledger: PASS ({len(entries)} rows; 3 artifacts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

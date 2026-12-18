#!/usr/bin/env python3
"""Cold-replay maintained TH04 MAIN authored units against the pinned target.

The replay starts from the pinned ReC98 commit only as build scaffolding, overlays
repository-maintained natural source, performs two isolated serial cold builds,
and validates each reviewed extent independently. ReC98 source/status is never
accepted as exact evidence by itself.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib
import uuid

from lib.omf import describe_omf
from lib.pc98 import digest_bytes, digest_file, parse_mz

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "_reference" / "ReC98"
MANIFEST = ROOT / "config" / "th04_main_exact_units.toml"
TARGET = ROOT / ".analysis" / "targets" / "th04" / "main.exe"
REC98_COMPAT = ROOT / "compat" / "rec98"


def run_checked(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    subprocess.run(command, cwd=cwd, env=env, check=True)


def read_units() -> dict[str, dict[str, str]]:
    with (ROOT / "config" / "units.csv").open(newline="", encoding="utf-8") as stream:
        return {row["id"]: row for row in csv.DictReader(stream)}


def integer(value: str) -> int:
    return int(value, 0)


def map_contribution(
    map_path: Path, module: str, segment: str | None = None
) -> tuple[int, int, str]:
    pattern = re.compile(
        r"^\s*([0-9A-F]{4}):([0-9A-F]{4})\s+([0-9A-F]{4})\s+C=CODE\s+.*\bM="
        + re.escape(module)
        + r"(?:\s|$)",
        re.IGNORECASE,
    )
    segment_pattern = (
        re.compile(r"\bS=" + re.escape(segment) + r"(?:\s|$)", re.IGNORECASE)
        if segment
        else None
    )
    matches: list[tuple[int, int, str]] = []
    for line in map_path.read_text(encoding="cp437", errors="replace").splitlines():
        match = pattern.search(line)
        if match and (segment_pattern is None or segment_pattern.search(line)):
            start = int(match.group(1), 16) * 16 + int(match.group(2), 16)
            size = int(match.group(3), 16)
            if size:
                matches.append((start, size, line.strip()))
    qualifier = f" in segment {segment}" if segment else ""
    if len(matches) != 1:
        raise RuntimeError(
            f"expected one map contribution for {module}{qualifier}, got {len(matches)}"
        )
    return matches[0]


def overlapping_relocations(image, start: int, size: int) -> list[int]:
    end = start + size
    return [r.linear for r in image.relocations if r.linear < end and r.linear + 2 > start]


def repo_input_paths(
    entries: list[dict[str, object]],
    splits: list[dict[str, object]],
    build_inserts: list[dict[str, object]],
    scaffold_extractions: list[dict[str, object]] | None = None,
    prebuild_objects: list[dict[str, object]] | None = None,
    source_transforms: list[dict[str, object]] | None = None,
    scaffold_tree_include_rewrites: list[dict[str, object]] | None = None,
) -> list[Path]:
    """Return all live repository inputs that cold replay must freeze once."""

    paths: set[Path] = set()
    for entry in entries:
        if entry.get("repo_source"):
            paths.add(Path(str(entry["repo_source"])))
    for split in splits:
        for key in ("repo_fragment", "repo_wrapper"):
            if split.get(key):
                paths.add(Path(str(split[key])))
    for entry in build_inserts:
        if entry.get("repo_source"):
            paths.add(Path(str(entry["repo_source"])))
    for entry in scaffold_extractions or []:
        if entry.get("template_source"):
            paths.add(Path(str(entry["template_source"])))
    for entry in prebuild_objects or []:
        if entry.get("driver"):
            paths.add(Path(str(entry["driver"])))
        if entry.get("repo_source"):
            paths.add(Path(str(entry["repo_source"])))
        for value in entry.get("repo_inputs", []):
            paths.add(Path(str(value)))
    for entry in source_transforms or []:
        for value in entry.get("repo_inputs", []):
            paths.add(Path(str(value)))
    # A tree rewrite can be the only edge that introduces a new product header.
    # Freeze that header and its transitive src/ closure before materialization;
    # otherwise apply_scaffold_tree_include_rewrites() would silently skip it.
    for entry in scaffold_tree_include_rewrites or []:
        if entry.get("local_header"):
            paths.add(Path(str(entry["local_header"])))
    # Freeze product-owned inputs reached by selected source, including local
    # composite .cpp/.c/.asm includes. The pinned ReC98 archive does not
    # contain these files, so a source-local physical TU must carry its
    # checked-in composition into the cold scaffold.
    pending = list(paths)
    include_pattern = re.compile(rb'^[ \t]*#[ \t]*include[ \t]+"(src/[^"\r\n]+)"', re.MULTILINE)
    product_suffixes = {".c", ".cpp", ".asm", ".h", ".hpp", ".inl"}
    while pending:
        relative = pending.pop()
        if relative.parts[0] != "src":
            continue
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"invalid product source path: {relative}")
        source = ROOT / relative
        if not source.is_file() or source.is_symlink():
            raise FileNotFoundError(source)
        for match in include_pattern.finditer(source.read_bytes()):
            header = Path(match.group(1).decode("ascii"))
            if header.is_absolute() or ".." in header.parts or header.suffix not in product_suffixes:
                raise RuntimeError(f"invalid product include in {relative}: {header}")
            if header not in paths:
                paths.add(header)
                pending.append(header)
    if REC98_COMPAT.is_dir():
        for path in REC98_COMPAT.rglob("*"):
            if path.is_file():
                paths.add(path.relative_to(ROOT))
    return sorted(paths, key=lambda value: value.as_posix())


def materialize_product_headers(
    source_root: Path, snapshot_root: Path, receipt: list[dict[str, object]]
) -> list[dict[str, object]]:
    """Copy frozen product headers into the cold build without consulting live files."""

    copied: list[dict[str, object]] = []
    for item in receipt:
        relative = Path(str(item["path"]))
        if relative.parts[0] != "src" or relative.suffix not in {".h", ".hpp", ".inl"}:
            continue
        frozen = snapshot_root / relative
        destination = source_root / relative
        if destination.exists() or destination.is_symlink():
            raise RuntimeError(f"product header collides with scaffold: {relative}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(frozen, destination)
        if digest_file(destination) != str(item["sha256"]):
            raise RuntimeError(f"product header changed in cold build: {relative}")
        copied.append(item)
    return copied


def materialize_product_sources(
    source_root: Path, snapshot_root: Path, receipt: list[dict[str, object]]
) -> list[dict[str, object]]:
    """Copy frozen local composite sources into the cold scaffold."""

    copied: list[dict[str, object]] = []
    for item in receipt:
        relative = Path(str(item["path"]))
        if relative.parts[0] != "src" or relative.suffix not in {".c", ".cpp", ".asm"}:
            continue
        frozen = snapshot_root / relative
        destination = source_root / relative
        if destination.exists() or destination.is_symlink():
            raise RuntimeError(f"product source collides with scaffold: {relative}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(frozen, destination)
        if digest_file(destination) != str(item["sha256"]):
            raise RuntimeError(f"product source changed in cold build: {relative}")
        copied.append(item)
    return copied


def materialize_repo_snapshot(destination: Path, relative_paths: list[Path]) -> list[dict[str, object]]:
    """Freeze repo-owned build inputs once so both cold builds see identical bytes."""

    receipt: list[dict[str, object]] = []
    for relative in relative_paths:
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"invalid repository snapshot path: {relative}")
        source = ROOT / relative
        if not source.is_file() or source.is_symlink():
            raise FileNotFoundError(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        frozen = source.read_bytes()
        frozen_sha256 = digest_bytes(frozen)
        target.write_bytes(frozen)
        shutil.copystat(source, target, follow_symlinks=False)
        if (
            not source.is_file()
            or source.is_symlink()
            or source.stat().st_size != len(frozen)
            or digest_file(source) != frozen_sha256
        ):
            raise RuntimeError(f"repository input changed while snapshotting: {relative}")
        receipt.append({
            "path": relative.as_posix(),
            "size": len(frozen),
            "sha256": frozen_sha256,
        })
    return receipt


def verify_repo_snapshot(receipt: list[dict[str, object]]) -> None:
    """Fail if any frozen repository input changed while the replay was running."""

    drift: list[str] = []
    for item in receipt:
        path = ROOT / str(item["path"])
        if (
            not path.is_file()
            or path.is_symlink()
            or path.stat().st_size != int(item["size"])
            or digest_file(path) != str(item["sha256"])
        ):
            drift.append(str(item["path"]))
    if drift:
        raise RuntimeError(
            "repository input changed during cold replay: " + ", ".join(drift)
        )


def materialize(revision: str, destination: Path) -> None:
    destination.mkdir(parents=True)
    archive = destination.parent / "source.tar"
    run_checked(["git", "archive", "--format=tar", f"--output={archive}", revision], REFERENCE)
    run_checked(["tar", "-xf", archive, "-C", destination], ROOT)


def materialize_rec98_compat(
    source_root: Path, compat_root: Path | None = None
) -> list[dict[str, object]]:
    """Copy and attest the repository-owned ReC98 forwarding layer."""

    compat_root = REC98_COMPAT if compat_root is None else compat_root
    if not compat_root.is_dir():
        raise FileNotFoundError(compat_root)
    destination_root = source_root / "compat" / "rec98"
    receipt: list[dict[str, object]] = []
    for path in sorted(compat_root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"ReC98 compatibility layer contains a symlink: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(compat_root)
        destination = destination_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        receipt.append(
            {
                "path": str(relative),
                "size": path.stat().st_size,
                "sha256": digest_file(path),
            }
        )
    if not receipt:
        raise RuntimeError("ReC98 compatibility layer is empty")
    return receipt


def resolve_rec98_forwarders(
    source: bytes, compat_root: Path | None = None
) -> tuple[bytes, list[str]]:
    """Resolve only attested one-line compat/rec98 includes for scaffold matching."""

    compat_root = REC98_COMPAT if compat_root is None else compat_root
    used: list[str] = []
    pattern = re.compile(
        rb'(^\s*#include\s+")compat/rec98/([^"\r\n]+)(")', re.MULTILINE
    )

    def replace(match: re.Match[bytes]) -> bytes:
        relative_text = match.group(2).decode("ascii")
        relative = Path(relative_text)
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"invalid ReC98 forwarding path: {relative_text}")
        forwarder = compat_root / relative
        expected = f'#include "{relative.as_posix()}"\n'.encode("ascii")
        if (
            not forwarder.is_file()
            or forwarder.is_symlink()
            or forwarder.read_bytes() != expected
        ):
            raise RuntimeError(f"invalid ReC98 forwarding header: {forwarder}")
        used.append(relative.as_posix())
        return match.group(1) + match.group(2) + match.group(3)

    resolved = pattern.sub(replace, source)
    if not used:
        raise RuntimeError("forwarded fragment does not include compat/rec98")
    return resolved, sorted(set(used))


def rewrite_named_constants_for_scaffold(
    source: bytes, mappings: object, repo_root: Path
) -> tuple[bytes, list[dict[str, object]]]:
    """Replace declared named constants by the scaffold's literal for matching.

    Each mapping names the product header whose `#define NAME VALUE` line
    must exist, so a fragment can only differ from the pinned scaffold by a
    constant with exactly that value.
    """

    if mappings is None:
        return source, []
    if not isinstance(mappings, list) or not mappings:
        raise RuntimeError("scaffold_constant_mappings must be a nonempty list")
    used: list[dict[str, object]] = []
    for mapping in mappings:
        name, value, header = (mapping.get(key) if isinstance(mapping, dict) else None
                               for key in ("local", "scaffold", "header"))
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name)
                or not isinstance(value, str) or not value or not isinstance(header, str)
                or not header.startswith("src/")):
            raise RuntimeError(f"invalid scaffold constant mapping: {mapping!r}")
        definition = re.compile(rb"^#define\s+" + name.encode() + rb"\s+" + re.escape(value.encode()) + rb"\s*$",
                                re.MULTILINE)
        if len(definition.findall((repo_root / header).read_bytes())) != 1:
            raise RuntimeError(f"{header} does not define {name} as {value}")
        source, count = re.subn(rb"\b" + name.encode() + rb"\b", value.encode(), source)
        if not count:
            raise RuntimeError(f"scaffold constant {name} is not used in the fragment")
        used.append({"local": name, "scaffold": value, "header": header, "count": count})
    return source, used


def rewrite_local_includes_for_scaffold(
    source: bytes, mappings: object
) -> tuple[bytes, list[dict[str, object]]]:
    """Rewrite declared product includes only for matching a pinned scaffold."""

    if not isinstance(mappings, list) or not mappings:
        raise RuntimeError("localized fragment requires scaffold_include_mappings")
    used: list[dict[str, object]] = []
    replacements: list[tuple[int, int, bytes]] = []
    selected_occurrences: set[tuple[str, int]] = set()
    for mapping in mappings:
        if not isinstance(mapping, dict):
            raise RuntimeError("scaffold include mapping must be a table")
        local = mapping.get("local")
        scaffold = mapping.get("scaffold")
        occurrence = mapping.get("occurrence")
        if not isinstance(local, str) or not local.startswith("src/"):
            raise RuntimeError(f"invalid local include mapping path: {local!r}")
        if occurrence is not None and (
            not isinstance(occurrence, int) or isinstance(occurrence, bool)
            or occurrence < 1
        ):
            raise RuntimeError(
                f"invalid local include mapping occurrence for {local}: {occurrence!r}"
            )
        if not isinstance(scaffold, list) or not scaffold or not all(
            isinstance(path, str) for path in scaffold
        ):
            raise RuntimeError(f"invalid scaffold include mapping for {local}")
        all_paths = [local, *scaffold]
        for path in all_paths:
            parts = Path(path).parts
            if (
                not path
                or "\\" in path
                or Path(path).is_absolute()
                or ".." in parts
                or "." in parts
            ):
                raise RuntimeError(f"invalid include mapping path: {path!r}")
        if any(path.startswith(("src/", "compat/rec98/")) for path in scaffold):
            raise RuntimeError(f"invalid scaffold include path for {local}")
        marker = f'#include "{local}"'.encode("ascii")
        pattern = re.compile(
            rb"^" + re.escape(marker) + rb"(?P<eol>\r?\n)", re.MULTILINE
        )
        matches = list(pattern.finditer(source))
        if occurrence is None and len(matches) != 1:
            raise RuntimeError(
                f"local include must occur exactly once in localized fragment: {local}"
            )
        if occurrence is not None and occurrence > len(matches):
            raise RuntimeError(
                f"local include occurrence {occurrence} is missing in localized fragment: {local}"
            )
        selected = 1 if occurrence is None else occurrence
        key = (local, selected)
        if key in selected_occurrences:
            raise RuntimeError(
                f"duplicate local include mapping occurrence {selected}: {local}"
            )
        selected_occurrences.add(key)
        match = matches[selected - 1]
        eol = match.group("eol")
        replacement = b"".join(
            f'#include "{path}"'.encode("ascii") + eol for path in scaffold
        )
        replacements.append((match.start(), match.end(), replacement))
        record: dict[str, object] = {"local": local, "scaffold": list(scaffold)}
        if occurrence is not None:
            record["occurrence"] = occurrence
        used.append(record)
    rewritten = source
    for start, end, replacement in sorted(replacements, reverse=True):
        rewritten = rewritten[:start] + replacement + rewritten[end:]
    return rewritten, used


def overlay_sources(
    source_root: Path, entries: list[dict[str, object]],
    repo_root: Path | None = None, compat_root: Path | None = None,
) -> list[dict[str, object]]:
    repo_root = ROOT if repo_root is None else repo_root
    overlays: list[dict[str, object]] = []
    # A localized fragment intentionally changes include-line lengths. Apply it
    # after offset-bound replacements so those replacements are always checked
    # against the pristine pinned scaffold named by their manifest hashes.
    ordered_entries = sorted(
        enumerate(entries),
        key=lambda item: (
            str(item[1].get("source_mode", "overlay")) == "localized-fragment",
            item[0],
        ),
    )
    for _, entry in ordered_entries:
        repo_source = repo_root / str(entry["repo_source"])
        if not repo_source.is_file():
            raise FileNotFoundError(repo_source)
        mode = str(entry.get("source_mode", "overlay"))
        if mode == "overlay":
            destination = source_root / str(entry["overlay_path"])
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo_source, destination)
            overlays.append({"unit_id": entry["id"], "mode": mode, "repo_source": entry["repo_source"], "source_path": entry["overlay_path"], "sha256": digest_file(repo_source)})
        elif mode in {"fragment", "forwarded-fragment", "localized-fragment"}:
            destination = source_root / str(entry["patch_path"])
            maintained_fragment = repo_source.read_bytes()
            forwarded_headers: list[str] = []
            include_mappings: list[dict[str, object]] = []
            if mode == "forwarded-fragment" or b"compat/rec98/" in maintained_fragment:
                scaffold_fragment, forwarded_headers = resolve_rec98_forwarders(
                    maintained_fragment, compat_root=compat_root
                )
            else:
                scaffold_fragment = maintained_fragment
            if mode == "localized-fragment":
                scaffold_fragment, include_mappings = rewrite_local_includes_for_scaffold(
                    scaffold_fragment, entry.get("scaffold_include_mappings")
                )
                scaffold_fragment, constant_mappings = rewrite_named_constants_for_scaffold(
                    scaffold_fragment, entry.get("scaffold_constant_mappings"), repo_root
                )
                include_mappings = [*include_mappings, *constant_mappings]
            original = destination.read_bytes()
            if original.count(scaffold_fragment) != 1:
                raise RuntimeError(f"{entry['id']}: maintained fragment must occur exactly once in {entry['patch_path']}")
            offset = original.index(scaffold_fragment)
            stat = destination.stat()
            replacement = (
                maintained_fragment if mode == "localized-fragment" else scaffold_fragment
            )
            patched = (
                original[:offset]
                + replacement
                + original[offset + len(scaffold_fragment):]
            )
            destination.write_bytes(patched)
            os.utime(destination, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            if mode != "localized-fragment" and patched != original:
                raise RuntimeError(f"{entry['id']}: identity fragment unexpectedly changed scaffold bytes")
            overlays.append(
                {
                    "unit_id": entry["id"],
                    "mode": mode,
                    "repo_source": entry["repo_source"],
                    "source_path": entry["patch_path"],
                    "fragment_offset": offset,
                    "fragment_size": len(scaffold_fragment),
                    "maintained_fragment_size": len(maintained_fragment),
                    "sha256": digest_file(repo_source),
                    "resolved_fragment_sha256": digest_bytes(scaffold_fragment),
                    "scaffold_fragment_sha256": digest_bytes(scaffold_fragment),
                    "forwarded_headers": forwarded_headers,
                    "scaffold_include_mappings": include_mappings,
                    "scaffold_sha256": digest_bytes(original),
                    "patched_scaffold_sha256": digest_bytes(patched),
                }
            )
        elif mode == "replace":
            destination = source_root / str(entry["patch_path"])
            replacement = repo_source.read_bytes()
            original = destination.read_bytes()
            expected_scaffold = str(entry["scaffold_sha256"])
            if digest_bytes(original) != expected_scaffold:
                raise RuntimeError(
                    f"{entry['id']}: scaffold SHA-256 drift in {entry['patch_path']}"
                )
            offset = int(entry["replace_offset"])
            match_size = int(entry["replace_size"])
            if offset < 0 or match_size <= 0 or offset + match_size > len(original):
                raise RuntimeError(f"{entry['id']}: replacement extent escapes scaffold")
            matched = original[offset:offset + match_size]
            expected_match = str(entry["replace_sha256"])
            if digest_bytes(matched) != expected_match:
                raise RuntimeError(f"{entry['id']}: replacement source span SHA-256 mismatch")
            stat = destination.stat()
            patched = original[:offset] + replacement + original[offset + match_size:]
            destination.write_bytes(patched)
            os.utime(destination, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            overlays.append(
                {
                    "unit_id": entry["id"],
                    "mode": mode,
                    "repo_source": entry["repo_source"],
                    "source_path": entry["patch_path"],
                    "replace_offset": offset,
                    "replace_size": match_size,
                    "replace_sha256": expected_match,
                    "replacement_size": len(replacement),
                    "replacement_sha256": digest_file(repo_source),
                    "scaffold_sha256": expected_scaffold,
                    "patched_scaffold_sha256": digest_bytes(patched),
                }
            )
        else:
            raise RuntimeError(f"{entry['id']}: unknown source_mode {mode!r}")
    return overlays


def apply_scaffold_header_rewrites(
    source_root: Path,
    rewrites: list[dict[str, object]],
    product_headers: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Point attested TH04 scaffold headers at a selected product-owned header."""

    available = {str(item["path"]) for item in product_headers}
    receipts: list[dict[str, object]] = []
    for entry in rewrites:
        local_header = str(entry["local_header"])
        if local_header not in available:
            continue
        scaffold_path = str(entry["scaffold_path"])
        old_include = str(entry["old_include"])
        if not scaffold_path.startswith("th04/"):
            raise RuntimeError(
                f"{entry['id']}: scaffold header rewrite must stay within th04/"
            )
        if not local_header.startswith("src/"):
            raise RuntimeError(f"{entry['id']}: local header must stay within src/")
        for path in (scaffold_path, old_include, local_header):
            if (
                not path
                or "\\" in path
                or Path(path).is_absolute()
                or ".." in Path(path).parts
                or "." in Path(path).parts
            ):
                raise RuntimeError(f"{entry['id']}: invalid include rewrite path {path!r}")
        destination = source_root / scaffold_path
        original = destination.read_bytes()
        if entry.get("scaffold_sha256_any"):
            expected_sha256s = [str(value) for value in entry["scaffold_sha256_any"]]
        else:
            expected_sha256s = [str(entry["scaffold_sha256"])]
        actual_sha256 = digest_bytes(original)
        if actual_sha256 not in expected_sha256s:
            raise RuntimeError(
                f"{entry['id']}: scaffold SHA-256 drift in {scaffold_path}"
            )
        old_line = f'#include "{old_include}"\n'.encode("ascii")
        new_line = f'#include "{local_header}"\n'.encode("ascii")
        old_count = original.count(old_line)
        local_count = original.count(new_line)
        if old_count == 1 and local_count == 0:
            action = "rewritten"
            patched = original.replace(old_line, new_line, 1)
        elif old_count == 0 and local_count == 1:
            action = "already-local"
            patched = original
        else:
            raise RuntimeError(
                f"{entry['id']}: expected exactly one old or local include in "
                f"{scaffold_path}"
            )
        stat = destination.stat()
        destination.write_bytes(patched)
        os.utime(destination, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        receipts.append(
            {
                "id": entry["id"],
                "scaffold_path": scaffold_path,
                "old_include": old_include,
                "local_header": local_header,
                "action": action,
                "scaffold_sha256": actual_sha256,
                "accepted_scaffold_sha256s": expected_sha256s,
                "patched_scaffold_sha256": digest_bytes(patched),
            }
        )
    return receipts


def apply_scaffold_tree_include_rewrites(
    source_root: Path,
    rewrites: list[dict[str, object]],
    product_headers: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Rewrite one exact include line across the pinned TH04 scaffold tree."""

    available = {str(item["path"]) for item in product_headers}
    receipts: list[dict[str, object]] = []
    source_suffixes = {".c", ".cpp", ".h", ".hpp", ".inl"}
    for entry in rewrites:
        local_header = str(entry["local_header"])
        if local_header not in available:
            continue
        tree_root = str(entry.get("tree_root", "th04"))
        old_include = str(entry["old_include"])
        if tree_root != "th04":
            raise RuntimeError(f"{entry['id']}: scaffold tree rewrite must use th04")
        if not local_header.startswith("src/"):
            raise RuntimeError(f"{entry['id']}: local header must stay within src/")
        for path in (old_include, local_header):
            if (
                not path
                or "\\" in path
                or Path(path).is_absolute()
                or ".." in Path(path).parts
                or "." in Path(path).parts
            ):
                raise RuntimeError(f"{entry['id']}: invalid include rewrite path {path!r}")
        old_line = f'#include "{old_include}"\n'.encode("ascii")
        new_line = f'#include "{local_header}"\n'.encode("ascii")
        files: list[dict[str, object]] = []
        occurrence_count = 0
        for destination in sorted((source_root / tree_root).rglob("*")):
            if not destination.is_file() or destination.suffix.lower() not in source_suffixes:
                continue
            original = destination.read_bytes()
            count = original.count(old_line)
            if not count:
                continue
            stat = destination.stat()
            patched = original.replace(old_line, new_line)
            destination.write_bytes(patched)
            os.utime(destination, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            occurrence_count += count
            files.append(
                {
                    "path": destination.relative_to(source_root).as_posix(),
                    "occurrences": count,
                    "scaffold_sha256": digest_bytes(original),
                    "patched_scaffold_sha256": digest_bytes(patched),
                }
            )
        minimum_count = int(entry.get("minimum_count", 1))
        if occurrence_count < minimum_count:
            raise RuntimeError(
                f"{entry['id']}: expected at least {minimum_count} include rewrites, "
                f"got {occurrence_count}"
            )
        receipts.append(
            {
                "id": entry["id"],
                "tree_root": tree_root,
                "old_include": old_include,
                "local_header": local_header,
                "occurrences": occurrence_count,
                "files": files,
            }
        )
    return receipts


def apply_scaffold_source_include_rewrites(
    source_root: Path,
    rewrites: list[dict[str, object]],
    selected_ids: set[str],
) -> list[dict[str, object]]:
    """Adapt local composite includes to the pinned scaffold spelling.

    Product-owned composite translation units intentionally include other
    product sources by their checked-in ``src/`` paths.  The exact replay
    scaffold still names those physical inputs with their historical
    ``th04/`` paths, and some later hash-bound source transforms anchor on
    that spelling.  This replay-only adapter changes include text in the
    overlaid scaffold copy; it never edits the maintained product source.
    """

    receipts: list[dict[str, object]] = []
    for entry in rewrites:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        active = sorted(triggers & selected_ids)
        if not active:
            continue
        rewrite_id = str(entry["id"])
        scaffold_path = str(entry["scaffold_path"])
        if not scaffold_path.startswith("th04/"):
            raise RuntimeError(
                f"{rewrite_id}: scaffold source rewrite must stay within th04/"
            )
        destination = source_root / scaffold_path
        if not destination.is_file() or destination.is_symlink():
            raise FileNotFoundError(destination)
        original = destination.read_bytes()
        patched = original
        pair_receipts: list[dict[str, object]] = []
        pairs = entry.get("pairs", [])
        if not pairs:
            raise RuntimeError(f"{rewrite_id}: source include pair list is empty")
        for index, pair in enumerate(pairs):
            if not isinstance(pair, list) or len(pair) != 2:
                raise RuntimeError(f"{rewrite_id}: pair {index} must be [scaffold, local]")
            scaffold_include, local_include = (str(value) for value in pair)
            for path in (scaffold_include, local_include):
                parsed = Path(path)
                if (
                    not path
                    or "\\" in path
                    or parsed.is_absolute()
                    or ".." in parsed.parts
                    or "." in parsed.parts
                ):
                    raise RuntimeError(f"{rewrite_id}: invalid include path {path!r}")
            old_line = f'#include "{local_include}"\n'.encode("ascii")
            new_line = f'#include "{scaffold_include}"\n'.encode("ascii")
            count = patched.count(old_line)
            expected_count = int(entry.get("expected_count", 1))
            if count != expected_count:
                raise RuntimeError(
                    f"{rewrite_id}/pair-{index}: expected {expected_count} local include(s), got {count}"
                )
            patched = patched.replace(old_line, new_line)
            pair_receipts.append(
                {
                    "scaffold_include": scaffold_include,
                    "local_include": local_include,
                    "count": count,
                    "local_line_sha256": digest_bytes(old_line),
                    "scaffold_line_sha256": digest_bytes(new_line),
                }
            )
        stat = destination.stat()
        destination.write_bytes(patched)
        os.utime(destination, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        receipts.append(
            {
                "id": rewrite_id,
                "trigger_units": active,
                "scaffold_path": scaffold_path,
                "original_sha256": digest_bytes(original),
                "patched_sha256": digest_bytes(patched),
                "pairs": pair_receipts,
            }
        )
    return receipts


def apply_scaffold_extractions(
    source_root: Path,
    extractions: list[dict[str, object]],
    selected_ids: set[str],
    repo_root: Path | None = None,
) -> list[dict[str, object]]:
    """Materialize hash-bound Oracle-only source spans from the pinned scaffold.

    The generated file remains replay plumbing: it is derived from the pinned
    reference source, is never accepted as repository product source, and owns
    no reconstruction credit by itself.  Each extraction binds the complete
    scaffold, the extracted span, a checked-in wrapper template, and any
    symbol-only text adaptations needed after separating OMF producers.
    """

    repo_root = ROOT if repo_root is None else repo_root
    receipts: list[dict[str, object]] = []
    for entry in extractions:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        active = sorted(triggers & selected_ids)
        if not active:
            continue
        extraction_id = str(entry["id"])
        scaffold = source_root / str(entry["scaffold_path"])
        original = scaffold.read_bytes()
        actual_scaffold = digest_bytes(original)
        allowed_raw = entry.get("scaffold_sha256_any")
        allowed = (
            [str(value) for value in allowed_raw]
            if allowed_raw is not None
            else [str(entry["scaffold_sha256"])]
        )
        if not allowed or actual_scaffold not in allowed:
            raise RuntimeError(
                f"{extraction_id}: scaffold SHA-256 drift in {entry['scaffold_path']}"
            )
        encoding = str(entry.get("encoding", "utf-8"))
        text = original.decode(encoding)
        start_anchor = str(entry["start"])
        end_anchor = str(entry["end"])
        if text.count(start_anchor) != 1 or text.count(end_anchor) != 1:
            raise RuntimeError(
                f"{extraction_id}: extraction anchors are not unique"
            )
        start = text.index(start_anchor)
        end = text.index(end_anchor, start) + len(end_anchor)
        extracted = text[start:end]
        extracted_bytes = extracted.encode(encoding)
        expected_span = str(entry["span_sha256"])
        if digest_bytes(extracted_bytes) != expected_span:
            raise RuntimeError(f"{extraction_id}: extracted span SHA-256 mismatch")

        replacement_receipts: list[dict[str, object]] = []
        adapted = extracted
        for index, replacement in enumerate(entry.get("replacements", [])):
            old = str(replacement["old"])
            new = str(replacement["new"])
            expected_count = int(replacement.get("expected_count", 1))
            count = adapted.count(old)
            if count != expected_count:
                raise RuntimeError(
                    f"{extraction_id}/replacement-{index}: expected "
                    f"{expected_count} match(es), got {count}"
                )
            adapted = adapted.replace(old, new)
            replacement_receipts.append({
                "index": index,
                "count": count,
                "old_sha256": digest_bytes(old.encode(encoding)),
                "new_sha256": digest_bytes(new.encode(encoding)),
            })

        template_path = repo_root / str(entry["template_source"])
        if not template_path.is_file() or template_path.is_symlink():
            raise FileNotFoundError(template_path)
        template = template_path.read_text(encoding=encoding)
        line_endings = str(entry.get("template_line_endings", "preserve"))
        if line_endings == "crlf":
            template = template.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
        elif line_endings != "preserve":
            raise RuntimeError(
                f"{extraction_id}: unsupported template_line_endings {line_endings!r}"
            )
        placeholder = str(entry.get("placeholder", "{{EXTRACTED_SPAN}}"))
        if template.count(placeholder) != 1:
            raise RuntimeError(
                f"{extraction_id}: template must contain one extraction placeholder"
            )
        generated = template.replace(placeholder, adapted, 1).encode(encoding)
        output = source_root / str(entry["output_path"])
        if output.exists():
            raise RuntimeError(f"{extraction_id}: output already exists: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(generated)
        receipts.append({
            "id": extraction_id,
            "trigger_units": active,
            "scaffold_path": str(entry["scaffold_path"]),
            "scaffold_sha256": actual_scaffold,
            "allowed_scaffold_sha256": allowed,
            "span_offset": start,
            "span_size": len(extracted_bytes),
            "span_sha256": expected_span,
            "adapted_span_sha256": digest_bytes(adapted.encode(encoding)),
            "replacements": replacement_receipts,
            "template_source": str(entry["template_source"]),
            "template_sha256": digest_file(template_path),
            "output_path": str(entry["output_path"]),
            "output_sha256": digest_bytes(generated),
        })
    return receipts


def apply_source_splits(
    source_root: Path,
    splits: list[dict[str, object]],
    selected_ids: set[str],
    repo_root: Path | None = None,
) -> list[dict[str, object]]:
    """Apply exact source/TU splits that are triggered by selected units.

    Every split removes one checked-in fragment from one pinned scaffold source,
    materializes that exact fragment as an extra translation-unit dependency,
    copies a checked-in wrapper, and inserts the wrapper immediately after a
    unique build-graph anchor.  The source removal must be unique; `suffix`
    mode additionally requires the fragment to end the scaffold file.
    """

    repo_root = ROOT if repo_root is None else repo_root
    receipts: list[dict[str, object]] = []
    for split in splits:
        triggers = {str(value) for value in split.get("trigger_units", [])}
        if not (triggers & selected_ids):
            continue
        split_id = str(split["id"])
        fragment_path = repo_root / str(split["repo_fragment"])
        wrapper_path = repo_root / str(split["repo_wrapper"])
        if not fragment_path.is_file() or not wrapper_path.is_file():
            raise FileNotFoundError(
                fragment_path if not fragment_path.is_file() else wrapper_path
            )

        scaffold = source_root / str(split["scaffold_path"])
        original = scaffold.read_bytes()
        fragment = fragment_path.read_bytes()
        if original.count(fragment) != 1:
            raise RuntimeError(
                f"{split_id}: split fragment must occur exactly once in "
                f"{split['scaffold_path']}"
            )
        offset = original.index(fragment)
        remove_mode = str(split.get("remove_mode", "unique"))
        if remove_mode == "suffix":
            if offset + len(fragment) != len(original):
                raise RuntimeError(f"{split_id}: split fragment is not the scaffold suffix")
        elif remove_mode != "unique":
            raise RuntimeError(f"{split_id}: unknown remove_mode {remove_mode!r}")
        stat = scaffold.stat()
        truncated = original[:offset] + original[offset + len(fragment):]
        scaffold.write_bytes(truncated)
        os.utime(scaffold, ns=(stat.st_atime_ns, stat.st_mtime_ns))

        fragment_overlay = source_root / str(split["fragment_overlay_path"])
        fragment_overlay.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fragment_path, fragment_overlay)
        wrapper_overlay = source_root / str(split["wrapper_overlay_path"])
        wrapper_overlay.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(wrapper_path, wrapper_overlay)

        build_file = source_root / str(split["build_file"])
        build_text = build_file.read_text(encoding="utf-8")
        build_anchor = str(split["build_anchor"])
        build_insert = str(split["build_insert"])
        if build_text.count(build_anchor) != 1:
            raise RuntimeError(
                f"{split_id}: expected one build anchor in {split['build_file']}, "
                f"got {build_text.count(build_anchor)}"
            )
        patched_build = build_text.replace(
            build_anchor, build_anchor + build_insert, 1
        )
        build_file.write_text(patched_build, encoding="utf-8")
        receipts.append(
            {
                "id": split_id,
                "trigger_units": sorted(triggers & selected_ids),
                "scaffold_path": str(split["scaffold_path"]),
                "scaffold_original_sha256": digest_bytes(original),
                "scaffold_truncated_sha256": digest_bytes(truncated),
                "fragment_offset": offset,
                "fragment_size": len(fragment),
                "repo_fragment": str(split["repo_fragment"]),
                "fragment_sha256": digest_file(fragment_path),
                "fragment_overlay_path": str(split["fragment_overlay_path"]),
                "repo_wrapper": str(split["repo_wrapper"]),
                "wrapper_sha256": digest_file(wrapper_path),
                "wrapper_overlay_path": str(split["wrapper_overlay_path"]),
                "build_file": str(split["build_file"]),
                "build_anchor": build_anchor,
                "build_insert": build_insert,
                "build_file_sha256": digest_file(build_file),
            }
        )
    return receipts


def apply_build_inserts(
    source_root: Path,
    inserts: list[dict[str, object]],
    selected_ids: set[str],
    repo_root: Path | None = None,
) -> list[dict[str, object]]:
    """Materialize checked-in build inputs at one fail-closed build anchor."""

    repo_root = ROOT if repo_root is None else repo_root
    receipts: list[dict[str, object]] = []
    for entry in inserts:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        if not (triggers & selected_ids):
            continue
        insert_id = str(entry["id"])
        repo_source = repo_root / str(entry["repo_source"])
        if not repo_source.is_file() or repo_source.is_symlink():
            raise FileNotFoundError(repo_source)
        overlay = source_root / str(entry["overlay_path"])
        overlay.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo_source, overlay)
        build_file = source_root / str(entry["build_file"])
        original = build_file.read_text(encoding="utf-8")
        anchor = str(entry["build_anchor"])
        insertion = str(entry["build_insert"])
        count = original.count(anchor)
        if count != 1:
            raise RuntimeError(
                f"{insert_id}: expected one build anchor in {entry['build_file']}, got {count}"
            )
        if insertion in original:
            raise RuntimeError(f"{insert_id}: build insertion already exists in scaffold")
        patched = original.replace(anchor, anchor + insertion, 1)
        build_file.write_text(patched, encoding="utf-8")
        receipts.append({
            "id": insert_id,
            "trigger_units": sorted(triggers & selected_ids),
            "repo_source": str(entry["repo_source"]),
            "source_sha256": digest_file(repo_source),
            "overlay_path": str(entry["overlay_path"]),
            "build_file": str(entry["build_file"]),
            "build_file_original_sha256": digest_bytes(original.encode("utf-8")),
            "build_file_patched_sha256": digest_file(build_file),
            "build_anchor": anchor,
            "build_insert": insertion,
        })
    return receipts


def apply_build_replacements(
    source_root: Path,
    replacements: list[dict[str, object]],
    selected_ids: set[str],
) -> list[dict[str, object]]:
    """Replace one exact build-graph fragment at a fail-closed unique anchor."""

    receipts: list[dict[str, object]] = []
    for entry in replacements:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        if not (triggers & selected_ids):
            continue
        replacement_id = str(entry["id"])
        build_file = source_root / str(entry["build_file"])
        original = build_file.read_text(encoding="utf-8")
        anchor = str(entry["build_anchor"])
        replacement = str(entry["build_replacement"])
        count = original.count(anchor)
        if count != 1:
            raise RuntimeError(
                f"{replacement_id}: expected one build anchor in "
                f"{entry['build_file']}, got {count}"
            )
        if replacement == anchor:
            raise RuntimeError(f"{replacement_id}: replacement must differ from anchor")
        outside_anchor = original.replace(anchor, "", 1)
        if replacement in outside_anchor:
            raise RuntimeError(
                f"{replacement_id}: build replacement already exists outside anchor"
            )
        patched = original.replace(anchor, replacement, 1)
        build_file.write_text(patched, encoding="utf-8")
        receipts.append({
            "id": replacement_id,
            "trigger_units": sorted(triggers & selected_ids),
            "build_file": str(entry["build_file"]),
            "build_file_original_sha256": digest_bytes(original.encode("utf-8")),
            "build_file_patched_sha256": digest_file(build_file),
            "build_anchor": anchor,
            "build_replacement": replacement,
        })
    return receipts



def apply_source_transforms(
    source_root: Path,
    transforms: list[dict[str, object]],
    selected_ids: set[str],
) -> list[dict[str, object]]:
    """Apply fail-closed text transforms to one pinned scaffold source."""

    receipts: list[dict[str, object]] = []
    for entry in transforms:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        active = sorted(triggers & selected_ids)
        if not active:
            continue
        transform_id = str(entry["id"])
        path = source_root / str(entry["patch_path"])
        original = path.read_bytes()
        actual_scaffold = digest_bytes(original)
        allowed_scaffolds_raw = entry.get("scaffold_sha256_any")
        if allowed_scaffolds_raw is None:
            allowed_scaffolds = [str(entry["scaffold_sha256"])]
        else:
            allowed_scaffolds = [str(value) for value in allowed_scaffolds_raw]
            if not allowed_scaffolds:
                raise RuntimeError(f"{transform_id}: scaffold SHA-256 allowlist is empty")
        if actual_scaffold not in allowed_scaffolds:
            raise RuntimeError(f"{transform_id}: scaffold SHA-256 drift in {entry['patch_path']}")
        encoding = str(entry.get("encoding", "utf-8"))
        text = original.decode(encoding)
        op_receipts: list[dict[str, object]] = []
        for index, op in enumerate(entry.get("ops", [])):
            kind = str(op["kind"])
            op_id = str(op.get("id", f"op-{index}"))
            if kind == "replace":
                old = str(op["old"])
                new = str(op["new"])
                expected_count = int(op.get("expected_count", 1))
                count = text.count(old)
                if count != expected_count:
                    raise RuntimeError(
                        f"{transform_id}/{op_id}: expected {expected_count} replacement match(es), got {count}"
                    )
                text = text.replace(old, new)
                op_receipts.append({
                    "id": op_id, "kind": kind, "count": count,
                    "old_sha256": digest_bytes(old.encode(encoding)),
                    "new_sha256": digest_bytes(new.encode(encoding)),
                })
            elif kind == "replace_optional":
                old = str(op["old"])
                new = str(op["new"])
                count = text.count(old)
                if count not in {0, 1}:
                    raise RuntimeError(
                        f"{transform_id}/{op_id}: optional replacement expected zero or one match, got {count}"
                    )
                if count:
                    text = text.replace(old, new, 1)
                op_receipts.append({
                    "id": op_id, "kind": kind, "count": count,
                    "old_sha256": digest_bytes(old.encode(encoding)),
                    "new_sha256": digest_bytes(new.encode(encoding)),
                })
            elif kind == "insert_before":
                anchor_text = str(op["anchor"])
                insertion = str(op["text"])
                count = text.count(anchor_text)
                if count != 1:
                    raise RuntimeError(
                        f"{transform_id}/{op_id}: expected one insertion anchor, got {count}"
                    )
                text = text.replace(anchor_text, insertion + anchor_text, 1)
                op_receipts.append({
                    "id": op_id, "kind": kind,
                    "anchor_sha256": digest_bytes(anchor_text.encode(encoding)),
                    "text_sha256": digest_bytes(insertion.encode(encoding)),
                })
            elif kind == "remove_between":
                start_anchor = str(op["start"])
                end_anchor = str(op["end"])
                if text.count(start_anchor) != 1 or text.count(end_anchor) != 1:
                    raise RuntimeError(f"{transform_id}/{op_id}: source-span anchors are not unique")
                start = text.index(start_anchor)
                end = text.index(end_anchor, start) + len(end_anchor)
                removed = text[start:end]
                removed_digest = digest_bytes(removed.encode(encoding))
                expected_removed = op.get("removed_sha256")
                expected_removed_any = op.get("removed_sha256_any")
                if expected_removed is not None and expected_removed_any is not None:
                    raise RuntimeError(
                        f"{transform_id}/{op_id}: configure only one removed source-span hash form"
                    )
                if expected_removed_any is not None:
                    accepted_removed = {str(value) for value in expected_removed_any}
                    if not accepted_removed or removed_digest not in accepted_removed:
                        raise RuntimeError(
                            f"{transform_id}/{op_id}: removed source-span SHA-256 mismatch"
                        )
                elif expected_removed is not None and removed_digest != str(expected_removed):
                    raise RuntimeError(f"{transform_id}/{op_id}: removed source-span SHA-256 mismatch")
                replacement = str(op.get("replacement", ""))
                text = text[:start] + replacement + text[end:]
                op_receipts.append({
                    "id": op_id, "kind": kind,
                    "removed_size": len(removed.encode(encoding)),
                    "removed_sha256": removed_digest,
                    "replacement_sha256": digest_bytes(replacement.encode(encoding)),
                })
            else:
                raise RuntimeError(f"{transform_id}/{op_id}: unknown source transform kind {kind!r}")
        patched = text.encode(encoding)
        expected_patched = entry.get("patched_sha256")
        if expected_patched is not None and digest_bytes(patched) != str(expected_patched):
            raise RuntimeError(f"{transform_id}: patched scaffold SHA-256 mismatch")
        stat = path.stat()
        path.write_bytes(patched)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        receipts.append({
            "id": transform_id,
            "trigger_units": active,
            "patch_path": str(entry["patch_path"]),
            "encoding": encoding,
            "scaffold_sha256": actual_scaffold,
            "allowed_scaffold_sha256": allowed_scaffolds,
            "patched_sha256": digest_bytes(patched),
            "ops": op_receipts,
        })
    return receipts

def apply_prebuild_objects(
    source_root: Path,
    prebuild_objects: list[dict[str, object]],
    selected_ids: set[str],
    repo_root: Path | None = None,
) -> list[dict[str, object]]:
    """Generate declared OMF objects from frozen cold-tree source before Tup."""

    repo_root = ROOT if repo_root is None else repo_root
    receipts: list[dict[str, object]] = []

    def relative_path(value: object, field: str) -> Path:
        path = Path(str(value))
        if path.is_absolute() or ".." in path.parts:
            raise RuntimeError(f"prebuild {field} must stay relative: {path}")
        return path

    for entry in prebuild_objects:
        triggers = {str(value) for value in entry.get("trigger_units", [])}
        active = sorted(triggers & selected_ids)
        if not active:
            continue
        prebuild_id = str(entry["id"])
        driver_rel = relative_path(entry["driver"], "driver")
        source_rel = relative_path(entry["source_path"], "source_path")
        output_rel = relative_path(entry["output_path"], "output_path")
        receipt_rel = relative_path(entry["receipt_path"], "receipt_path")
        repo_source_rel = (
            relative_path(entry["repo_source"], "repo_source")
            if entry.get("repo_source") is not None
            else None
        )
        live_driver = ROOT / driver_rel
        frozen_driver = repo_root / driver_rel
        if not live_driver.is_file() or live_driver.is_symlink():
            raise FileNotFoundError(live_driver)
        if not frozen_driver.is_file() or frozen_driver.is_symlink():
            raise FileNotFoundError(frozen_driver)
        live_driver_sha = digest_file(live_driver)
        if live_driver_sha != digest_file(frozen_driver):
            raise RuntimeError(f"{prebuild_id}: prebuild driver drift during replay")
        frozen_inputs: list[dict[str, object]] = []
        for value in entry.get("repo_inputs", []):
            relative = relative_path(value, "repo_inputs")
            live = ROOT / relative
            frozen = repo_root / relative
            if not live.is_file() or live.is_symlink():
                raise FileNotFoundError(live)
            if not frozen.is_file() or frozen.is_symlink():
                raise FileNotFoundError(frozen)
            live_sha = digest_file(live)
            if live_sha != digest_file(frozen):
                raise RuntimeError(
                    f"{prebuild_id}: prebuild repository input drift: {relative}"
                )
            frozen_inputs.append({"path": relative.as_posix(), "sha256": live_sha})
        source = source_root / source_rel
        materialized_repo_source: dict[str, object] | None = None
        if repo_source_rel is not None:
            live_repo_source = ROOT / repo_source_rel
            frozen_repo_source = repo_root / repo_source_rel
            if not live_repo_source.is_file() or live_repo_source.is_symlink():
                raise FileNotFoundError(live_repo_source)
            if not frozen_repo_source.is_file() or frozen_repo_source.is_symlink():
                raise FileNotFoundError(frozen_repo_source)
            live_repo_source_sha = digest_file(live_repo_source)
            if live_repo_source_sha != digest_file(frozen_repo_source):
                raise RuntimeError(
                    f"{prebuild_id}: prebuild repository source drift: {repo_source_rel}"
                )
            if source.exists():
                raise RuntimeError(
                    f"{prebuild_id}: prebuild source path already exists: {source_rel}"
                )
            source.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(frozen_repo_source, source)
            materialized_repo_source = {
                "path": repo_source_rel.as_posix(),
                "sha256": live_repo_source_sha,
            }
        if not source.is_file() or source.is_symlink():
            raise FileNotFoundError(source)
        source_include_rewrite_receipts: list[dict[str, object]] = []
        if entry.get("source_include_rewrites"):
            source_include_rewrite_receipts = apply_scaffold_source_include_rewrites(
                source_root,
                [
                    {
                        "id": f"{prebuild_id}-source-includes",
                        "trigger_units": active,
                        "scaffold_path": source_rel.as_posix(),
                        "pairs": entry["source_include_rewrites"],
                    }
                ],
                set(active),
            )
        output = source_root / output_rel
        driver_receipt = source_root / receipt_rel
        output.parent.mkdir(parents=True, exist_ok=True)
        driver_receipt.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            output.unlink()
        if driver_receipt.exists():
            driver_receipt.unlink()
        command = [
            sys.executable,
            str(live_driver),
            "--source-root", str(source_root),
            "--source", source_rel.as_posix(),
            "--output", output_rel.as_posix(),
            "--receipt", receipt_rel.as_posix(),
        ]
        if entry.get("game") is not None:
            command.extend(["--game", str(int(entry["game"]))])
        completed = subprocess.run(
            command,
            cwd=ROOT,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if completed.returncode:
            raise RuntimeError(
                f"{prebuild_id}: prebuild driver failed ({completed.returncode})\n"
                f"{completed.stdout}"
            )
        if not output.is_file() or output.is_symlink():
            raise RuntimeError(f"{prebuild_id}: driver produced no regular object")
        if not driver_receipt.is_file() or driver_receipt.is_symlink():
            raise RuntimeError(f"{prebuild_id}: driver produced no regular receipt")
        omf = describe_omf(output.read_bytes())
        payload = json.loads(driver_receipt.read_text(encoding="utf-8"))
        if not omf["valid"]:
            raise RuntimeError(f"{prebuild_id}: generated object is not valid OMF")
        if str(payload.get("source")) != source_rel.as_posix():
            raise RuntimeError(f"{prebuild_id}: driver receipt source mismatch")
        if str(payload.get("output")) != output_rel.as_posix():
            raise RuntimeError(f"{prebuild_id}: driver receipt output mismatch")
        if str(payload.get("source_sha256")) != digest_file(source):
            raise RuntimeError(f"{prebuild_id}: driver receipt source digest mismatch")
        if str(payload.get("object_sha256")) != digest_file(output):
            raise RuntimeError(f"{prebuild_id}: driver receipt object digest mismatch")
        receipts.append({
            "id": prebuild_id,
            "trigger_units": active,
            "driver": driver_rel.as_posix(),
            "driver_sha256": live_driver_sha,
            "repo_source": materialized_repo_source,
            "repo_inputs": frozen_inputs,
            "source_path": source_rel.as_posix(),
            "source_sha256": digest_file(source),
            "source_include_rewrites": source_include_rewrite_receipts,
            "output_path": output_rel.as_posix(),
            "object_sha256": digest_file(output),
            "object_normalized_sha256": omf["dependency_timestamp_normalized_sha256"],
            "receipt_path": receipt_rel.as_posix(),
            "receipt_sha256": digest_file(driver_receipt),
            "driver_stdout_sha256": digest_bytes(completed.stdout.encode("utf-8")),
        })
    return receipts


def build(source: Path, log: Path) -> None:
    prefix = ROOT / ".analysis" / "toolchain" / "wineprefix"
    environment = os.environ.copy()
    environment.update(
        {
            "WINEPREFIX": str(prefix),
            "WINEDEBUG": "-all",
            "MSDOS_PATH": r"C:\TC4\BIN",
        }
    )
    windows_command = (
        r"set PATH=C:\TASM50\BIN;C:\TC4\BIN;%PATH%"
        r"&&set PROCESSOR_ARCHITECTURE=AMD64"
        r"&&set PROCESSOR_ARCHITEW6432=AMD64"
        r"&&build.bat"
    )
    with log.open("wb") as stream:
        subprocess.run(
            ["wine", "cmd", "/d", "/c", windows_command],
            cwd=source,
            env=environment,
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=True,
        )


def inspect_zero_code_objects(source: Path, paths: list[str]) -> list[dict[str, object]]:
    """Validate auxiliary OMF layout objects that must emit no data/code bytes."""

    results: list[dict[str, object]] = []
    for relative in paths:
        path = source / relative
        omf = describe_omf(path.read_bytes())
        counts = dict(omf.get("record_counts", {}))
        ledata_count = int(counts.get("LEDATA", 0)) + int(counts.get("LEDATA32", 0))
        segdef_count = int(counts.get("SEGDEF", 0)) + int(counts.get("SEGDEF32", 0))
        results.append({
            "path": relative,
            "valid": bool(omf["valid"]),
            "sha256": omf["sha256"],
            "normalized_sha256": omf["dependency_timestamp_normalized_sha256"],
            "ledata_count": ledata_count,
            "segdef_count": segdef_count,
            "zero_code": bool(omf["valid"]) and ledata_count == 0 and segdef_count > 0,
        })
    return results


def resolved_auxiliary_objects(
    entry: dict[str, object], selected_ids: set[str]
) -> list[str]:
    """Resolve trigger-scoped replay-only OMF producers without weakening validation."""

    def checked_override(value: object, label: str) -> list[str]:
        if not isinstance(value, list) or not value:
            raise RuntimeError(f"{entry['id']}: {label} is active but missing")
        if not all(isinstance(item, str) and item for item in value):
            raise RuntimeError(f"{entry['id']}: {label} contains a non-path entry")
        return list(value)

    resolved = [str(value) for value in entry.get("auxiliary_objects", [])]
    trigger = entry.get("auxiliary_objects_override_when_unit")
    if trigger is not None and str(trigger) in selected_ids:
        resolved = checked_override(
            entry.get("auxiliary_objects_override"), "auxiliary object override"
        )
    return resolved


def inspect_auxiliary_objects(source: Path, paths: list[str]) -> list[dict[str, object]]:
    """Validate replay-only OMF producers that contribute real program bytes."""

    results: list[dict[str, object]] = []
    for relative in paths:
        path = source / relative
        omf = describe_omf(path.read_bytes())
        results.append({
            "path": relative,
            "valid": bool(omf["valid"]),
            "sha256": omf["sha256"],
            "normalized_sha256": omf["dependency_timestamp_normalized_sha256"],
            "module_name": omf["module_name"],
            "translator_comments": omf["translator_comments"],
            "dependency_paths": omf["dependency_paths"],
        })
    return results


def inspect_auxiliary_extents(
    source: Path,
    extents: list[dict[str, object]],
    target_mz,
    candidate_mz,
    map_path: Path,
) -> list[dict[str, object]]:
    """Validate linked zero-credit replay extents without granting unit credit."""

    results: list[dict[str, object]] = []
    for entry in extents:
        extent_id = str(entry["id"])
        file_start = integer(str(entry["file_offset"]))
        size = integer(str(entry["size"]))
        program_start = file_start - target_mz.header.header_size
        if program_start < 0:
            raise RuntimeError(f"{extent_id}: auxiliary extent is inside MZ header")
        target_slice = target_mz.program_image[program_start : program_start + size]
        candidate_slice = candidate_mz.program_image[program_start : program_start + size]
        if len(target_slice) != size or len(candidate_slice) != size:
            raise RuntimeError(f"{extent_id}: auxiliary candidate/target slice is truncated")
        map_module = str(entry["map_module"])
        map_segment = str(entry.get("map_segment", "")) or None
        map_start, map_size, map_line = map_contribution(
            map_path, map_module, map_segment
        )
        map_mode = str(entry.get("map_mode", "exact"))
        if map_mode == "exact":
            map_exact = map_start == program_start and map_size == size
        elif map_mode == "contains":
            map_exact = (
                map_start <= program_start
                and (program_start + size) <= (map_start + map_size)
            )
        else:
            raise RuntimeError(
                f"{extent_id}: unknown auxiliary map_mode {map_mode!r}"
            )
        object_path = str(entry["object_path"])
        omf = describe_omf((source / object_path).read_bytes())
        target_relocs = overlapping_relocations(target_mz, program_start, size)
        candidate_relocs = overlapping_relocations(candidate_mz, program_start, size)
        results.append({
            "id": extent_id,
            "file_start": file_start,
            "program_start": program_start,
            "size": size,
            "target_slice_sha256": digest_bytes(target_slice),
            "candidate_slice_sha256": digest_bytes(candidate_slice),
            "raw_exact": target_slice == candidate_slice,
            "map_start": map_start,
            "map_size": map_size,
            "map_mode": map_mode,
            "map_exact": map_exact,
            "map_line": map_line,
            "map_module": map_module,
            "target_overlapping_relocations": target_relocs,
            "candidate_overlapping_relocations": candidate_relocs,
            "relocations_exact": target_relocs == candidate_relocs,
            "object_path": object_path,
            "object_valid": bool(omf["valid"]),
            "object_sha256": omf["sha256"],
            "object_normalized_sha256": omf["dependency_timestamp_normalized_sha256"],
            "object_module_name": omf["module_name"],
            "object_translators": omf["translator_comments"],
        })
    return results


def auxiliary_extents_pass(extents: list[dict[str, object]]) -> bool:
    """Return whether every declared zero-credit auxiliary extent passes."""

    return all(
        bool(item["raw_exact"])
        and bool(item["map_exact"])
        and bool(item["relocations_exact"])
        and bool(item["object_valid"])
        for item in extents
    )


def resolved_auxiliary_extents(
    entry: dict[str, object], selected_ids: set[str]
) -> list[dict[str, object]]:
    """Resolve trigger-scoped zero-credit extent ownership without weakening it."""

    def checked_override(value: object, label: str) -> list[dict[str, object]]:
        if not isinstance(value, list) or not value:
            raise RuntimeError(
                f"{entry['id']}: {label} is active but missing"
            )
        if not all(isinstance(item, dict) for item in value):
            raise RuntimeError(
                f"{entry['id']}: {label} contains a non-table entry"
            )
        return list(value)

    resolved = list(entry.get("auxiliary_extents", []))
    trigger = entry.get("auxiliary_extents_override_when_unit")
    if trigger is not None and str(trigger) in selected_ids:
        resolved = checked_override(
            entry.get("auxiliary_extents_override"), "auxiliary extent override"
        )

    ordered = entry.get("auxiliary_extents_overrides", [])
    if not isinstance(ordered, list):
        raise RuntimeError(
            f"{entry['id']}: auxiliary_extents_overrides must be a list"
        )
    for index, candidate in enumerate(ordered):
        if not isinstance(candidate, dict):
            raise RuntimeError(
                f"{entry['id']}: auxiliary extent override #{index} is not a table"
            )
        when_unit = candidate.get("when_unit")
        if when_unit is None:
            raise RuntimeError(
                f"{entry['id']}: auxiliary extent override #{index} has no when_unit"
            )
        if str(when_unit) not in selected_ids:
            continue
        resolved = checked_override(
            candidate.get("extents"), f"auxiliary extent override #{index}"
        )
    return resolved


def resolved_producer_outputs(
    entry: dict[str, object], selected_ids: set[str]
) -> tuple[str, str, str, str | None]:
    """Resolve the physical producer without weakening logical-unit checks."""

    map_module = str(entry["map_module"])
    object_path = str(entry["object_path"])
    map_mode = str(entry.get("map_mode", "exact"))
    map_segment = str(entry.get("map_segment", "")) or None
    trigger = entry.get("producer_override_when_unit")
    if trigger is None or str(trigger) not in selected_ids:
        return map_module, object_path, map_mode, map_segment
    required = ("producer_map_module", "producer_object_path")
    missing = [key for key in required if not entry.get(key)]
    if missing:
        raise RuntimeError(
            f"{entry['id']}: producer override lacks {', '.join(missing)}"
        )
    producer_segment = entry.get("producer_map_segment")
    return (
        str(entry["producer_map_module"]),
        str(entry["producer_object_path"]),
        str(entry.get("producer_map_mode", map_mode)),
        (str(producer_segment) if producer_segment else map_segment),
    )


def resolved_unit_extent(
    entry: dict[str, object], row: dict[str, str]
) -> tuple[int, int, str]:
    """Resolve a replay extent without granting candidate byte ownership.

    Addressed units keep using the maintained ledger. Only an unaddressed
    candidate may use the manifest target extent for replay inspection. This
    permits an expanding candidate to prove a replacement owner before the
    previous exact owner is demoted, while tracking still assigns the
    candidate no byte ownership.
    """

    ledger_file_offset = row.get("file_offset", "").strip()
    if ledger_file_offset:
        return (
            integer(ledger_file_offset),
            integer(row["compare_size"]),
            "ledger",
        )
    if row.get("state") != "candidate":
        raise RuntimeError(
            f"{entry['id']}: only an unaddressed candidate may use a manifest replay extent"
        )
    if not entry.get("target_file_offset") or not entry.get("size"):
        raise RuntimeError(
            f"{entry['id']}: unaddressed candidate lacks manifest target_file_offset/size"
        )
    file_start = integer(str(entry["target_file_offset"]))
    manifest_size = integer(str(entry["size"]))
    ledger_size = integer(row["compare_size"])
    if manifest_size != ledger_size:
        raise RuntimeError(
            f"{entry['id']}: candidate manifest size does not match ledger compare_size"
        )
    return file_start, manifest_size, "manifest-candidate"


def inspect_build(source: Path, entries: list[dict[str, str]], ledger: dict[str, dict[str, str]], target_mz):
    candidate_path = source / "bin" / "th04" / "main.exe"
    candidate_mz = parse_mz(candidate_path.read_bytes())
    if not candidate_mz.valid:
        raise RuntimeError("candidate MAIN.EXE failed MZ integrity")
    map_path = source / "obj" / "th04" / "main.map"
    results = {}
    selected_ids = {str(entry["id"]) for entry in entries}
    for entry in entries:
        row = ledger[entry["id"]]
        file_start, size, extent_source = resolved_unit_extent(entry, row)
        program_start = file_start - target_mz.header.header_size
        if program_start < 0:
            raise RuntimeError(f"{entry['id']}: extent is inside MZ header")
        target_slice = target_mz.program_image[program_start : program_start + size]
        candidate_slice = candidate_mz.program_image[program_start : program_start + size]
        if len(target_slice) != size or len(candidate_slice) != size:
            raise RuntimeError(f"{entry['id']}: candidate/target slice is truncated")
        map_module, object_path, map_mode, map_segment = resolved_producer_outputs(
            entry, selected_ids
        )
        map_start, map_size, map_line = map_contribution(
            map_path, map_module, map_segment
        )
        if map_mode == "exact":
            map_exact = map_start == program_start and map_size == size
        elif map_mode == "contains":
            map_exact = map_start <= program_start and (program_start + size) <= (map_start + map_size)
        else:
            raise RuntimeError(f"{entry['id']}: unknown map_mode {map_mode!r}")
        obj_path = source / object_path
        omf = describe_omf(obj_path.read_bytes())
        zero_code_objects = inspect_zero_code_objects(
            source, [str(value) for value in entry.get("zero_code_objects", [])]
        )
        auxiliary_objects = inspect_auxiliary_objects(
            source, resolved_auxiliary_objects(entry, selected_ids)
        )
        auxiliary_extents = inspect_auxiliary_extents(
            source, resolved_auxiliary_extents(entry, selected_ids), target_mz, candidate_mz, map_path
        )
        target_relocs = overlapping_relocations(target_mz, program_start, size)
        candidate_relocs = overlapping_relocations(candidate_mz, program_start, size)
        results[entry["id"]] = {
            "file_start": file_start,
            "program_start": program_start,
            "size": size,
            "extent_source": extent_source,
            "target_slice_sha256": digest_bytes(target_slice),
            "candidate_slice_sha256": digest_bytes(candidate_slice),
            "raw_exact": target_slice == candidate_slice,
            "map_start": map_start,
            "map_size": map_size,
            "map_mode": map_mode,
            "map_exact": map_exact,
            "map_line": map_line,
            "map_module": map_module,
            "target_overlapping_relocations": target_relocs,
            "candidate_overlapping_relocations": candidate_relocs,
            "relocations_exact": target_relocs == candidate_relocs,
            "object_path": object_path,
            "object_sha256": omf["sha256"],
            "object_normalized_sha256": omf["dependency_timestamp_normalized_sha256"],
            "object_valid": bool(omf["valid"]),
            "object_module_name": omf["module_name"],
            "object_translators": omf["translator_comments"],
            "object_dependencies": omf["dependency_paths"],
            "zero_code_objects": zero_code_objects,
            "auxiliary_objects": auxiliary_objects,
            "auxiliary_extents": auxiliary_extents,
        }
    return candidate_path, results


def resolve_unit_dependencies(
    all_entries: list[dict[str, object]], selected_ids: set[str]
) -> list[dict[str, object]]:
    """Return manifest-order unit closure and fail closed on unknown dependencies."""

    by_id = {str(entry["id"]): entry for entry in all_entries}
    missing_selected = selected_ids - set(by_id)
    if missing_selected:
        raise ValueError(f"unknown manifest unit(s): {', '.join(sorted(missing_selected))}")
    resolved = set(selected_ids)
    pending = list(selected_ids)
    while pending:
        unit_id = pending.pop()
        for dependency in by_id[unit_id].get("requires_units", []):
            dependency_id = str(dependency)
            if dependency_id not in by_id:
                raise RuntimeError(f"{unit_id}: unknown required unit {dependency_id}")
            if dependency_id not in resolved:
                resolved.add(dependency_id)
                pending.append(dependency_id)
    return [entry for entry in all_entries if str(entry["id"]) in resolved]


def staged_state_hashes() -> dict[str, str]:
    """Return live control-file hashes that must not drift between stages."""

    return {
        "manifest_sha256": digest_file(MANIFEST),
        "ledger_sha256": digest_file(ROOT / "config" / "units.csv"),
        "driver_sha256": digest_file(Path(__file__).resolve()),
    }


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def staged_validate_state(
    root: Path,
    entries: list[dict[str, object]],
    revision: str,
) -> dict[str, object]:
    state_path = root / "staged-state.json"
    if not state_path.is_file():
        raise RuntimeError(f"staged replay state is missing: {state_path}")
    state = read_json(state_path)
    if not isinstance(state, dict):
        raise RuntimeError("staged replay state is not an object")
    if state.get("schema_version") != 1 or state.get("kind") != "th04-main-exact-unit-staged-state":
        raise RuntimeError("staged replay state schema/kind mismatch")
    expected_units = [str(entry["id"]) for entry in entries]
    if state.get("selected_units") != expected_units:
        raise RuntimeError("staged replay selected-unit closure changed")
    if state.get("reference_revision") != revision:
        raise RuntimeError("staged replay reference revision changed")
    for key, value in staged_state_hashes().items():
        if state.get(key) != value:
            raise RuntimeError(f"staged replay control input changed: {key}")
    if state.get("target_sha256") != digest_file(TARGET):
        raise RuntimeError("staged replay target changed")
    snapshot = state.get("repo_input_snapshot")
    if not isinstance(snapshot, list):
        raise RuntimeError("staged replay repo-input snapshot is missing")
    verify_repo_snapshot(snapshot)
    return state


def staged_materialize_build(
    root: Path,
    label: str,
    revision: str,
    entries: list[dict[str, object]],
    splits: list[dict[str, object]],
    build_inserts: list[dict[str, object]],
    build_replacements: list[dict[str, object]],
    scaffold_extractions: list[dict[str, object]],
    source_transforms: list[dict[str, object]],
    scaffold_header_rewrites: list[dict[str, object]],
    scaffold_tree_include_rewrites: list[dict[str, object]],
    scaffold_source_include_rewrites: list[dict[str, object]],
    prebuild_objects: list[dict[str, object]],
    snapshot_receipt: list[dict[str, object]],
) -> Path:
    """Materialize one staged cold tree and persist all pre-build receipts."""

    run_root = root / label
    if run_root.exists():
        raise RuntimeError(f"staged build tree already exists: {run_root}")
    source = run_root / "source"
    snapshot_root = root / "repo-inputs"
    snapshot_compat = snapshot_root / "compat" / "rec98"
    materialize(revision, source)
    compat_headers = materialize_rec98_compat(source, compat_root=snapshot_compat)
    product_headers = materialize_product_headers(source, snapshot_root, snapshot_receipt)
    product_sources = materialize_product_sources(source, snapshot_root, snapshot_receipt)
    overlays = overlay_sources(
        source, entries, repo_root=snapshot_root, compat_root=snapshot_compat
    )
    selected_ids = {str(entry["id"]) for entry in entries}
    scaffold_extraction_receipts = apply_scaffold_extractions(
        source, scaffold_extractions, selected_ids, repo_root=snapshot_root
    )
    split_receipts = apply_source_splits(
        source, splits, selected_ids, repo_root=snapshot_root
    )
    build_insert_receipts = apply_build_inserts(
        source, build_inserts, selected_ids, repo_root=snapshot_root
    )
    build_replacement_receipts = apply_build_replacements(
        source, build_replacements, selected_ids
    )
    scaffold_source_include_rewrite_receipts = apply_scaffold_source_include_rewrites(
        source, scaffold_source_include_rewrites, selected_ids
    )
    source_transform_receipts = apply_source_transforms(
        source, source_transforms, selected_ids
    )
    scaffold_header_rewrite_receipts = apply_scaffold_header_rewrites(
        source, scaffold_header_rewrites, product_headers
    )
    scaffold_tree_include_rewrite_receipts = apply_scaffold_tree_include_rewrites(
        source, scaffold_tree_include_rewrites, product_headers
    )
    prebuild_object_receipts = apply_prebuild_objects(
        source, prebuild_objects, selected_ids, repo_root=snapshot_root
    )
    write_json(
        run_root / "materialization.json",
        {
            "rec98_compat": compat_headers,
            "product_headers": product_headers,
            "product_sources": product_sources,
            "overlays": overlays,
            "scaffold_header_rewrites": scaffold_header_rewrite_receipts,
            "scaffold_tree_include_rewrites": scaffold_tree_include_rewrite_receipts,
            "scaffold_source_include_rewrites": scaffold_source_include_rewrite_receipts,
            "scaffold_extractions": scaffold_extraction_receipts,
            "source_splits": split_receipts,
            "build_inserts": build_insert_receipts,
            "build_replacements": build_replacement_receipts,
            "source_transforms": source_transform_receipts,
            "prebuild_objects": prebuild_object_receipts,
        },
    )
    return source


def staged_build(root: Path, label: str) -> None:
    """Run exactly one full build in an already materialized staged cold tree."""

    run_root = root / label
    source = run_root / "source"
    materialization = run_root / "materialization.json"
    complete = run_root / "build-complete.json"
    if not source.is_dir() or not materialization.is_file():
        raise RuntimeError(f"staged build {label} has not been prepared")
    if complete.exists():
        raise RuntimeError(f"staged build {label} is already complete")

    run_checked([sys.executable, "scripts/attest_toolchain.py"], ROOT)
    toolchain_receipt = ROOT / ".analysis" / "toolchain" / "attestation.json"
    log = run_root / "build.log"
    if log.exists():
        raise RuntimeError(f"staged build {label} log already exists")
    build(source, log)
    candidate = source / "bin" / "th04" / "main.exe"
    if not candidate.is_file():
        raise RuntimeError(f"staged build {label} produced no TH04 MAIN candidate")
    write_json(
        complete,
        {
            "label": label,
            "build_log_sha256": digest_file(log),
            "candidate_main_sha256": digest_file(candidate),
            "toolchain_attestation_sha256": digest_file(toolchain_receipt),
        },
    )
    print(f"staged replay build {label}: COMPLETE")


def replay_failures(
    entries: list[dict[str, object]],
    build_results: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Apply the ordinary two-cold-build exact-unit gate."""

    failures: list[dict[str, object]] = []
    for entry in entries:
        unit_id = str(entry["id"])
        a = build_results[0]["units"][unit_id]
        b = build_results[1]["units"][unit_id]
        checks = {
            "raw_exact_a": a["raw_exact"],
            "raw_exact_b": b["raw_exact"],
            "map_exact_a": a["map_exact"],
            "map_exact_b": b["map_exact"],
            "relocations_exact_a": a["relocations_exact"],
            "relocations_exact_b": b["relocations_exact"],
            "object_valid_a": a["object_valid"],
            "object_valid_b": b["object_valid"],
            "slice_deterministic": a["candidate_slice_sha256"] == b["candidate_slice_sha256"],
            "object_normalized_deterministic": a["object_normalized_sha256"] == b["object_normalized_sha256"],
            "zero_code_objects_a": all(item["zero_code"] for item in a["zero_code_objects"]),
            "zero_code_objects_b": all(item["zero_code"] for item in b["zero_code_objects"]),
            "zero_code_objects_deterministic": (
                [item["normalized_sha256"] for item in a["zero_code_objects"]]
                == [item["normalized_sha256"] for item in b["zero_code_objects"]]
            ),
            "auxiliary_objects_a": all(item["valid"] for item in a["auxiliary_objects"]),
            "auxiliary_objects_b": all(item["valid"] for item in b["auxiliary_objects"]),
            "auxiliary_objects_deterministic": (
                [item["normalized_sha256"] for item in a["auxiliary_objects"]]
                == [item["normalized_sha256"] for item in b["auxiliary_objects"]]
            ),
            "auxiliary_extents_a": auxiliary_extents_pass(a["auxiliary_extents"]),
            "auxiliary_extents_b": auxiliary_extents_pass(b["auxiliary_extents"]),
            "auxiliary_extents_deterministic": (
                [
                    (item["candidate_slice_sha256"], item["object_normalized_sha256"])
                    for item in a["auxiliary_extents"]
                ]
                == [
                    (item["candidate_slice_sha256"], item["object_normalized_sha256"])
                    for item in b["auxiliary_extents"]
                ]
            ),
        }
        if not all(checks.values()):
            failures.append({"unit_id": unit_id, "checks": checks})
    return failures


def staged_finalize(
    root: Path,
    entries: list[dict[str, object]],
    ledger: dict[str, dict[str, str]],
    revision: str,
    state: dict[str, object],
) -> int:
    """Inspect two completed staged cold builds and emit the canonical receipt."""

    target_mz = parse_mz(TARGET.read_bytes())
    if not target_mz.valid:
        raise RuntimeError("pinned target failed MZ integrity")
    build_results: list[dict[str, object]] = []
    attestation_hashes: dict[str, str] = {}
    for label in ("a", "b"):
        run_root = root / label
        source = run_root / "source"
        materialization_path = run_root / "materialization.json"
        complete_path = run_root / "build-complete.json"
        log = run_root / "build.log"
        if not source.is_dir() or not materialization_path.is_file() or not complete_path.is_file():
            raise RuntimeError(f"staged build {label} is incomplete")
        materialization = read_json(materialization_path)
        complete = read_json(complete_path)
        if not isinstance(materialization, dict) or not isinstance(complete, dict):
            raise RuntimeError(f"staged build {label} receipt is malformed")
        if complete.get("label") != label:
            raise RuntimeError(f"staged build {label} label mismatch")
        if complete.get("build_log_sha256") != digest_file(log):
            raise RuntimeError(f"staged build {label} log changed")
        candidate_path, units = inspect_build(source, entries, ledger, target_mz)
        if complete.get("candidate_main_sha256") != digest_file(candidate_path):
            raise RuntimeError(f"staged build {label} candidate changed")
        attestation_hashes[label] = str(complete["toolchain_attestation_sha256"])
        build_results.append(
            {
                "label": label,
                "source": str(source.relative_to(ROOT)),
                **materialization,
                "build_log_sha256": digest_file(log),
                "candidate_main_sha256": digest_file(candidate_path),
                "units": units,
            }
        )

    snapshot = state["repo_input_snapshot"]
    if not isinstance(snapshot, list):
        raise RuntimeError("staged replay snapshot is malformed")
    verify_repo_snapshot(snapshot)
    failures = replay_failures(entries, build_results)
    receipt = {
        "schema_version": 1,
        "kind": "th04-main-exact-unit-cold-replay",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "reference_revision": revision,
        "reference_tree": subprocess.check_output(
            ["git", "rev-parse", f"{revision}^{{tree}}"], cwd=REFERENCE, text=True
        ).strip(),
        "target_sha256": digest_file(TARGET),
        "target_header_size": target_mz.header.header_size,
        "toolchain_attestation_sha256": attestation_hashes["b"],
        "toolchain_attestation_sha256_by_build": attestation_hashes,
        "manifest_sha256": digest_file(MANIFEST),
        "repo_input_snapshot": snapshot,
        "selected_units": [entry["id"] for entry in entries],
        "builds": build_results,
        "failures": failures,
        "pass": not failures,
        "policy": "Natural repository source plus two isolated cold builds; exact unit bytes require zero differences and matching map/relocation/OMF surfaces.",
        "staged_execution": True,
    }
    receipt_path = root / "receipt.json"
    write_json(receipt_path, receipt)
    print(f"receipt: {receipt_path}")
    for unit_id in receipt["selected_units"]:
        a = build_results[0]["units"][unit_id]
        print(
            f"{unit_id}: raw={a['raw_exact']} map={a['map_exact']} "
            f"relocs={a['relocations_exact']} size={a['size']} "
            f"sha256={a['candidate_slice_sha256']}"
        )
    if failures:
        print(json.dumps(failures, indent=2), file=sys.stderr)
        return 1
    print("exact-unit cold replay: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit", action="append", default=[], help="unit id; repeatable")
    parser.add_argument("--run-id", default=None)
    parser.add_argument(
        "--stage",
        choices=("all", "prepare-a", "build-a", "prepare-b", "build-b", "finalize"),
        default="all",
        help="explicitly split the ordinary two-cold-build replay across invocations",
    )
    parser.add_argument("--list-selected", action="store_true", help="print selected unit ids without building")
    args = parser.parse_args()

    config = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    revision = config["reference_revision"]
    all_entries = list(config["units"])
    entries = list(all_entries)
    splits = list(config.get("splits", []))
    scaffold_extractions = list(config.get("scaffold_extractions", []))
    build_inserts = list(config.get("build_inserts", []))
    build_replacements = list(config.get("build_replacements", []))
    source_transforms = list(config.get("source_transforms", []))
    scaffold_header_rewrites = list(config.get("scaffold_header_rewrites", []))
    scaffold_tree_include_rewrites = list(
        config.get("scaffold_tree_include_rewrites", [])
    )
    scaffold_source_include_rewrites = list(
        config.get("scaffold_source_include_rewrites", [])
    )
    prebuild_objects = list(config.get("prebuild_objects", []))
    if args.unit:
        wanted = set(args.unit)
        try:
            entries = resolve_unit_dependencies(all_entries, wanted)
        except ValueError as exc:
            parser.error(str(exc))
    else:
        wanted = {str(entry["id"]) for entry in all_entries if entry.get("default_enabled", True)}
        entries = resolve_unit_dependencies(all_entries, wanted)
    if not entries:
        parser.error("no units selected")
    ledger = read_units()
    for entry in entries:
        if entry["id"] not in ledger:
            raise RuntimeError(f"manifest unit missing from units.csv: {entry['id']}")
    if not args.unit:
        nonexact = [entry["id"] for entry in entries if ledger[entry["id"]]["state"] != "exact"]
        if nonexact:
            raise RuntimeError(
                "default replay selects non-exact units; update default_enabled in the "
                f"manifest: {', '.join(nonexact)}"
            )
    if args.list_selected:
        for entry in entries:
            print(entry["id"])
        return 0

    resolved = subprocess.check_output(["git", "rev-parse", revision], cwd=REFERENCE, text=True).strip()
    if resolved != revision:
        raise RuntimeError("pinned ReC98 revision is unavailable")
    if not TARGET.is_file():
        raise FileNotFoundError(TARGET)

    if args.stage != "all":
        if not args.run_id:
            parser.error("--stage requires an explicit --run-id")
        root = ROOT / ".analysis" / "reconstruction" / "exact-unit-replay" / args.run_id

        if args.stage == "prepare-a":
            if root.exists():
                raise RuntimeError(f"refusing to overwrite staged replay: {root}")
            snapshot_root = root / "repo-inputs"
            snapshot_receipt = materialize_repo_snapshot(
                snapshot_root,
                repo_input_paths(
                    entries,
                    splits,
                    build_inserts,
                    scaffold_extractions,
                    prebuild_objects,
                    source_transforms,
                    scaffold_tree_include_rewrites,
                ),
            )
            state = {
                "schema_version": 1,
                "kind": "th04-main-exact-unit-staged-state",
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "reference_revision": revision,
                "target_sha256": digest_file(TARGET),
                "selected_units": [entry["id"] for entry in entries],
                "repo_input_snapshot": snapshot_receipt,
                **staged_state_hashes(),
            }
            write_json(root / "staged-state.json", state)
            staged_materialize_build(
                root, "a", revision, entries, splits, build_inserts, build_replacements,
                scaffold_extractions, source_transforms, scaffold_header_rewrites,
                scaffold_tree_include_rewrites, scaffold_source_include_rewrites,
                prebuild_objects, snapshot_receipt,
            )
            print("staged replay prepare a: COMPLETE")
            return 0

        state = staged_validate_state(root, entries, revision)
        snapshot_receipt = state["repo_input_snapshot"]
        if not isinstance(snapshot_receipt, list):
            raise RuntimeError("staged replay snapshot is malformed")

        if args.stage == "build-a":
            staged_build(root, "a")
            return 0

        if args.stage == "prepare-b":
            if not (root / "a" / "build-complete.json").is_file():
                raise RuntimeError("staged build a must complete before preparing build b")
            staged_materialize_build(
                root, "b", revision, entries, splits, build_inserts, build_replacements,
                scaffold_extractions, source_transforms, scaffold_header_rewrites,
                scaffold_tree_include_rewrites, scaffold_source_include_rewrites,
                prebuild_objects, snapshot_receipt,
            )
            print("staged replay prepare b: COMPLETE")
            return 0

        if args.stage == "build-b":
            if not (root / "a" / "build-complete.json").is_file():
                raise RuntimeError("staged build a must complete before build b")
            staged_build(root, "b")
            return 0

        return staged_finalize(root, entries, ledger, revision, state)

    # Identity/execution attestation is always replayed immediately before builds.
    run_checked([sys.executable, "scripts/attest_toolchain.py"], ROOT)
    toolchain_receipt = ROOT / ".analysis" / "toolchain" / "attestation.json"
    run_id = args.run_id or (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    root = ROOT / ".analysis" / "reconstruction" / "exact-unit-replay" / run_id
    if root.exists():
        raise RuntimeError(f"refusing to overwrite replay: {root}")
    snapshot_root = root / "repo-inputs"
    snapshot_receipt = materialize_repo_snapshot(
        snapshot_root,
        repo_input_paths(
            entries,
            splits,
            build_inserts,
            scaffold_extractions,
            prebuild_objects,
            source_transforms,
            scaffold_tree_include_rewrites,
        ),
    )
    snapshot_compat = snapshot_root / "compat" / "rec98"
    target_mz = parse_mz(TARGET.read_bytes())
    if not target_mz.valid:
        raise RuntimeError("pinned target failed MZ integrity")

    build_results = []
    for label in ("a", "b"):
        run_root = root / label
        source = run_root / "source"
        materialize(revision, source)
        compat_headers = materialize_rec98_compat(source, compat_root=snapshot_compat)
        product_headers = materialize_product_headers(source, snapshot_root, snapshot_receipt)
        product_sources = materialize_product_sources(source, snapshot_root, snapshot_receipt)
        overlays = overlay_sources(
            source, entries, repo_root=snapshot_root, compat_root=snapshot_compat
        )
        selected_ids = {entry["id"] for entry in entries}
        scaffold_extraction_receipts = apply_scaffold_extractions(
            source, scaffold_extractions, selected_ids, repo_root=snapshot_root
        )
        split_receipts = apply_source_splits(
            source, splits, selected_ids, repo_root=snapshot_root
        )
        build_insert_receipts = apply_build_inserts(
            source, build_inserts, selected_ids, repo_root=snapshot_root
        )
        build_replacement_receipts = apply_build_replacements(
            source, build_replacements, selected_ids
        )
        scaffold_source_include_rewrite_receipts = apply_scaffold_source_include_rewrites(
            source, scaffold_source_include_rewrites, selected_ids
        )
        source_transform_receipts = apply_source_transforms(
            source, source_transforms, selected_ids
        )
        scaffold_header_rewrite_receipts = apply_scaffold_header_rewrites(
            source, scaffold_header_rewrites, product_headers
        )
        scaffold_tree_include_rewrite_receipts = apply_scaffold_tree_include_rewrites(
            source, scaffold_tree_include_rewrites, product_headers
        )
        prebuild_object_receipts = apply_prebuild_objects(
            source, prebuild_objects, selected_ids, repo_root=snapshot_root
        )
        log = run_root / "build.log"
        build(source, log)
        candidate_path, units = inspect_build(source, entries, ledger, target_mz)
        build_results.append(
            {
                "label": label,
                "source": str(source.relative_to(ROOT)),
                "rec98_compat": compat_headers,
                "product_headers": product_headers,
                "product_sources": product_sources,
                "overlays": overlays,
                "scaffold_header_rewrites": scaffold_header_rewrite_receipts,
                "scaffold_tree_include_rewrites": scaffold_tree_include_rewrite_receipts,
                "scaffold_extractions": scaffold_extraction_receipts,
                "source_splits": split_receipts,
                "build_inserts": build_insert_receipts,
                "build_replacements": build_replacement_receipts,
                "scaffold_source_include_rewrites": scaffold_source_include_rewrite_receipts,
                "source_transforms": source_transform_receipts,
                "prebuild_objects": prebuild_object_receipts,
                "build_log_sha256": digest_file(log),
                "candidate_main_sha256": digest_file(candidate_path),
                "units": units,
            }
        )

    verify_repo_snapshot(snapshot_receipt)

    failures = replay_failures(entries, build_results)

    receipt = {
        "schema_version": 1,
        "kind": "th04-main-exact-unit-cold-replay",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "reference_revision": revision,
        "reference_tree": subprocess.check_output(["git", "rev-parse", f"{revision}^{{tree}}"], cwd=REFERENCE, text=True).strip(),
        "target_sha256": digest_file(TARGET),
        "target_header_size": target_mz.header.header_size,
        "toolchain_attestation_sha256": digest_file(toolchain_receipt),
        "manifest_sha256": digest_file(MANIFEST),
        "repo_input_snapshot": snapshot_receipt,
        "selected_units": [entry["id"] for entry in entries],
        "builds": build_results,
        "failures": failures,
        "pass": not failures,
        "policy": "Natural repository source plus two isolated cold builds; exact unit bytes require zero differences and matching map/relocation/OMF surfaces.",
    }
    root.mkdir(parents=True, exist_ok=True)
    receipt_path = root / "receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"receipt: {receipt_path}")
    for unit_id in receipt["selected_units"]:
        a = build_results[0]["units"][unit_id]
        print(
            f"{unit_id}: raw={a['raw_exact']} map={a['map_exact']} "
            f"relocs={a['relocations_exact']} size={a['size']} "
            f"sha256={a['candidate_slice_sha256']}"
        )
    if failures:
        print(json.dumps(failures, indent=2), file=sys.stderr)
        return 1
    print("exact-unit cold replay: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Compare two PI route captures row by row on every field both recorded."""
from __future__ import annotations

import argparse
from itertools import zip_longest
import json
from pathlib import Path


def rows(directory: Path, fields: dict[str, list[str]]):
    """Yield (program, kind, frame, samples, {field: value}) from a trace."""
    program = None
    with (directory / "trace.txt").open(encoding="ascii") as trace:
        for line in trace:
            kind, *cells = line.split()
            if kind == "L":
                program = cells[1]
            if kind == "L":
                yield program, kind, cells[0], "", {}
                continue
            # The final row only has the screen GAME.BAT leaves behind.
            names = fields[program] if kind != "E" else []
            if kind == "E":
                cells.insert(1, "")
            values = dict(zip(names, cells[2:2 + len(names)], strict=True))
            if video := cells[2 + len(names):]:
                if [cell[0] for cell in video] != ["V", "H"]:
                    raise ValueError("trace comes from another observer version")
                values["shown_vram"], values["hidden_vram"] = video
            yield program, kind, cells[0], cells[1], values


def compare(left: Path, right: Path) -> dict:
    receipts = [json.loads((path / "receipt.json").read_bytes()) for path in (left, right)]
    if not all(receipt["complete"] for receipt in receipts):
        raise ValueError("both captures must be complete")
    for key in ("route", "emulator_sha256"):
        if receipts[0][key] != receipts[1][key]:
            raise ValueError(f"captures differ in {key}")
    result = {"rows": {}, "vram_hashes": {}, "hidden_vram_differs": {}, "fields": {}, "first_difference": None}
    for old, new in zip_longest(rows(left, receipts[0]["fields"]), rows(right, receipts[1]["fields"])):
        if old is None or new is None or old[:4] != new[:4]:
            result["first_difference"] = {"left": old and old[:4], "right": new and new[:4]}
            break
        shared = old[4].keys() & new[4].keys()
        if "hidden_vram" in shared:
            # Content behind row 399 is reported, not required to match.
            shared = shared - {"hidden_vram"}
            result["hidden_vram_differs"][old[0]] = (result["hidden_vram_differs"].get(old[0], 0)
                                                     + (old[4]["hidden_vram"] != new[4]["hidden_vram"]))
        different = sorted(name for name in shared if old[4][name] != new[4][name])
        if different:
            result["first_difference"] = {"program": old[0], "frame": old[2], "sample": old[3], "fields": {
                name: [old[4][name], new[4][name]] for name in different}}
            break
        if old[1] in "FS":
            result["rows"][old[0]] = result["rows"].get(old[0], 0) + 1
            result["vram_hashes"][old[0]] = result["vram_hashes"].get(old[0], 0) + ("shown_vram" in shared)
            result["fields"].setdefault(old[0], sorted(shared - {"shown_vram"}))
    result["saved_files_equal"] = {name: value == receipts[1]["saved_files"][name]
                                   for name, value in receipts[0]["saved_files"].items()}
    result["passed"] = result["first_difference"] is None and result["saved_files_equal"]["GENSOU  SCR"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    result = compare(args.left, args.right)
    print(json.dumps(result, indent=1))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

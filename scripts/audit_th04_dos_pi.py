#!/usr/bin/env python3
"""Relink the three DOS executables in other layouts and check every reference.

Each program is first relinked unchanged; the control must reproduce the EXE
and MAP byte for byte. It is then linked again with its code and data moved:

- `shift` inserts padding in front of the first module that fills each public
  CODE segment and after the first definition of each DGROUP DATA/BSS segment;
- `interleave` also pads after every module, so no two product modules stay
  adjacent in any segment;
- `reverse` links the product objects in reverse order behind empty segment
  definitions that only keep the segment order.

In every layout each FIXUPP entry of the product objects, C0L and the linked
Borland library members must hold the address of its symbol plus addend, the
MZ relocations must be exactly the segment fixups, and all other bytes of the
image must be unchanged. The fields without a fixup that look like an address
are listed in review.json.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from lib.link_model import (INITIALIZED, Contribution, LinkModel, check_fixups, falls_through,
                            screen_literals)
from lib.omf_link import read_library, read_module
from lib.pc98 import MZImage, parse_mz
from shared_runtime import command as runtime_command

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = (ROOT / ".analysis").resolve()
PROBES = ROOT / "scripts/probes"
sys.path.insert(0, str(PROBES))

from replay_th04_zun_selector import (  # noqa: E402
    RUNNER, RUNNER_SHA256, TLINK, TLINK_SHA256,
)

EXES = {"main": "MAIN.EXE", "op": "OP.EXE", "maine": "MAINE.EXE"}
LAYOUTS = ("shift", "interleave", "reverse")
MAP_ROW = re.compile(
    r"\s*([0-9A-F]{4}):([0-9A-F]{4})\s+([0-9A-F]{4})\s+"
    r"C=(\S+)\s+S=(\S+)\s+G=(\S+)\s+M=(\S+)\s+ACBP=([0-9A-F]{2})"
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def map_rows(path: Path) -> list[Contribution]:
    rows = []
    for line in path.read_text(encoding="cp437").splitlines():
        match = MAP_ROW.fullmatch(line.rstrip())
        if match:
            frame, offset, size, kind, name, group, module, acbp = match.groups()
            rows.append(Contribution(int(frame, 16), int(offset, 16), int(size, 16),
                                     kind, name, group, module, int(acbp, 16)))
    if not rows:
        raise ValueError(f"no detailed TLINK contributions in {path}")
    return rows


def run(work: Path, log: str, *args: str) -> None:
    env = dict(os.environ, WINEDEBUG="-all", MSDOS_PATH=r"C:\TC4\BIN;C:\TASM50\BIN")
    command = runtime_command("wine", *args)
    process = subprocess.run(command, cwd=work, env=env, capture_output=True, timeout=120)
    path = work / log
    path.write_bytes(json.dumps(command).encode() + b"\n" + process.stdout + process.stderr)
    if process.returncode or re.search(rb"(?m)^(?:Error|Fatal):", process.stdout + process.stderr):
        raise ValueError(f"tool failed with status {process.returncode}, see {path}")


def omf_record(kind: int, body: bytes) -> bytes:
    data = bytes([kind]) + (len(body) + 1).to_bytes(2, "little") + body
    return data + bytes([-sum(data) & 0xFF])


def segment_object(work: Path, stem: str, segments: list[tuple[Contribution, int]]) -> str:
    """Write an object that adds `size` filler bytes to each existing public segment.

    CODE is filled with INT3 to trap fall-through and DATA with A5h. The
    segments keep the alignment and combine type of the given contribution.
    """
    names, definitions, contents = [b""], [], []
    for index, (row, size) in enumerate(segments, 1):
        for name in (row.name, row.kind):
            names.append(name.encode("ascii"))
        definitions.append(omf_record(0x98, bytes([row.acbp & ~3]) + size.to_bytes(2, "little")
                                      + bytes([2 * index, 2 * index + 1, 1])))
        if size and row.kind != "BSS":
            fill = b"\xCC" if row.kind == "CODE" else b"\xA5"
            contents.append(omf_record(0xA0, bytes([index, 0, 0]) + fill * size))
    if 2 * len(segments) + 1 >= 0x80:
        raise ValueError("too many segments for one-byte OMF indices")
    theadr = f"{stem}.pad".encode("ascii")
    data = omf_record(0x80, bytes([len(theadr)]) + theadr)
    data += b"".join(omf_record(0x96, bytes([len(name)]) + name) for name in names)
    data += b"".join(definitions + contents) + omf_record(0x8A, b"\0")
    read_module(data)
    (work / f"{stem}.obj").write_bytes(data)
    return f"{stem}.obj"


def public_segments(rows: list[Contribution]) -> dict[tuple[str, str], list[Contribution]]:
    """MAP contributions of every combined segment that an object can extend."""
    found = defaultdict(list)
    for row in rows:
        if (row.acbp >> 2) & 7 == 2:
            found[row.kind, row.name].append(row)
    return found


def padded_order(rows: list[Contribution], objects: list[str], names: list[str], work: Path,
                 padding: dict[str, int], interleave: bool) -> list[str]:
    """Insert padding objects. `names` are the module names of C0L and `objects`."""
    before, after = defaultdict(list), defaultdict(list)
    for (kind, _), found in public_segments(rows).items():
        if kind not in padding or (kind != "CODE" and found[0].group.upper() != "DGROUP"):
            continue
        filled = sorted({names.index(row.module.lower()) for row in found
                         if row.size and row.module.lower() in names})
        known = [names.index(row.module.lower()) for row in found if row.module.lower() in names]
        if not filled:
            continue
        filler = found[0], padding[kind]
        if kind == "CODE" and filled[0] > 0:
            before[filled[0]].append(filler)
            places = set()
        else:
            places = {min(known)}
        if interleave:
            places.update(filled)
        for place in sorted(places):
            after[place].append(filler)
    order = []
    for index, name in enumerate(["", *objects]):
        if before[index]:
            order.append(segment_object(work, f"pb{index:05d}", before[index]))
        if index:
            order.append(name)
        if after[index]:
            order.append(segment_object(work, f"pa{index:05d}", after[index]))
    return order


def reversed_order(rows: list[Contribution], objects: list[str], work: Path) -> list[str]:
    empty = [(found[0], 0) for found in public_segments(rows).values()]
    chunks = [empty[at:at + 60] for at in range(0, len(empty), 60)]
    return [*(segment_object(work, f"order{number}", chunk) for number, chunk in enumerate(chunks)),
            *reversed(objects)]


def build_model(work: Path, objects: list[str], map_path: Path, libraries: dict) -> LinkModel:
    modules = {"c0l.obj": read_module((TLINK.parents[1] / "LIB/C0L.OBJ").read_bytes())}
    for name in objects:
        modules[name] = read_module((work / name.replace("\\", "/")).read_bytes())
    return LinkModel(map_rows(map_path), modules, libraries)


def check(model: LinkModel, image: MZImage) -> dict:
    result = check_fixups(model, image.program_image, [entry.linear for entry in image.relocations])
    if result["problems"]:
        raise ValueError(f"{len(result['problems'])} reference problems: " + "; ".join(result["problems"][:5]))
    return result


def negative_controls(model: LinkModel, image: MZImage) -> dict[str, int]:
    """Restore one stale value per kind of reference; the check must reject each."""
    relocations = [entry.linear for entry in image.relocations]
    sites = {}
    for number, module in enumerate(model.modules[:model.product]):
        for fixup in module.fixups:
            row, target = model.place[number, fixup.segment], model.resolve(number, fixup)
            if not target.key or fixup.location == 2:
                continue
            kind = "near transfer" if fixup.self_relative else "far pointer" if fixup.location == 3 else "offset"
            sites.setdefault(f"{row.kind} {kind} to {model.place[target.key].kind}", row.start + fixup.offset)
    for name, site in sites.items():
        damaged = bytearray(image.program_image)
        damaged[site:site + 2] = ((int.from_bytes(damaged[site:site + 2], "little") ^ 0x10).to_bytes(2, "little"))
        if not check_fixups(model, bytes(damaged), relocations)["problems"]:
            raise ValueError(f"negative control passed: {name}")
    if not check_fixups(model, image.program_image, relocations[1:])["problems"]:
        raise ValueError("negative control passed: missing MZ relocation")
    return sites


def compare_layout(old: LinkModel, new: LinkModel, before: bytes, after: bytes) -> dict:
    """Match contributions by object and segment; unfixed bytes must be unchanged."""
    moved_to = {new.identity(key): key for key in new.place}
    moved, total, separated = Counter(), Counter(), Counter()
    follower = {}
    for model in (old, new):
        keys = [key for *_, key in model.extents]
        follower[id(model)] = {model.identity(a): model.identity(b) for a, b in zip(keys, keys[1:])}
    for key, row in old.place.items():
        if not row.size:
            continue
        identity = old.identity(key)
        if identity not in moved_to:
            raise ValueError(f"lost contribution {identity}")
        other = new.place[moved_to[identity]]
        owner = "product" if key[0] < old.product else "runtime"
        total[owner, row.kind] += 1
        moved[owner, row.kind] += row.offset != other.offset
        separated[owner, row.kind] += follower[id(old)].get(identity) != follower[id(new)].get(identity)
        if row.kind in INITIALIZED:
            covered = old.covered[key]
            left, right = before[row.start:row.start + row.size], after[other.start:other.start + other.size]
            # The opcode in front of a far transfer changes when TLINK makes it near.
            if any(a != b and at not in covered and at + 1 not in covered
                   for at, (a, b) in enumerate(zip(left, right, strict=True))):
                raise ValueError(f"{row.module}:{row.name} changed outside its fixups")
    for kind in ("CODE", "DATA", "BSS"):
        if not moved["product", kind]:
            raise ValueError(f"no product {kind} contribution moved within its frame")
    return {f"{owner} {kind}": {"contributions": total[owner, kind], "moved_in_frame": moved[owner, kind],
                                "new_neighbour": separated[owner, kind]}
            for owner, kind in sorted(total) if kind in ("CODE", "DATA", "BSS")}


def table(counter: Counter) -> dict[str, int]:
    return {" ".join(key): counter[key] for key in sorted(counter)}


def relink(artifact: str, baseline: Path, product: dict, output: Path, layout: str,
           padding: dict[str, int], libraries: dict) -> tuple[dict, dict]:
    source_receipt = Path(product["build_receipt"]).resolve()
    if not source_receipt.is_relative_to(PRIVATE / "reconstruction/probes"):
        raise ValueError("expected a private product link receipt")
    receipt = json.loads(source_receipt.read_bytes())
    if receipt["artifact"] != f"th04-{artifact}":
        raise ValueError("product link receipt artifact drift")
    relative = Path("obj/main-native.@l" if artifact == "main" else f"obj/product/{artifact}.@l")
    original_work = source_receipt.parent / "source"
    response_bytes = (original_work / relative).read_bytes()
    link_info = receipt["link"] if artifact == "main" else receipt
    if sha(response_bytes) != link_info["response_sha256"]:
        raise ValueError("baseline response identity drift")
    objects_text, files_text = response_bytes.decode("ascii").strip().split(",", 1)
    args = objects_text.split()
    if args[:4] != ["-c", "-s", "-E", "c0l.obj"]:
        raise ValueError("unexpected source-only TLINK response")
    files = [item.strip() for item in files_text.split(",")]
    if len(files) != 3 or files[2] != "emu.lib mathl.lib cl.lib":
        raise ValueError("unexpected source-only TLINK outputs or libraries")
    exe_rel, map_rel = (Path(value.replace("\\", "/")) for value in files[:2])
    if exe_rel != Path(f"bin/{artifact}-native.exe") or map_rel.parent != relative.parent:
        raise ValueError("unexpected baseline build paths")
    original_data = (baseline / EXES[artifact]).read_bytes()
    if len(original_data) != product["size"] or sha(original_data) != product["sha256"]:
        raise ValueError("published baseline EXE identity drift")
    if (original_work / exe_rel).read_bytes() != original_data:
        raise ValueError("published baseline differs from the recorded link")
    if artifact == "main":
        object_rows = (row for key in ("root_records", "state_records", "asm_records", "sprite_sources")
                       for row in receipt[key])
    else:
        object_rows = iter(receipt["objects"])
    # master.lib members that nothing references are assembled but not linked.
    unreferenced = set(receipt.get("unreferenced_library_members", []))
    hashes = {row["object"] if "object" in row else row["objects"][0]:
              row["object_sha256"] for row in object_rows
              if row.get("source") not in unreferenced}
    object_names = [name.replace("\\", "/") for name in args[4:]]
    if len(set(object_names)) != len(object_names) or set(hashes) != set(object_names):
        raise ValueError("response and receipt object inventories differ")
    work = output / artifact / "source"
    (work / "bin").mkdir(parents=True)
    (work / relative.parent).mkdir(parents=True, exist_ok=True)
    for name in object_names:
        path = Path(name)
        if not path.is_relative_to("obj") or ".." in path.parts:
            raise ValueError(f"unexpected object path {name}")
        data = (original_work / path).read_bytes()
        if sha(data) != hashes[name]:
            raise ValueError(f"baseline object identity drift: {name}")
        destination = work / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)

    (work / relative).write_bytes(response_bytes)
    linker_args = str(RUNNER), "-e", "-x", "tlink", "@" + str(relative).replace("/", "\\")
    run(work, "control-link.log", *linker_args)
    if (work / exe_rel).read_bytes() != original_data:
        raise ValueError("unshifted relink failed the whole-file zero-difference control")
    if (work / map_rel).read_bytes() != (original_work / map_rel).read_bytes():
        raise ValueError("unshifted relink changed the complete MAP")
    original = parse_mz(original_data)
    control = build_model(work, args[4:], work / map_rel, libraries)
    control_result = check(control, original)
    controls = negative_controls(control, original)

    rows = map_rows(work / map_rel)
    if layout == "reverse":
        objects = reversed_order(rows, args[4:], work)
    else:
        names = [module.name.lower() for module in control.modules[:control.product]]
        objects = padded_order(rows, args[4:], names, work, padding, layout == "interleave")
    added = sorted(set(objects) - set(args[4:]))
    response = " ".join([*args[:4], *objects]) + "," + files_text + "\n"
    (work / relative).write_text(response, encoding="ascii")
    run(work, "shifted-link.log", *linker_args)
    data = (work / exe_rel).read_bytes()
    linked = parse_mz(data)
    if not linked.valid:
        raise ValueError("invalid relinked MZ")
    moved = build_model(work, objects, work / map_rel, libraries)
    result = check(moved, linked)
    if result["counts"] != control_result["counts"] and layout != "reverse":
        # A different distance can change which far transfers TLINK makes near.
        print(f"{artifact}: reference forms changed with the layout")
    contributions = compare_layout(control, moved, original.program_image, linked.program_image)
    review = {"literals": screen_literals(control, original.program_image),
              "beyond_symbol": [dict(zip(("module", "symbol", "addend", "lands_in"), key), uses=len(sites))
                                for key, sites in control_result["beyond_symbol"].items()],
              "uncalled_frames": control_result["uncalled_frames"],
              "data_after_code": falls_through(control, original.program_image)}
    direct_report = json.dumps(review, indent=1).encode() + b"\n"
    (work.parent / "review.json").write_bytes(direct_report)
    summary = {
        "references": sum(result["counts"].values()), "references_by_kind": table(result["counts"]),
        "relocations": len(linked.relocations), "contributions": contributions,
        "negative_controls": sorted(controls),
        "for_review": {name: dict(Counter(entry["owner"] for entry in entries))
                       for name, entries in review["literals"].items()}
        | {name: len(review[name]) for name in ("beyond_symbol", "uncalled_frames", "data_after_code")},
    }
    mz = {"sha256": sha(data), "relocations": len(linked.relocations), "valid": linked.valid}
    diagnostic_receipt = {
        "artifact": f"th04-{artifact}", "scope": "DOS position independence layout perturbation",
        "link_complete": True,
        "link": {"exit": 0, "errors": [], "map": map_rel.as_posix(),
                 "map_sha256": sha((work / map_rel).read_bytes()), "mz": mz},
        "support_lib_sha256": None, "mz_header": mz,
        "baseline_receipt_sha256": sha(source_receipt.read_bytes()),
        "baseline_sha256": sha(original_data),
        "baseline_response_sha256": sha(response_bytes),
        "shifted_response_sha256": sha(response.encode("ascii")),
        "padding_bytes": padding,
        "layout": layout, "added_objects": {name: sha((work / name).read_bytes()) for name in added},
        "review_sha256": sha(direct_report), "unshifted_control_byte_identical": True, **summary,
    }
    if artifact == "main":
        diagnostic_receipt["root_records"] = receipt["root_records"]
    result_receipt = work.parent / "receipt.json"
    result_receipt.write_text(json.dumps(diagnostic_receipt, indent=2) + "\n", encoding="ascii")
    audits = ["audit_th04_native_irq_vectors.py"]
    if artifact == "main":
        audits.append("audit_th04_native_bullet_switches.py")
    for script in audits:
        subprocess.run([sys.executable, str(PROBES / script), "--link-receipt", str(result_receipt)],
                       cwd=ROOT, check=True)
    shutil.copyfile(work / exe_rel, output / EXES[artifact])
    return {"file": EXES[artifact], "size": len(data), "sha256": sha(data),
            "build_receipt": str(result_receipt)}, summary


def main() -> None:
    for name in ("DISPLAY", "WAYLAND_DISPLAY"):  # console tools only, never open a window
        os.environ.pop(name, None)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--only", nargs="+", choices=EXES, default=list(EXES))
    parser.add_argument("--layout", choices=LAYOUTS, default="shift")
    parser.add_argument("--padding", type=int, nargs=3, default=(16, 32, 48),
                        metavar=("CODE", "DATA", "BSS"), help="bytes to insert per eligible segment")
    args = parser.parse_args()
    if any(size <= 0 for size in args.padding):
        parser.error("padding sizes must be positive")
    padding = dict(zip(("CODE", "DATA", "BSS"), args.padding, strict=True))
    baseline, output = args.baseline.resolve(), args.output_dir.resolve()
    if (not baseline.is_relative_to(PRIVATE) or not output.is_relative_to(PRIVATE)
            or output.exists() or baseline == output):
        parser.error("use private inputs and a fresh output directory")
    manifest = json.loads((baseline / "build.json").read_bytes())
    if manifest["variant"] != "normal":
        parser.error("the replay requires an ordinary DOS product build")
    for path, digest in ((TLINK, TLINK_SHA256), (RUNNER, RUNNER_SHA256)):
        if sha(path.read_bytes()) != digest:
            raise ValueError(f"tool identity drift: {path.name}")
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    products, layouts = {}, {}
    with (PRIVATE / "native-build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        output.mkdir(parents=True)
        for artifact in dict.fromkeys(args.only):
            products[artifact], layouts[artifact] = relink(
                artifact, baseline, manifest["products"][artifact], output, args.layout, padding, libraries
            )
    if "zun" in manifest["products"]:
        zun = manifest["products"]["zun"]
        data = (baseline / "ZUN.COM").read_bytes()
        if sha(data) != zun["sha256"] or len(data) != zun["size"]:
            raise ValueError("runtime ZUN.COM support identity drift")
        (output / "ZUN.COM").write_bytes(data)
        products["zun"] = zun
    (output / "build.json").write_text(json.dumps(
        {"variant": "normal", "run_id": output.name, "products": products,
         "acceptance": "private DOS position independence layout diagnostic"}, indent=2) + "\n")
    print(json.dumps(layouts, indent=2))


if __name__ == "__main__":
    main()

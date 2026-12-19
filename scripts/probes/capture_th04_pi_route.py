#!/usr/bin/env python3
"""Capture one fixed route through MAIN and MAINE for layout comparisons.

A private COM replaces OP.EXE, seeds the resident with a fixed game and starts
MAIN. The route observer supplies the same input at the same logical points in
every program and clears the hit flag, so the run passes all stages, the
ending, the staff roll and score registration. It ends when GAME.BAT
has removed its residents after MAINE returned to the menu. `--original` runs the pinned original MAIN, MAINE and ZUN; its symbol
addresses are recovered by matching the reference build's code, with every
linker-fixed field masked, against the original images.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts/probes")]
from audit_th04_dos_pi import PRIVATE, TLINK, build_model, sha  # noqa: E402
from inspect_th04_handoff_trace import game_file  # noqa: E402
from lib.link_model import LinkModel, word  # noqa: E402
from lib.omf_link import read_library  # noqa: E402
from lib.pc98 import parse_mz  # noqa: E402
from prepare_product_hdi import AUTOEXEC_PREFIX, Fat12, PRODUCTS, replace_file, u16  # noqa: E402
from replay_diet145f import check_toolchain  # noqa: E402
from roundtrip_diet_target import run_guest  # noqa: E402

# Symbol and size of every compared scalar and actor pool.
FIELDS = {
    "main": [("_stage_id", 1), ("_stage_frame", 2), ("_score", 8), ("_random_seed", 4), ("_randring_p", 2),
             ("_player_pos", 12), ("_power", 1), ("_playperf", 1), ("_boss", 24), ("_midboss", 22),
             ("_bombing", 1), ("_stage_graze", 2)],
    "maine": [("_rank", 1), ("_entered_place", 1), ("_random_seed", 4)],
}
POOLS = {
    "main": [("_randring", 256), ("_bullets", 11440), ("_enemies", 2048), ("_shots", 1224), ("_items", 720),
             ("_sparks", 1536), ("_pointnums", 6400), ("_custom_entities", 858), ("_circles", 160),
             ("_gather_circles", 756), ("_thicklasers", 48)],
    "maine": [("_hi", 196)],
}


END_SEQUENCES = {"score": 0, "extra": 0xFD, "bad": 0xFE, "good": 0xFF}


def load_product(build: Path, artifact: str, libraries: dict) -> tuple[LinkModel, bytes, bytes]:
    record = json.loads((build / "build.json").read_bytes())["products"][artifact]
    data = (build / PRODUCTS[artifact]).read_bytes()
    if sha(data) != record["sha256"]:
        raise ValueError(f"{artifact}: build identity drift")
    work = Path(record["build_receipt"]).parent / "source"
    (map_path,) = work.glob(f"obj/**/{artifact}-native.map")
    (response,) = map_path.parent.glob("*.@l")
    objects = response.read_text(encoding="ascii").split(",", 1)[0].split()[4:]
    return build_model(work, objects, map_path, libraries), parse_mz(data).program_image, data


def original_symbols(model: LinkModel, built: bytes, image: bytes) -> tuple[dict[str, int], dict[str, int], dict]:
    """Return DGROUP offsets and load-relative code addresses in `image`."""
    votes, code, storage = defaultdict(Counter), {}, defaultdict(set)
    tried = matched = 0
    for key, row in model.place.items():
        if row.kind != "CODE" or not row.size:
            continue
        module, covered = model.modules[key[0]], model.covered[key]
        # TLINK may have made a far transfer near in only one of the images.
        fixups = [fixup for fixup in module.fixups if fixup.segment == key[1]]
        masked = covered | {fixup.offset - 1 for fixup in fixups if fixup.location == 3}
        cuts = sorted({0, row.size, *(offset for offset, _ in model.symbols[key] if offset < row.size)})
        for begin, end in zip(cuts, cuts[1:]):
            if sum(at not in masked for at in range(begin, end)) < 12:
                continue
            tried += 1
            pattern = b"".join(b"." if at in masked else re.escape(built[row.start + at:row.start + at + 1])
                               for at in range(begin, end))
            found = [match.start() for match in re.finditer(b"(?=" + pattern + b")", image, re.S)]
            if len(found) != 1:
                continue
            matched += 1
            code.update({name: found[0] for offset, name in model.symbols[key] if offset == begin})
            for fixup in fixups:
                if fixup.location != 1 or fixup.self_relative or not begin <= fixup.offset < end:
                    continue
                target = model.resolve(key[0], fixup)
                if target.symbol and target.key and model.place[target.key].kind in ("DATA", "BSS"):
                    value = word(image, found[0] + fixup.offset - begin)
                    votes[target.symbol][(value - target.address + target.base) & 0xFFFF] += 1
                    # An end pointer, such as master.lib's esound+128, may name
                    # the original's next variable; it is no object of its own.
                    holder = model.place[target.key]
                    if target.address < holder.start + holder.size:
                        storage[value].add(target.address)
    data = {name: counter.most_common(1)[0][0] for name, counter in votes.items() if len(counter) == 1}
    # One original variable must be one product object, whatever its names.
    split = {f"{value:04X}": len(addresses) for value, addresses in storage.items() if len(addresses) > 1}
    return data, code, {"functions": tried, "matched": matched, "data_symbols": len(data),
                        "ambiguous": sorted(name for name, counter in votes.items() if len(counter) > 1),
                        "split_storage": split}


def program_profile(artifact: str, model: LinkModel, built: bytes, original: bytes | None) -> tuple[dict, dict]:
    publics = {name: model.place[number, segment].start + offset
               for name, (number, segment, offset) in model.definitions.items() if (number, segment) in model.place}
    base = model.group_frame["DGROUP"] * 16
    data = {name: address - base for name, address in publics.items()}
    code, match, image = publics, {}, built
    number, segment, offset = model.definitions["@input_sense$qv"]
    row = model.place[number, segment]
    length = row.start + row.size - publics["@input_sense$qv"]
    while built[publics["@input_sense$qv"] + length - 1] != 0xCB:  # RETF, then EVEN padding
        length -= 1
    if original is not None:
        image = original
        data, code, match = original_symbols(model, built, original)
        if match["split_storage"]:
            raise ValueError(f"{artifact}: original variables split in the build: {match['split_storage']}")
    if image[:1] != b"\xba":
        raise ValueError("unexpected C0 entry")
    dgroup = word(image, 1)
    entry = code["@input_sense$qv"] + length - 1
    if image[entry] != 0xCB:
        raise ValueError("input return moved")
    boundary = 0
    if artifact == "main":
        boundary = code["@gameplay_loop$qv"] + 0x1F
        # CALL [fp_23D90]; TEST BYTE PTR key_det+1, INPUT_CANCEL >> 8
        if (image[boundary - 4:boundary - 2] != b"\xff\x16"
                or image[boundary:boundary + 5] != b"\xf6\x06" + (data["_key_det"] + 1).to_bytes(2, "little") + b"\x10"):
            raise ValueError("gameplay loop boundary moved")
    return {"name": artifact, "dgroup": dgroup, "input_return": entry, "key_det": data["_key_det"],
            "boundary": boundary, "is_hit": data["_player_is_hit"] if boundary else 0,
            "signature": image[:32].hex(),
            "names": [name for name, _ in [*FIELDS[artifact], *POOLS[artifact]] if name in data],
            "fields": [(data[name], size) for name, size in FIELDS[artifact] if name in data],
            "pools": [(data[name], size) for name, size in POOLS[artifact] if name in data]}, match


def unpacked_maine(output: Path) -> bytes:
    """Unpack the original MAINE with the pinned DIET to learn its layout."""
    target = (ROOT / ".analysis/targets/th04/maine.exe").read_bytes()
    diet, dosbox, config, *_ = check_toolchain("th04-maine")
    work = output / "unpack"
    work.mkdir()
    shutil.copy2(diet, work / "DIET.EXE")
    (work / "MAINE.EXE").write_bytes(target)
    run_guest(work, dosbox, config, "diet.exe -ra maine.exe", "RESTORE.LOG")
    return parse_mz((work / "MAINE.EXE").read_bytes()).program_image


def main() -> int:
    for name in ("DISPLAY", "WAYLAND_DISPLAY"):
        os.environ.pop(name, None)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build-dir", type=Path, required=True,
                        help="product or relinked layout; with --original, the reference for symbol recovery")
    parser.add_argument("--original", action="store_true")
    parser.add_argument("--emulator-receipt", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--rank", type=int, choices=range(5), default=1)
    parser.add_argument("--stage", type=int, choices=range(7), default=0)
    parser.add_argument("--playchar", type=int, choices=(0, 1), default=0)
    parser.add_argument("--shottype", type=int, choices=(0, 1), default=0)
    parser.add_argument("--seed", type=lambda text: int(text, 0), default=0x12345678)
    parser.add_argument("--ending", choices=END_SEQUENCES,
                        help="skip MAIN and start MAINE with this fixed result")
    parser.add_argument("--dump", default="", metavar="LIST",
                        help="write out VRAM at these MAIN frames (m123) or MAINE input samples (e123)")
    parser.add_argument("--timeout", type=int, default=7200)
    args = parser.parse_args()
    output, build = args.output_dir.resolve(), args.build_dir.resolve()
    if output.exists() or not output.is_relative_to(PRIVATE / "runtime/candidates"):
        parser.error("use a fresh directory below .analysis/runtime/candidates")
    emulator = json.loads(args.emulator_receipt.read_bytes())
    observer = Path(__file__).with_name("th04_route_observer.inl")
    if (emulator["observer_source_sha256"] != sha(observer.read_bytes())
            or emulator["binary_sha256"] != sha(Path(emulator["binary"]).read_bytes())):
        raise ValueError("route emulator identity drift")
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    output.mkdir(parents=True)

    targets = {row["id"]: row for row in tomllib.loads((ROOT / "config/targets.toml").read_text())["artifacts"]}
    originals = {artifact: (ROOT / targets["th04-" + artifact]["private_path"]).read_bytes() for artifact in PRODUCTS}
    for artifact, data in originals.items():
        if sha(data) != targets["th04-" + artifact]["sha256"]:
            raise ValueError(f"original {artifact} identity drift")
    profiles, matches, installed = [], {}, {}
    for artifact in ("main", "maine"):
        model, built, data = load_product(build, artifact, libraries)
        image = None
        if args.original:
            image = parse_mz(originals["main"]).program_image if artifact == "main" else unpacked_maine(output)
            data = originals[artifact]
        profile, matches[artifact] = program_profile(artifact, model, built, image)
        profiles.append(profile)
        installed[artifact] = data
    installed["zun"] = originals["zun"] if args.original else (build / "ZUN.COM").read_bytes()
    fixture = output / "route.com"
    subprocess.run(["nasm", "-f", "bin", f"-DRANK={args.rank}", f"-DSTAGE={args.stage}", f"-DPLAYCHAR={args.playchar}",
                    f"-DSHOTTYPE={args.shottype}", f"-DSEED={args.seed}",
                    *([f"-DEND_SEQUENCE={END_SEQUENCES[args.ending]}"] if args.ending else []),
                    str(ROOT / "scripts/runtime/fixtures/pi_route.asm"), "-o", str(fixture)], check=True)
    installed["op"] = fixture.read_bytes()

    runtime = tomllib.loads((ROOT / "config/runtime.toml").read_text())
    image = (ROOT / runtime["image"]["path"]).read_bytes()
    if sha(image) != runtime["image"]["sha256"]:
        raise ValueError("original-data image identity drift")
    fs = Fat12(bytearray(image))
    folder = fs.find_entry([fs.root], b"GENSO      ")
    directory = [fs.cluster_offset(cluster) for cluster in fs.chain(u16(fs.image, folder + 26))]
    for artifact, data in installed.items():
        base, ext = PRODUCTS[artifact].split(".")
        replace_file(fs, fs.find_entry(directory, f"{base:<8}{ext}".encode("ascii")), data)
    replace_file(fs, fs.find_entry([fs.root], b"AUTOEXECBAT"), AUTOEXEC_PREFIX + b"CALL GAME.BAT\r\nOP FINISHED\r\n\x1a")
    disk = output / "execution.hdi"
    disk.write_bytes(fs.image)

    config = (ROOT / runtime["primary"]["config"]).read_bytes()
    for old, new in ((b"cycles  = fixed 8000", b"cycles  = fixed 24000"), (b"cputype = auto", b"cputype = pentium"),
                     (b"turbo   = false", b"turbo   = true")):
        if config.count(old) != 1:
            raise ValueError("unexpected emulator configuration")
        config = config.replace(old, new)
    (output / "dosbox-x.conf").write_bytes(config)
    lines = [str(len(profiles))]
    for row in profiles:
        lines.append(f"{row['name']} {row['dgroup']:x} {row['input_return']:x} {row['key_det']:x} {row['boundary']:x} "
                     f"{row['is_hit']:x} {len(row['fields'])} {len(row['pools'])}\n{row['signature']}")
        lines.extend(f"{offset:x} {size}" for offset, size in [*row["fields"], *row["pools"]])
    (output / "profile.txt").write_text("\n".join(lines) + "\n")
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               TH04_ROUTE_DUMP=args.dump, TH04_ROUTE_PROFILE=str(output / "profile.txt"), TH04_ROUTE_TRACE=str(output / "trace.txt"),
               XDG_CACHE_HOME=str(output / "cache"), XDG_CONFIG_HOME=str(output / "config"),
               XDG_DATA_HOME=str(output / "data"))
    start = time.monotonic()
    with (output / "boot.log").open("wb") as log:
        code = subprocess.run([emulator["binary"], "-defaultconf", "-defaultmapper", "-conf",
                               str(output / "dosbox-x.conf"), "-fastlaunch", "-nogui", "-nomenu", "-exit",
                               "-c", f'imgmount 2 "{disk}" -t hdd -fs none', "-c", "boot -l c"],
                              cwd=output, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=args.timeout).returncode
    complete = code == 0 and b"TH04_ROUTE_COMPLETE" in (output / "boot.log").read_bytes()
    final = disk.read_bytes()
    saved = {name.decode().strip(): sha(game_file(final, name)) for name in (b"GENSOU  SCR", b"MIKO    CFG")}
    (output / "GENSOU.SCR").write_bytes(game_file(final, b"GENSOU  SCR"))
    (output / "receipt.json").write_text(json.dumps({
        "complete": complete, "role": "original" if args.original else "build", "build": str(build),
        "route": {name: getattr(args, name) for name in ("rank", "stage", "playchar", "shottype", "seed", "ending")},
        "elapsed_seconds": round(time.monotonic() - start, 1), "emulator_sha256": emulator["binary_sha256"],
        "products": {name: sha(data) for name, data in installed.items()}, "symbol_recovery": matches,
        "fields": {row["name"]: row["names"] for row in profiles},
        "trace_sha256": sha((output / "trace.txt").read_bytes()), "saved_files": saved,
    }, indent=1) + "\n")
    print(json.dumps({"complete": complete, "output": str(output), "saved": saved}))
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())

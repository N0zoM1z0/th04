#!/usr/bin/env python3
"""Build ZUN.COM with the code and data of every embedded program moved.

Takes the component objects of a finished product build. The unchanged relink
must reproduce that build's flat payload. The moved build inserts filler that
execution never reaches:

- launcher selector: after its message, which `jmp short dispatch` skips, so
  its code and the directory behind it move;
- ONGCHK: after the DOS exit in `start`;
- ZUNINIT: after `start`, which only jumps to the installer, so the resident
  interrupt handlers move;
- MEMCHK and RES_HUMA: a padding object behind C0T, which moves their CODE,
  DATA and BSS.

The references of every relinked program are checked against its OMF fixups.
The output directory holds a complete build with the moved ZUN.COM.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil

from audit_th04_dos_pi import EXES, PRIVATE, ROOT, TLINK, map_rows, public_segments, run, segment_object, sha
from build_zun_composite import flat_payload
from lib.link_model import LinkModel, check_fixups
from lib.omf_link import read_library, read_module
from replay_diet145f import check_toolchain, run_once
from replay_th04_zun_selector import RUNNER, TASM

COM_BASE = 0x100
ASM_PADDING = {
    "selector": ("src/zun/launcher/selector.asm", "missing_program db 'No COM-Soft !!!', 13, 10, 10, '$'\n"),
    "ongchk": ("src/zun/ongchk/ongchk.asm", "    mov al,[exit_status]\n    int 21h\n"),
    "zuninit": ("src/zun/zuninit/interrupt_ui.asm", "ZUNINIT_START endp\n"),
}


def component_inputs(prefix: Path) -> dict[str, tuple[Path, list[str], str]]:
    """Name -> (directory of the original link, its objects, its libraries)."""
    def sibling(name: str) -> Path:
        return prefix.with_name(f"{prefix.name}-{name}")
    return {
        "selector": (sibling("selector") / "a", ["selector0.obj"], ""),
        "ongchk": (sibling("ongchk") / "a", ["ongchk0.obj"], ""),
        "zuninit": (sibling("zuninit") / "a", [f"zuninit{index}.obj" for index in range(6)], ""),
        "memchk": (sibling("memchk") / "a", ["c0t.obj", "memchk0.obj", "memchk1.obj", "memchk2.obj"],
                   "emu.lib maths.lib ct.lib"),
        "resident": (sibling("resident-a") / "source/obj",
                     ["c0t.obj", "cfg_init.obj", "main.obj", *(f"asm{index:02d}.obj" for index in range(16))], "ct.lib"),
    }


def link(work: Path, name: str, objects: list[str], libraries: str) -> tuple[bytes, Path]:
    output = f"{name}.com"
    (work / "link.rsp").write_text(f"-c -s -t {' '.join(objects)},{output},{name}.map,{libraries}\r\n", encoding="ascii")
    run(work, f"{name}-link.log", str(RUNNER), "-e", "-x", "tlink", "@link.rsp")
    return (work / output).read_bytes(), work / f"{name}.map"


def check_com(work: Path, data: bytes, map_path: Path, objects: list[str], libraries: dict) -> tuple[dict[str, int], int]:
    """Check every reference; return the publics' addresses and the count."""
    modules = {}
    for name in objects:
        path = TLINK.parents[1] / "LIB/C0T.OBJ" if name == "c0t.obj" else work / name
        modules[name] = read_module(path.read_bytes())
    model = LinkModel(map_rows(map_path), modules, libraries)
    result = check_fixups(model, bytes(COM_BASE) + data, [])
    if result["problems"]:
        raise ValueError(f"{map_path.stem}: {result['problems'][:5]}")
    return {name: model.place[number, segment].start + offset
            for name, (number, segment, offset) in model.definitions.items()
            if (number, segment) in model.place}, sum(result["counts"].values())


def main() -> None:
    for name in ("DISPLAY", "WAYLAND_DISPLAY"):
        os.environ.pop(name, None)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--padding", type=int, default=35)
    args = parser.parse_args()
    baseline, output = args.baseline.resolve(), args.output_dir.resolve()
    if output.exists() or not output.is_relative_to(PRIVATE) or not 0 < args.padding < 80:
        parser.error("use a fresh private output directory and 1 to 79 bytes of padding")
    manifest = json.loads((baseline / "build.json").read_bytes())
    packed = Path(manifest["products"]["zun"]["build_receipt"]).parent
    expected = (packed / "a.flat.bin").read_bytes()
    parts = component_inputs(packed)
    libraries = {}
    for name in ("CT", "MATHS", "EMU"):
        for key, module in read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()).items():
            libraries.setdefault(key, module)
    tails = packed.with_name(packed.name + "-launcher_tails") / "a"
    usage = (ROOT / "src/zun/launcher/usage.txt").read_text(encoding="utf-8").replace("\n", "\r\n").encode("cp932")
    report = {"padding": args.padding, "programs": {}}
    flats = {}
    with (PRIVATE / "native-build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        output.mkdir(parents=True)
        built = {"control": {}, "moved": {}}
        for name, (source, objects, names) in parts.items():
            work = output / name
            work.mkdir()
            for item in objects:
                if item != "c0t.obj":
                    shutil.copyfile(source / item, work / item)
            built["control"][name], map_path = link(work, name, objects, names)
            before, checked = check_com(work, built["control"][name], map_path, objects, libraries)
            moved = list(objects)
            if name in ASM_PADDING:
                path, anchor = ASM_PADDING[name]
                text = (ROOT / path).read_text(encoding="utf-8")
                if text.count(anchor) != 1:
                    raise ValueError(f"{name}: padding anchor must occur once")
                text = text.replace(anchor, anchor + f"    db {args.padding} dup(0CCh)\n")
                (work / "padded.asm").write_bytes(text.encode("cp932"))
                run(work, "padded.log", str(TASM), "/m", "/mx", "/kh32768", "padded.asm,padded.obj")
                moved[0] = "padded.obj"
            else:
                segments = [(found[0], args.padding) for (kind, segment), found in public_segments(map_rows(map_path)).items()
                            if segment in ("_TEXT", "_DATA", "_BSS")]
                moved.insert(1, segment_object(work, "pad", segments))
            built["moved"][name], map_path = link(work, name + "m", moved, names)
            after, _ = check_com(work, built["moved"][name], map_path, moved, libraries)
            if before.keys() != after.keys():
                raise ValueError(f"{name}: public symbols changed")
            report["programs"][name] = {
                "references": checked, "publics": len(before),
                "publics_moved": sum(before[symbol] != after[symbol] for symbol in before),
                "grown": len(built["moved"][name]) - len(built["control"][name])}
        for label, programs in built.items():
            flats[label], _ = flat_payload(
                usage, programs["selector"], tuple(programs[name] for name in ("ongchk", "zuninit", "resident", "memchk")),
                (tails / "moveup.bin").read_bytes(), (tails / "custom.bin").read_bytes(), moved_stub=label == "moved")
        if flats["control"] != expected:
            raise ValueError("unchanged relink does not reproduce the flat ZUN payload")
        candidate = output / "zun.flat.bin"
        candidate.write_bytes(flats["moved"])
        diet, dosbox, config, options, _ = check_toolchain("th04-zun")
        result = run_once("diet", candidate, output, "ZUN.COM", diet, dosbox, config, options)
        shutil.copyfile(result["packed_path"], output / "ZUN.COM")
    data = (output / "ZUN.COM").read_bytes()
    products = dict(manifest["products"], zun={"file": "ZUN.COM", "size": len(data), "sha256": sha(data),
                                               "build_receipt": str(output / "zun-pi.json")})
    for name in EXES.values():
        shutil.copyfile(baseline / name, output / name)
    report["control_flat_sha256"], report["zun_sha256"] = sha(expected), sha(data)
    (output / "zun-pi.json").write_text(json.dumps(report, indent=2) + "\n")
    (output / "build.json").write_text(json.dumps(dict(
        manifest, run_id=output.name, products=products,
        acceptance="private ZUN.COM position independence diagnostic"), indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

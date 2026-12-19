#!/usr/bin/env python3
"""List where a product build's game code and text differ from the original.

Each function of the product's own modules is searched in the original image
with every linker-fixed field masked. For a function that is not found, the
instructions of the best-aligned original region are compared, and differing
immediates or displacements are reported. Every NUL-terminated text of the
product's initialized data must also occur in the original. The product's
replacements for master.lib functions do not match by design; restrict the
report with `--source src/main` or similar.

For each function found, every fixed-up field must also name the same
symbol in the original: data references are compared with the recovered
DGROUP address and near or far code references with the function's original
address. A function that matches at several places, such as helpers that
differ only in their data, is found where all its references fit. This
found the ending picture position, the Extra rank row and the OP sound
setup text. Differences are leads to check against the original, not errors.
"""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts/probes")]
from capstone import CS_ARCH_X86, CS_MODE_16, Cs  # noqa: E402
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG  # noqa: E402

from capture_th04_pi_route import load_product, original_symbols  # noqa: E402
from audit_th04_dos_pi import TLINK  # noqa: E402
from lib.link_model import word  # noqa: E402
from lib.omf_link import read_library  # noqa: E402
from lib.pc98 import parse_mz  # noqa: E402
from replay_diet145f import check_toolchain  # noqa: E402
from roundtrip_diet_target import run_guest  # noqa: E402

TARGETS = {"main": "main.exe", "op": "op.exe", "maine": "maine.exe"}


def original_image(artifact: str, work: Path) -> bytes:
    target = ROOT / ".analysis/targets/th04" / TARGETS[artifact]
    if artifact == "main":
        return parse_mz(target.read_bytes()).program_image
    diet, dosbox, config, *_ = check_toolchain(f"th04-{artifact}")
    shutil.copy2(diet, work / "DIET.EXE")
    shutil.copy2(target, work / f"{artifact.upper()}.EXE")
    run_guest(work, dosbox, config, f"diet.exe -ra {artifact}.exe", "RESTORE.LOG")
    return parse_mz((work / f"{artifact.upper()}.EXE").read_bytes()).program_image


def instructions(code: bytes, covered: set[int]) -> list[tuple[str, str, list, int]]:
    """(mnemonic, operand shape, values without a fixup, offset) per instruction."""
    decoder = Cs(CS_ARCH_X86, CS_MODE_16)
    decoder.detail = True
    decoder.skipdata = True
    result = []
    for ins in decoder.disasm(code, 0):
        if not ins.id or ins.mnemonic.startswith(("j", "loop", "call", "lcall")):
            result.append((ins.mnemonic if ins.id else "db", "", [], ins.address))
            continue
        shape, values = [], []
        for op in ins.operands:
            if op.type == X86_OP_REG:
                shape.append(ins.reg_name(op.reg))
            elif op.type == X86_OP_IMM:
                shape.append(f"i{op.size}")
                values.append(None if ins.address + ins.imm_offset in covered else op.imm & 0xFFFFFFFF)
            elif op.type == X86_OP_MEM:
                base = ins.reg_name(op.mem.base) if op.mem.base else ""
                index = ins.reg_name(op.mem.index) if op.mem.index else ""
                shape.append(f"m{op.size}[{base}{index}]")
                values.append(None if ins.address + ins.disp_offset in covered else op.mem.disp & 0xFFFF)
        result.append((ins.mnemonic, ",".join(shape), values, ins.address))
    return result


def locate(body: bytes, masked: set[int], image: bytes) -> int | None:
    """Most-voted original start for unique unmasked runs of the function."""
    for length in (24, 16, 12, 9):
        votes: dict[int, int] = {}
        for start in range(0, len(body) - length, 3):
            if any(start + at in masked for at in range(length)):
                continue
            found = image.find(body[start:start + length])
            if found >= 0 and image.find(body[start:start + length], found + 1) < 0:
                votes[found - start] = votes.get(found - start, 0) + 1
        if votes:
            return max(votes, key=lambda key: sum(count for other, count in votes.items() if abs(other - key) < 200))
    return None


def check_references(model, key, begin: int, end: int, at: int, image: bytes, data: dict, code: dict,
                     out: dict) -> None:
    """Each fixed-up field must name the same symbol in the original."""
    module, row = model.modules[key[0]], model.place[key]
    for fixup in module.fixups:
        if fixup.segment != key[1] or not begin <= fixup.offset < end:
            continue
        target = model.resolve(key[0], fixup)
        if not target.symbol or not target.key:
            out["unknown"] += 1
            continue
        addend = target.address - target.base
        site = at + fixup.offset - begin
        kind = model.place[target.key].kind
        expected = actual = None
        near = True
        if kind in ("DATA", "BSS") and fixup.location in (1, 5) and not fixup.self_relative:
            if target.symbol in data:
                expected, actual = (data[target.symbol] + addend) & 0xFFFF, word(image, site)
        elif kind == "CODE" and target.symbol in code:
            expected = code[target.symbol] + addend
            if fixup.self_relative:
                actual = site + 2 + word(image, site) - (0x10000 if word(image, site) >= 0x8000 else 0)
            elif fixup.location == 3 and image[site - 1] in (0x9A, 0xEA):
                actual, near = word(image, site + 2) * 16 + word(image, site), False
            elif fixup.location == 3 and image[site - 1:site + 2] in (b"\x90\x0e\xe8", b"\x90\x90\xe9"):
                actual = site + 4 + word(image, site + 2) - (0x10000 if word(image, site + 2) >= 0x8000 else 0)
        if kind == "CODE" and near and expected is not None and actual is not None:
            # A near transfer wraps within its 64 KiB code segment.
            actual = expected if (actual - expected) % 0x10000 == 0 else actual
        if expected is None or actual is None:
            out["unknown"] += 1
        elif expected == actual:
            out["same"] += 1
        else:
            out["different"].append(f"{module.name}:{row.name}+{fixup.offset:04X} {target.symbol}{addend:+d}: "
                                    f"original {actual:X}, expected {expected:X}")


def compare(artifact: str, build: Path, sources: tuple[str, ...]) -> dict:
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    model, built, _ = load_product(build, artifact, libraries)
    with tempfile.TemporaryDirectory(dir=ROOT / ".analysis") as work:
        image = original_image(artifact, Path(work))
    original_data, original_code, _ = original_symbols(model, built, image)
    result = {"matched": 0, "unmatched": [], "texts_not_in_original": [],
              "references": {"same": 0, "different": [], "unknown": 0}}
    for key, row in model.place.items():
        module = model.modules[key[0]]
        if key[0] >= model.product or not row.size or not module.name.replace("\\", "/").startswith(sources):
            continue
        covered = model.covered[key]
        if row.kind != "CODE":
            data = built[row.start:row.start + row.size]
            for text in re.finditer(rb"[\x20-\x7e\x81-\xfc]{4,}\0", data):
                if not covered & set(range(*text.span())) and text.group() not in image:
                    result["texts_not_in_original"].append(
                        {"module": module.name, "offset": text.start(), "text": text.group()[:-1].decode("cp932", "replace")})
            continue
        far = {fixup.offset - 1 for fixup in module.fixups if fixup.segment == key[1] and fixup.location == 3}
        cuts = sorted({0, row.size, *(offset for offset, _ in model.symbols[key] if offset < row.size)})
        for begin, end in zip(cuts, cuts[1:]):
            masked = {at - begin for at in covered | far if begin <= at < end}
            if end - begin - len(masked) < 8:
                continue
            body = built[row.start + begin:row.start + end]
            pattern = b"".join(b"." if at in masked else re.escape(body[at:at + 1]) for at in range(len(body)))
            found = [match.start() for match in re.finditer(b"(?=" + pattern + b")", image, re.S)]
            if len(found) > 1:
                # Functions that differ only in their data references, such as
                # the four *_free() helpers, match at several places. Keep the
                # places whose references all name the expected symbols.
                fitting = []
                for at in found:
                    trial = {"same": 0, "different": [], "unknown": 0}
                    check_references(model, key, begin, end, at, image, original_data, original_code, trial)
                    if trial["same"] and not trial["different"]:
                        fitting.append(at)
                found = fitting[:1] if fitting else found
                # Copies without a deciding reference, such as the seg1 and
                # seg3 duplicates of a helper, correspond one to one when the
                # product has the same number of them.
                if len(found) > 1 and not fitting:
                    copies = re.findall(b"(?=" + pattern + b")", built, re.S)
                    if len(copies) == len(found):
                        found = found[:1]
            if len(found) == 1:
                result["matched"] += 1
                check_references(model, key, begin, end, found[0], image, original_data, original_code,
                                 result["references"])
                continue
            name = next((symbol for offset, symbol in model.symbols[key] if offset == begin), f"+{begin:04X}")
            entry = {"module": module.name, "function": name, "size": len(body), "values": [], "changed_blocks": 0}
            start = locate(body, masked, image)
            if start is not None:
                ours = instructions(body, masked)
                theirs = instructions(image[max(start, 0):max(start, 0) + len(body) + 256], set())
                entry["original_offset"] = f"{start:05X}"
                for tag, a1, a2, b1, b2 in SequenceMatcher(None, [x[:2] for x in ours], [x[:2] for x in theirs], False).get_opcodes():
                    if tag != "equal":
                        entry["changed_blocks"] += a2 > a1
                        continue
                    for mine, other in zip(ours[a1:a2], theirs[b1:b2]):
                        for value, expected in zip(mine[2], other[2]):
                            if value is not None and value != expected:
                                entry["values"].append(f"+{mine[3]:X} {mine[0]} {mine[1]}: {value:X}, original {expected:X}")
            result["unmatched"].append(entry)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--only", nargs="+", choices=TARGETS, default=list(TARGETS))
    # M5A.CPP is the Mugetsu unit compiled by the PC-98 IDE, which names the
    # module after its fixed project source.
    parser.add_argument("--source", nargs="+", default=["src/main", "src/op", "src/maine", "th04/", "M5A.CPP"],
                        help="module name prefixes to report")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = {artifact: compare(artifact, args.build_dir.resolve(), tuple(args.source)) for artifact in args.only}
    if args.output:
        args.output.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for artifact, result in report.items():
        print(f"{artifact}: {result['matched']} functions found, {len(result['unmatched'])} not found, "
              f"{len(result['texts_not_in_original'])} texts not in the original")
        references = result["references"]
        print(f"  references of found functions: {references['same']} name the same original symbol, "
              f"{len(references['different'])} differ, {references['unknown']} not checkable")
        for line in references["different"][:20]:
            print(f"  reference {line}")
        for entry in result["unmatched"]:
            if entry["values"]:
                print(f"  {entry['module']} {entry['function']}: " + "; ".join(entry["values"][:4]))
        for entry in result["texts_not_in_original"]:
            print(f"  text {entry['module']}+{entry['offset']:X}: {entry['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

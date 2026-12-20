#!/usr/bin/env python3
"""List where a product build's game code and text differ from the original.

Each function of the product's own modules is searched in the original image
with every linker-fixed field masked. For a function that is not found, the
instructions of the best-aligned original region are compared, and differing
immediates or displacements are reported. Every NUL-terminated text of the
product's initialized data must also occur in the original. `--source`
selects the modules to report by name prefix: the default is the game code,
`--source src th04/ M5A.CPP` adds the shared code and master.lib.

For each function found, every fixed-up field must also name the same
symbol in the original: data references are compared with the recovered
DGROUP address and near or far code references with the function's original
address. A function that matches at several places, such as helpers that
differ only in their data, is found where all its references fit. This
found the ending picture position, the Extra rank row and the OP sound
setup text.

Initialized data is compared through what found code references: each
DGROUP reference, and each pointer inside data mapped that way, ties a
product address to an original one, and a piece runs to the next such place
on both sides, so the comparison does not depend on how either program
orders its data. Relocations are mapped through the found code and data,
which shows a far call that TLINK made near in one program only. The
original OP and MAINE are unpacked with the pinned DIET. Differences are
leads to check against the original, not errors.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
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


def original_mz(artifact: str, work: Path):
    """The original program, unpacked by the pinned DIET where it is packed."""
    target = ROOT / ".analysis/targets/th04" / TARGETS[artifact]
    if artifact == "main":
        return parse_mz(target.read_bytes())
    diet, dosbox, config, *_ = check_toolchain(f"th04-{artifact}")
    shutil.copy2(diet, work / "DIET.EXE")
    shutil.copy2(target, work / f"{artifact.upper()}.EXE")
    run_guest(work, dosbox, config, f"diet.exe -ra {artifact}.exe", "RESTORE.LOG")
    return parse_mz((work / f"{artifact.upper()}.EXE").read_bytes())


def original_image(artifact: str, work: Path) -> bytes:
    return original_mz(artifact, work).program_image


def code_regions(model, built: bytes, image: bytes) -> list[tuple[int, int, int, str]]:
    """(product start, end, original start, name) of every code piece found once."""
    regions = []
    for key, row in model.place.items():
        if row.kind != "CODE" or not row.size:
            continue
        module = model.modules[key[0]]
        masked_all = model.covered[key] | {fixup.offset - 1 for fixup in module.fixups
                                           if fixup.segment == key[1] and fixup.location == 3}
        cuts = sorted({0, row.size, *(offset for offset, _ in model.symbols[key] if offset < row.size)})
        for begin, end in zip(cuts, cuts[1:]):
            masked = {at - begin for at in masked_all if begin <= at < end}
            if end - begin - len(masked) < 8:
                continue
            body = built[row.start + begin:row.start + end]
            pattern = b"".join(b"." if at in masked else re.escape(body[at:at + 1]) for at in range(len(body)))
            found = [match.start() for match in re.finditer(b"(?=" + pattern + b")", image, re.S)]
            if len(found) == 1:
                name = next((symbol for offset, symbol in model.symbols[key] if offset == begin), f"{module.name}+{begin:X}")
                regions.append((row.start + begin, row.start + end, found[0], name))
    return regions


def compare_data(model, built: bytes, image: bytes, regions: list[tuple[int, int, int, str]],
                 sources: tuple[str, ...], relocated: set[int]) -> tuple[dict, list]:
    """Compare the initialized data that found code references.

    Every DGROUP reference of a found function ties a product address to an
    original one, and so do the near and far pointers inside data mapped this
    way, such as string tables: a pointer counts where its piece still
    matches, and a far one only where the original relocates its segment.
    A piece of data runs from such an anchor to
    the next anchor on both sides, which keeps objects apart however the two
    layouts order them; bytes a fixup covers are masked. Returns the result
    and the mapped data regions."""
    dgroup = model.group_frame["DGROUP"]
    original_base = word(image, 1) * 16

    def is_data(target) -> bool:
        # A field may name an indexed table's base outside its object, such
        # as _bgm_play()'s note_dat - 130; that is no place of its own.
        if target.key is None or model.place[target.key].kind != "DATA" or target.address < target.base:
            return False
        holder = model.place[target.key]
        return holder.start <= target.address < holder.start + holder.size

    def original_target(fixup, target, at: int) -> int | None:
        if fixup.location == 1 and target.frame == dgroup:
            return original_base + word(image, at)
        if fixup.location == 3 and at + 2 in relocated:
            return word(image, at + 2) * 16 + word(image, at)
        return None

    votes = defaultdict(Counter)
    for start, end, original, _ in regions:
        key = next(key for key, row in model.place.items()
                   if row.kind == "CODE" and row.start <= start < row.start + row.size)
        row = model.place[key]
        for fixup in model.modules[key[0]].fixups:
            site = row.start + fixup.offset
            if fixup.segment != key[1] or fixup.self_relative or not start <= site < end:
                continue
            target = model.resolve(key[0], fixup)
            if is_data(target) and fixup.location == 1:
                value = original_target(fixup, target, original + site - start)
                if value is not None:
                    votes[target.address][value] += 1

    def pieces(anchors: dict[int, int]) -> list[tuple[int, int, int, tuple]]:
        original_anchors = sorted(set(anchors.values()))
        result = []
        for key, row in model.place.items():
            if row.kind != "DATA" or not row.size:
                continue
            inside = sorted(address for address in anchors if row.start <= address < row.start + row.size)
            for index, address in enumerate(inside):
                original = anchors[address]
                following = [other for other in original_anchors if other > original]
                end = min(inside[index + 1] if index + 1 < len(inside) else row.start + row.size,
                          address + (following[0] - original if following else row.size))
                result.append((address, end, original, key))
        return result

    data_votes = defaultdict(Counter)
    while True:
        merged = defaultdict(Counter, {address: Counter(counter) for address, counter in votes.items()})
        for address, counter in data_votes.items():
            merged[address].update(counter)
        anchors = {address: counter.most_common(1)[0][0] for address, counter in merged.items() if len(counter) == 1}
        found = defaultdict(Counter)
        for start, end, original, key in pieces(anchors):
            row = model.place[key]
            # Where the layouts part, a field no longer sits at its place.
            same = next((at for at in range(start, end) if at - row.start not in model.covered[key]
                         and (original + at - start >= len(image) or built[at] != image[original + at - start])), end)
            for fixup in model.modules[key[0]].fixups:
                site = row.start + fixup.offset
                if fixup.segment != key[1] or fixup.self_relative or not start <= site < same:
                    continue
                target = model.resolve(key[0], fixup)
                if is_data(target):
                    value = original_target(fixup, target, original + site - start)
                    if value is not None:
                        found[target.address][value] += 1
        if found == data_votes:
            break
        data_votes = found

    result = {"anchors": len(anchors), "bytes": 0, "different": [],
              "conflicting_anchors": len(merged) - len(anchors)}
    data_regions = []
    for address, end, original, key in pieces(anchors):
        row, module = model.place[key], model.modules[key[0]]
        data_regions.append((address, end, original, f"{module.name}+{address - row.start:X}"))
        if key[0] >= model.product or not module.name.replace("\\", "/").startswith(sources):
            continue
        ours, theirs = built[address:end], image[original:original + end - address]
        differ = [at for at in range(len(ours))
                  if address - row.start + at not in model.covered[key]
                  and (at >= len(theirs) or ours[at] != theirs[at])]
        result["bytes"] += len(ours)
        if differ:
            symbol = max(((offset, name) for offset, name in model.symbols[key]
                          if offset <= address - row.start), default=(0, "(segment)"))
            result["different"].append({"module": module.name, "at": f"{symbol[1]}+{address - row.start - symbol[0]:X}",
                                        "size": len(ours), "differing_bytes": len(differ), "first": differ[0],
                                        "product": ours[differ[0]:differ[0] + 16].hex(),
                                        "original": theirs[differ[0]:differ[0] + 16].hex()})
    return result, data_regions


def compare_relocations(product_mz, original, regions: list[tuple[int, int, int, str]]) -> dict:
    """Map the product's relocation sites into the original through the found code and data."""
    ours = sorted(item.linear for item in product_mz.relocations)
    theirs = {item.linear for item in original.relocations}
    regions = sorted(regions)
    starts = [start for start, *_ in regions]
    import bisect
    mapped, unmapped = {}, 0
    for site in ours:
        at = bisect.bisect_right(starts, site) - 1
        if at >= 0 and regions[at][0] <= site < regions[at][1]:
            start, end, original_start, name = regions[at]
            mapped[original_start + site - start] = name
        else:
            unmapped += 1
    covered = sorted((original_start, original_start + end - start, name)
                     for start, end, original_start, name in regions)
    def holder(site: int) -> str | None:
        for begin, end, name in covered:
            if begin <= site < end:
                return name
        return None
    extra = [{"original": f"{site:05X}", "in": name} for site, name in sorted(mapped.items()) if site not in theirs]
    missing = [{"original": f"{site:05X}", "in": holder(site)} for site in sorted(theirs)
               if site not in mapped and holder(site) is not None]
    return {"product": len(ours), "original": len(theirs), "mapped": len(mapped), "unmapped_product": unmapped,
            "original_outside_found_code_and_data": sum(1 for site in theirs if holder(site) is None),
            "product_only": extra, "original_only": missing}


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
    model, built, product_exe = load_product(build, artifact, libraries)
    with tempfile.TemporaryDirectory(dir=ROOT / ".analysis") as work:
        original = original_mz(artifact, Path(work))
    image = original.program_image
    original_data, original_code, _ = original_symbols(model, built, image)
    result = {"matched": 0, "unmatched": [], "texts_not_in_original": [],
              "references": {"same": 0, "different": [], "unknown": 0}}
    regions = code_regions(model, built, image)
    result["data"], data_regions = compare_data(model, built, image, regions, sources,
                                                {item.linear for item in original.relocations})
    result["relocations"] = compare_relocations(parse_mz(product_exe), original, regions + data_regions)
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
        data = result["data"]
        print(f"  data: {data['anchors']} referenced places, {data['bytes']} bytes compared, "
              f"{len(data['different'])} pieces differ, {data['conflicting_anchors']} places with conflicting votes")
        for entry in data["different"][:30]:
            print(f"  data {entry['module']} {entry['at']}+{entry['first']:X}: "
                  f"{entry['differing_bytes']} bytes, {entry['product']} / original {entry['original']}")
        relocations = result["relocations"]
        print(f"  relocations: {relocations['product']} in the product, {relocations['original']} in the original, "
              f"{relocations['mapped']} mapped; {len(relocations['product_only'])} only in the product, "
              f"{len(relocations['original_only'])} only in the original, "
              f"{relocations['original_outside_found_code_and_data']} original ones outside found code and data")
        for entry in relocations["product_only"][:20]:
            print(f"  relocation only in the product at {entry['original']} in {entry['in']}")
        for entry in relocations["original_only"][:20]:
            print(f"  relocation only in the original at {entry['original']} in {entry['in']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

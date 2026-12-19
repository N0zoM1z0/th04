#!/usr/bin/env python3
"""Screen literals that reach an address use through registers.

Only MOV/PUSH immediates without a fixup are followed. Each use is classified
from the linked image: `index` if the using instruction's own displacement
has a fixup, so the literal only selects an element; `patched` if a
CS-relative store overwrites the immediate before use; otherwise `review`.
"""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from capstone import CS_AC_WRITE, CS_GRP_CALL, CS_GRP_IRET, CS_GRP_JUMP, CS_GRP_RET
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_CS

from audit_th04_dos_pi import EXES, PRIVATE, TLINK, build_model, check, sha
from lib.link_model import LinkModel, decode
from lib.omf_link import read_library
from lib.pc98 import parse_mz

REGISTER_FAMILIES = {
    register: names.split()[0]
    for names in ("ax eax ah al", "bx ebx bh bl", "cx ecx ch cl", "dx edx dh dl",
                  "si esi", "di edi", "bp ebp", "sp esp")
    for register in names.split()
}
SEGMENTS = {"ds", "es", "ss", "fs", "gs"}
BRANCH_GROUPS = (CS_GRP_CALL, CS_GRP_IRET, CS_GRP_JUMP, CS_GRP_RET)
ARITHMETIC = {"add", "sub", "and", "or", "shl", "shr", "sar", "inc", "dec", "neg",
              "not", "adc", "sbb"}


def literal_uses(block: list, covered: set[int]) -> list[tuple]:
    """Follow literals without a fixup to address uses inside one block.

    Literals pass through register operations and adjacent PUSH/POP. The
    local state is cleared at control transfers. Returns (literal instruction,
    immediate offset, using instruction) triples.
    """
    registers = {}
    pushed = ()
    hits = []
    for instruction in block:
        if not instruction.id:
            registers.clear()
            pushed = ()
            continue

        def family(register):
            name = instruction.reg_name(register)
            return REGISTER_FAMILIES.get(name, name)

        def seeds(register):
            return registers.get(family(register), ())

        operands = instruction.operands
        mnemonic = instruction.mnemonic
        branch = any(instruction.group(group) for group in BRANCH_GROUPS)
        literal = ()
        if (mnemonic in {"mov", "push"} and operands[-1].type == X86_OP_IMM
                and instruction.imm_size):
            at = instruction.address + instruction.imm_offset
            if at not in covered:
                literal = ((at, f"{mnemonic} {instruction.op_str}"),)

        use = set()
        for operand in operands:
            if operand.type == X86_OP_MEM and mnemonic != "lea":
                use.update(seeds(operand.mem.base))
                use.update(seeds(operand.mem.index))
            elif branch and operand.type == X86_OP_REG:
                use.update(seeds(operand.reg))
        if mnemonic == "mov" and operands[0].type == X86_OP_REG:
            if family(operands[0].reg) in SEGMENTS and operands[1].type == X86_OP_REG:
                use.update(seeds(operands[1].reg))
        if mnemonic == "pop" and operands[0].type == X86_OP_REG:
            if family(operands[0].reg) in SEGMENTS:
                use.update(pushed)
        hits.extend((*literal_use, instruction) for literal_use in sorted(use))

        result = ()
        if mnemonic == "mov" and operands[0].type == X86_OP_REG:
            result = literal or (seeds(operands[1].reg) if operands[1].type == X86_OP_REG else ())
            if operands[0].size == 1:
                result = tuple(set(result) | set(seeds(operands[0].reg)))
        elif mnemonic == "lea":
            result = tuple(set(seeds(operands[1].mem.base)) | set(seeds(operands[1].mem.index)))
        elif mnemonic in ARITHMETIC and operands[0].type == X86_OP_REG:
            result = seeds(operands[0].reg)
        elif mnemonic == "pop":
            result = pushed

        pushed = ()
        if mnemonic == "push":
            pushed = literal or (seeds(operands[0].reg) if operands[0].type == X86_OP_REG else ())
        for register in instruction.regs_access()[1]:
            registers.pop(family(register), None)
        if result and operands[0].type == X86_OP_REG:
            registers[family(operands[0].reg)] = result
        if branch or mnemonic.startswith("loop") or mnemonic in {"int", "int3"}:
            registers.clear()
            pushed = ()
    return hits


def patched_fields(model: LinkModel, image: bytes) -> set[int]:
    """Load addresses written by direct CS-relative stores."""
    fields = set()
    for key, row in model.place.items():
        if row.kind != "CODE" or not row.size:
            continue
        frame = model.frame_of(*key) * 16
        for block in decode(model, image, key):
            for instruction in block:
                for operand in instruction.operands if instruction.id else ():
                    if (operand.type == X86_OP_MEM and operand.mem.segment == X86_REG_CS
                            and not operand.mem.base and not operand.mem.index
                            and operand.access & CS_AC_WRITE):
                        start = frame + (operand.mem.disp & 0xFFFF)
                        fields.update(range(start, start + operand.size))
    return fields


def scan(artifact: str, baseline: Path, product: dict, libraries: dict) -> dict:
    receipt_path = Path(product["build_receipt"]).resolve()
    if not receipt_path.is_relative_to(PRIVATE):
        raise ValueError("product link receipt is outside .analysis")
    work = receipt_path.parent / "source"
    (map_path,) = work.glob(f"obj/**/{artifact}-native.map")
    (response,) = [path for path in work.glob("obj/**/*.@l") if path.parent == map_path.parent]
    data = (baseline / EXES[artifact]).read_bytes()
    if sha(data) != product["sha256"]:
        raise ValueError(f"{artifact}: linked MZ identity drift")
    linked = parse_mz(data)
    objects = response.read_text(encoding="ascii").split(",", 1)[0].split()[4:]
    model = build_model(work, objects, map_path, libraries)
    check(model, linked)
    image, patched = linked.program_image, patched_fields(model, linked.program_image)
    counts, scanned, review = Counter(), 0, []
    for key, row in model.place.items():
        if row.kind != "CODE" or not row.size or key[0] >= model.product:
            continue
        scanned += row.size
        covered = model.covered[key]
        for block in decode(model, image, key):
            for at, producer, use in literal_uses(block, covered):
                if row.start + at in patched:
                    counts["patched"] += 1
                elif use.disp_size == 2 and use.address + use.disp_offset in covered:
                    counts["index"] += 1
                else:
                    counts["review"] += 1
                    review.append({"module": row.module, "segment": row.name, "at": f"{use.address:04X}",
                                   "literal": producer, "use": f"{use.mnemonic} {use.op_str}"})
    return {"exe_sha256": sha(data), "scanned_code_bytes": scanned, "uses": dict(counts), "review": review}


def main() -> None:
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    baseline, output = args.baseline.resolve(), args.output.resolve()
    if output.exists() or not baseline.is_relative_to(PRIVATE) or not output.is_relative_to(PRIVATE):
        parser.error("use a private build and a fresh output below .analysis")
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    products = json.loads((baseline / "build.json").read_bytes())["products"]
    result = {artifact: scan(artifact, baseline, products[artifact], libraries) for artifact in EXES}
    output.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for artifact, details in result.items():
        print(artifact, details["scanned_code_bytes"], "code bytes,", details["uses"])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Run the original and the product super_put() on the same sprites in a CPU.

The original MAIN's master.lib SUPER_PUT (MAIN 0000:2F54, also in OP and
MAINE) does not clip: it computes y*80 + x/8 in 16 bits and adds 80 per row,
so sprites off the screen wrap into the next row or write behind row 399. It
draws through the GRCG. The product, which once wrote the four planes
directly, now links that same master.lib code. Both are run under Unicorn on random positions, widths and heights, including
off-screen ones, and the four 32 KiB planes must be identical.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from unicorn import UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_MEM_WRITE, UC_MODE_16, Uc
from unicorn.x86_const import (UC_X86_INS_OUT, UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES,
                               UC_X86_REG_SP, UC_X86_REG_SS)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts/probes")]
from audit_th04_dos_pi import TLINK  # noqa: E402
from capture_th04_pi_route import load_product  # noqa: E402
from lib.link_model import word  # noqa: E402
from lib.omf_link import read_library  # noqa: E402
from lib.pc98 import parse_mz  # noqa: E402

LOAD = 0x1000          # load segment of both programs
PATTERN = 0x7000       # segment holding the test pattern
STACK = 0x6000
RETURN = 0x5000        # far return address 5000:0100 ends the run
# Original MAIN: SUPER_PUT entry and its DGROUP tables.
ORIGINAL_ENTRY = 0x2F54
ORIGINAL_PATDATA = 0x2AC4
ORIGINAL_PATSIZE = 0x2EC4
PLANES = (0x8000, 0x8800, 0x9000, 0x9800)  # product VRAM plane segments in the test


def relocated(mz) -> bytes:
    image = bytearray(mz.program_image)
    for relocation in mz.relocations:
        at = relocation.linear
        image[at:at + 2] = ((word(image, at) + LOAD) & 0xFFFF).to_bytes(2, "little")
    return bytes(image)


def run(image: bytes, cs: int, ip: int, ds: int, args: list[int], setup, grcg: bool) -> list[bytes]:
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 0x110000)
    cpu.mem_write(LOAD * 16, image)
    setup(cpu)
    state = {"mode": 0, "tile": [0] * 4, "index": 0}
    planes = [bytearray(0x8000) for _ in range(4)]

    def port(_cpu, number, _size, value, _data):
        if number == 0x7C:
            state["mode"], state["index"] = value & 0xFF, 0
        elif number == 0x7E:
            state["tile"][state["index"] & 3] = value & 0xFF
            state["index"] += 1
    cpu.hook_add(UC_HOOK_INSN, port, None, 1, 0, UC_X86_INS_OUT)

    def write(_cpu, _access, address, size, value, _data):
        if not (0xA8000 <= address < 0xC0000 or 0xE0000 <= address < 0xE8000):
            return
        for k in range(size):
            linear, byte = address + k, (value >> (8 * k)) & 0xFF
            offset = linear & 0x7FFF
            if state["mode"] & 0x80:          # GRCG TDW/RMW: every enabled plane
                for plane in range(4):
                    if not state["mode"] & (1 << plane):
                        planes[plane][offset] = (planes[plane][offset] & ~byte & 0xFF) | (state["tile"][plane] & byte)
            else:
                plane = {0xA: 0, 0xB: 1 if linear < 0xB8000 else 2, 0xE: 3}[linear >> 16]
                planes[plane][offset] = byte
    if grcg:
        cpu.hook_add(UC_HOOK_MEM_WRITE, write)
    stack = b"".join(v.to_bytes(2, "little") for v in (0x0100, RETURN, *args))
    cpu.mem_write(STACK * 16 + 0xF000, stack)
    for register, value in ((UC_X86_REG_CS, cs), (UC_X86_REG_DS, ds), (UC_X86_REG_SS, STACK),
                            (UC_X86_REG_SP, 0xF000), (UC_X86_REG_ES, 0)):
        cpu.reg_write(register, value)
    cpu.emu_start(cs * 16 + ip, RETURN * 16 + 0x100, count=2_000_000)
    if not grcg:
        return [bytes(cpu.mem_read(segment * 16, 0x8000)) for segment in PLANES]
    return [bytes(plane) for plane in planes]


def check(build: Path, trials: int, seed: int) -> dict:
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    model, _, product = load_product(build, "main", libraries)
    original_mz = parse_mz((ROOT / ".analysis/targets/th04/main.exe").read_bytes())
    original, candidate = relocated(original_mz), relocated(parse_mz(product))
    original_dgroup, dgroup = word(original_mz.program_image, 1), model.group_frame["DGROUP"]

    def symbol(name: str) -> int:
        key, segment, offset = model.definitions[name]
        return model.place[key, segment].start + offset - dgroup * 16
    key, segment, offset = model.definitions["SUPER_PUT"]
    frame = model.place[key, segment].frame
    entry = model.place[key, segment].start + offset - frame * 16

    rng = random.Random(seed)
    differing = []
    for _ in range(trials):
        width, height = rng.randrange(1, 9), rng.choice((1, 7, 8, 16, 32, 48))
        x = rng.choice((rng.randrange(-60, 700), rng.randrange(600, 680), rng.randrange(-20, 8)))
        y = rng.choice((rng.randrange(-50, 450), rng.randrange(380, 420), rng.randrange(-40, 4)))
        mask = bytes(rng.choice((0, 255, rng.getrandbits(8))) for _ in range(width * height))
        pattern = mask + b"".join(bytes(rng.getrandbits(8) & m for m in mask) for _ in range(4))
        size = ((width << 8) | height).to_bytes(2, "little")

        def setup_original(cpu):
            cpu.mem_write(PATTERN * 16, pattern)
            base = (LOAD + original_dgroup) * 16
            cpu.mem_write(base + ORIGINAL_PATDATA + 2, PATTERN.to_bytes(2, "little"))
            cpu.mem_write(base + ORIGINAL_PATSIZE + 2, size)

        def setup_product(cpu):
            cpu.mem_write(PATTERN * 16, pattern)
            base = (LOAD + dgroup) * 16
            cpu.mem_write(base + symbol("super_patdata") + 2, PATTERN.to_bytes(2, "little"))
            cpu.mem_write(base + symbol("super_patsize") + 2, size)
            cpu.mem_write(base + symbol("super_patnum"), (2).to_bytes(2, "little"))
            for plane, name in enumerate("BRGE"):
                cpu.mem_write(base + symbol(f"_VRAM_PLANE_{name}"), b"\0\0" + PLANES[plane].to_bytes(2, "little"))
        args = [1, y & 0xFFFF, x & 0xFFFF]  # Pascal: the pattern number is pushed last
        expected = run(original, LOAD, ORIGINAL_ENTRY, LOAD + original_dgroup, args, setup_original, True)
        actual = run(candidate, LOAD + frame, entry, LOAD + dgroup, args, setup_product, False)
        if expected != actual:
            differing.append(dict(x=x, y=y, width_bytes=width, height=height))
    return dict(passed=not differing, trials=trials, seed=seed, differing=differing[:20],
                original="MAIN 0000:2F54 SUPER_PUT", candidate=str(build / "MAIN.EXE"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("--trials", type=int, default=400)
    parser.add_argument("--seed", type=int, default=4)
    args = parser.parse_args()
    result = check(args.build_dir.resolve(), args.trials, args.seed)
    print(json.dumps(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

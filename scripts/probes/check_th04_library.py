#!/usr/bin/env python3
"""Run the original game's library routines and the product's replacements
on the same inputs in a CPU and compare what they do.

The product rewrites master.lib and similar routines in C. Each test here
puts the same logical state into both programs, using the product's symbols
and the original's addresses read from its code, and calls both with the
same arguments. Return registers, port I/O, graphics VRAM (with GRCG
emulation), text VRAM and the state variables afterwards must be identical.
A difference is a lead to check against the original, not an error by
itself; known intentional differences are listed with their test.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from unicorn import (UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_INTR, UC_HOOK_MEM_WRITE,
                     UC_MODE_16, Uc, UcError)
from unicorn.x86_const import (UC_X86_INS_IN, UC_X86_INS_OUT, UC_X86_REG_AX, UC_X86_REG_BX,
                               UC_X86_REG_CS, UC_X86_REG_CX, UC_X86_REG_DS, UC_X86_REG_DX,
                               UC_X86_REG_ES, UC_X86_REG_EFLAGS, UC_X86_REG_IP, UC_X86_REG_SP,
                               UC_X86_REG_SS)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts/probes")]
from audit_th04_dos_pi import TLINK  # noqa: E402
from capture_th04_pi_route import load_product  # noqa: E402
from compare_th04_original_code import original_image  # noqa: E402
from lib.link_model import word  # noqa: E402
from lib.omf_link import read_library  # noqa: E402
from lib.pc98 import parse_mz  # noqa: E402

# Memory map (paragraphs): interrupt vectors, string arguments at 0080h, the
# stack below E000h, the stop address 0E00:0000, the program from 1000h with
# its DGROUP below 5000h, and the emulated DOS heap from 5000h to 9F00h.
LOAD = 0x1000
STACK = 0x0000
STACK_TOP = 0xDFF0
RETURN = 0x0E00          # far return address 0E00:0000 ends a call
HEAP = 0x5000            # segments handed out by the emulated DOS allocator
HEAP_END = 0x9F00
VRAM_BASES = {0xA8000: 0, 0xB0000: 1, 0xB8000: 2, 0xE0000: 3}


@dataclass
class Program:
    """One executable loaded at LOAD with its relocations applied."""
    name: str
    image: bytes
    dgroup: int
    code: dict[str, tuple[int, int]]   # symbol -> (frame, offset), program-relative
    data: dict[str, int]                # symbol -> DGROUP offset

    def far(self, symbol: str) -> tuple[int, int]:
        frame, offset = self.code[symbol]
        return LOAD + frame, offset


@dataclass
class Result:
    ax: int = 0
    dx: int = 0
    ports: list[tuple] = field(default_factory=list)
    planes: list[bytes] = field(default_factory=list)
    text: bytes = b""
    state: dict[str, bytes] = field(default_factory=dict)
    error: str | None = None

    def void(self) -> "Result":
        """For a routine without a result, AX and DX are leftovers."""
        self.ax = self.dx = 0
        return self

    def writes_only(self) -> "Result":
        """Keep only port writes, for routines that poll hardware a variable
        number of times."""
        self.ports = [event for event in self.ports if event[0] == "out"]
        return self

    def hardware_only(self) -> "Result":
        """Drop DOS calls, for tests whose setup loads files."""
        self.ports = [event for event in self.ports if event[0] != "int"]
        return self

    def observation(self) -> tuple:
        return (self.ax, self.dx, tuple(self.ports), tuple(self.planes), self.text,
                tuple(sorted(self.state.items())), self.error)


def relocated(mz) -> bytes:
    image = bytearray(mz.program_image)
    for relocation in mz.relocations:
        at = relocation.linear
        image[at:at + 2] = ((word(image, at) + LOAD) & 0xFFFF).to_bytes(2, "little")
    return bytes(image)


def entry_dgroup(mz) -> int:
    """Borland's C0 starts with MOV DX, DGROUP."""
    entry = mz.header.entry_linear
    if mz.program_image[entry] != 0xBA:
        raise ValueError("entry does not load DGROUP")
    return word(mz.program_image, entry + 1)


def load_programs(artifact: str, build: Path, original_code: dict[str, int],
                  original_data: dict[str, int]) -> tuple[Program, Program]:
    libraries = {}
    for name in ("CL", "MATHL", "EMU"):
        libraries.update(read_library((TLINK.parents[1] / f"LIB/{name}.LIB").read_bytes()))
    model, _, product = load_product(build, artifact, libraries)
    dgroup = model.group_frame["DGROUP"]
    code, data = {}, {}
    for symbol, (key, segment, offset) in model.definitions.items():
        place = model.place.get((key, segment))
        if place is None:
            continue
        linear = place.start + offset
        if place.kind == "CODE":
            code[symbol] = (place.frame, linear - place.frame * 16)
        else:
            data[symbol] = linear - dgroup * 16
    cache = Path(tempfile.gettempdir()) / f"th04-original-{artifact}.bin"
    if artifact == "main":
        mz = parse_mz((ROOT / ".analysis/targets/th04/main.exe").read_bytes())
    else:
        if not cache.exists():
            with tempfile.TemporaryDirectory(dir=ROOT / ".analysis") as work:
                original_image(artifact, Path(work))
                cache.write_bytes((Path(work) / f"{artifact.upper()}.EXE").read_bytes())
        mz = parse_mz(cache.read_bytes())
    # Original library entries are segment:offset pairs from its far calls; a
    # bare number is an offset in segment 0.
    entries = {name: value if isinstance(value, tuple) else (0, value)
               for name, value in original_code.items()}
    original = Program("original", relocated(mz), entry_dgroup(mz), entries, dict(original_data))
    return original, Program("product", relocated(parse_mz(product)), dgroup, code, data)


class Machine:
    """A 16-bit real-mode machine with PC-98 GRCG and a small DOS."""

    def __init__(self, program: Program, port_reads: Callable[[int], int] | None = None):
        if LOAD * 16 + len(program.image) > HEAP * 16 or LOAD + program.dgroup + 0x1000 > HEAP:
            raise ValueError(f"{program.name}: image or DGROUP overlaps the emulated heap")
        self.program = program
        self.cpu = Uc(UC_ARCH_X86, UC_MODE_16)
        self.cpu.mem_map(0, 0x110000)
        self.cpu.mem_write(LOAD * 16, program.image)
        self.ports: list[tuple] = []
        self.port_reads = port_reads or self._default_port
        self.reads = 0
        self.grcg = {"mode": 0, "tile": [0] * 4, "index": 0}
        self.planes = [bytearray(0x8000) for _ in range(4)]
        self.paged = False
        self.page = 0
        self.page_store: dict[int, tuple[bytes, bytes, list[bytearray]]] = {}
        self.free = HEAP
        self.files: dict[int, bytearray] = {}
        self.positions: dict[int, int] = {}
        self.host_files: dict[str, bytes] = {}
        self.cpu.hook_add(UC_HOOK_INSN, self._out, None, 1, 0, UC_X86_INS_OUT)
        self.cpu.hook_add(UC_HOOK_INSN, self._in, None, 1, 0, UC_X86_INS_IN)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self._write, None, 0xA8000, 0xBFFFF)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self._write, None, 0xE0000, 0xE7FFF)
        self.cpu.hook_add(UC_HOOK_INTR, self._interrupt)
        # The game's startup points these far pointers at the four planes
        # (vram_planes_set()); product library code draws through them.
        for plane, segment in zip("BRGE", (0xA800, 0xB000, 0xB800, 0xE000)):
            if f"_VRAM_PLANE_{plane}" in program.data:
                self.poke(f"_VRAM_PLANE_{plane}", b"\0\0" + segment.to_bytes(2, "little"))

    # --- state ---------------------------------------------------------------
    @property
    def ds(self) -> int:
        return LOAD + self.program.dgroup

    def data_address(self, name: str) -> int:
        return self.ds * 16 + self.program.data[name]

    def poke(self, name: str, value: bytes, offset: int = 0) -> None:
        self.cpu.mem_write(self.data_address(name) + offset, value)

    def peek(self, name: str, size: int, offset: int = 0) -> bytes:
        return bytes(self.cpu.mem_read(self.data_address(name) + offset, size))

    # --- hardware ------------------------------------------------------------
    def _out(self, cpu, port, size, value, _data):
        value &= 0xFF if size == 1 else 0xFFFF
        self.ports.append(("out", port, size, value))
        if port == 0xA6 and self.paged and (value & 1) != self.page:
            self._switch_page(value & 1)
        if port == 0x7C:
            self.grcg["mode"], self.grcg["index"] = value & 0xFF, 0
        elif port == 0x7E:
            self.grcg["tile"][self.grcg["index"] & 3] = value & 0xFF
            self.grcg["index"] += 1

    def enable_pages(self) -> None:
        """Model both VRAM pages: port A6h selects the page CPU accesses reach.
        Switching swaps VRAM memory and the modelled planes; VRAM holds no
        code, so this is safe inside the port hook."""
        self.paged = True

    def _switch_page(self, page: int) -> None:
        low = bytes(self.cpu.mem_read(0xA8000, 0x18000))
        high = bytes(self.cpu.mem_read(0xE0000, 0x8000))
        self.page_store[self.page] = (low, high, self.planes)
        stored = self.page_store.get(page, (bytes(0x18000), bytes(0x8000), [bytearray(0x8000) for _ in range(4)]))
        self.cpu.mem_write(0xA8000, stored[0])
        self.cpu.mem_write(0xE0000, stored[1])
        self.planes = stored[2]
        self.page = page

    def all_pages(self) -> list[bytes]:
        """Both pages' planes, page 0 first."""
        pages = {self.page: self.planes, **{p: v[2] for p, v in self.page_store.items() if p != self.page}}
        return [bytes(plane) for page in (0, 1) for plane in pages.get(page, [bytearray(0x8000)] * 4)]

    def _in(self, cpu, port, size, _data):
        value = self.port_reads(port) & (0xFF if size == 1 else 0xFFFF)
        self.ports.append(("in", port, size))
        return value

    def _write(self, cpu, _access, address, size, value, _data):
        for k in range(size):
            linear, byte = address + k, (value >> (8 * k)) & 0xFF
            offset = linear & 0x7FFF
            if self.grcg["mode"] & 0x80:
                for plane in range(4):
                    if not self.grcg["mode"] & (1 << plane):
                        if self.grcg["mode"] & 0x40:   # RMW
                            self.planes[plane][offset] = ((self.planes[plane][offset] & ~byte & 0xFF)
                                                          | (self.grcg["tile"][plane] & byte))
                        else:                         # TDW
                            self.planes[plane][offset] = self.grcg["tile"][plane]
            else:
                base = linear & ~0x7FFF
                self.planes[VRAM_BASES[base]][offset] = byte

    def _default_port(self, port: int) -> int:
        """Port A0h's VSync bit toggles on every read; other ports read 0."""
        if port == 0xA0:
            self.reads += 1
            return 0x20 if self.reads & 1 else 0
        return 0

    # --- DOS -------------------------------------------------------------------
    def _interrupt(self, cpu, number, _data):
        ax = cpu.reg_read(UC_X86_REG_AX)
        self.ports.append(("int", number, ax >> 8))
        if number != 0x21:
            return
        function = ax >> 8
        carry = 0
        if function == 0x48:                       # allocate BX paragraphs
            size = cpu.reg_read(UC_X86_REG_BX)
            if self.free + size > HEAP_END:
                carry, ax = 1, 8
                cpu.reg_write(UC_X86_REG_BX, HEAP_END - self.free)
            else:
                ax, self.free = self.free, self.free + size
        elif function in (0x49, 0x4A):              # free / resize: accept
            ax = cpu.reg_read(UC_X86_REG_ES)
        elif function == 0x3D:                     # open DS:DX
            name = string_at(cpu, cpu.reg_read(UC_X86_REG_DS), cpu.reg_read(UC_X86_REG_DX)).lower()
            if name in self.host_files:
                handle = 5 + len(self.files)
                self.files[handle] = bytearray(self.host_files[name])
                self.positions[handle] = 0
                ax = handle
            else:
                carry, ax = 1, 2
        elif function == 0x3F:                     # read BX, CX bytes to DS:DX
            handle, count = cpu.reg_read(UC_X86_REG_BX), cpu.reg_read(UC_X86_REG_CX)
            data = self.files[handle][self.positions[handle]:self.positions[handle] + count]
            cpu.mem_write(cpu.reg_read(UC_X86_REG_DS) * 16 + cpu.reg_read(UC_X86_REG_DX), bytes(data))
            self.positions[handle] += len(data)
            ax = len(data)
        elif function == 0x3E:                     # close
            self.files.pop(cpu.reg_read(UC_X86_REG_BX), None)
            ax = 0
        elif function == 0x42:                     # seek
            handle = cpu.reg_read(UC_X86_REG_BX)
            where = (cpu.reg_read(UC_X86_REG_CX) << 16) | cpu.reg_read(UC_X86_REG_DX)
            base = (0, self.positions[handle], len(self.files[handle]))[ax & 0xFF]
            self.positions[handle] = (base + where) & 0xFFFFFFFF
            ax = self.positions[handle] & 0xFFFF
            cpu.reg_write(UC_X86_REG_DX, self.positions[handle] >> 16)
        else:
            raise RuntimeError(f"unemulated DOS function {function:02X}h")
        cpu.reg_write(UC_X86_REG_AX, ax & 0xFFFF)
        # Unicorn does not perform the INT: execution continues after it, so
        # the result flags go straight into the register.
        flags = cpu.reg_read(UC_X86_REG_EFLAGS)
        cpu.reg_write(UC_X86_REG_EFLAGS, (flags & ~1) | carry)

    # --- calls -----------------------------------------------------------------
    def call(self, symbol: str, args: list[int], *, far: bool = True, pascal: bool = True,
             registers: dict | None = None, limit: int = 400_000_000) -> Result:
        if not far:
            raise NotImplementedError("only far library routines are tested")
        cs, ip = self.program.far(symbol)
        # Pascal pushes the first argument first, so it ends up highest; C
        # pushes the last first. The far return address is lowest.
        words = list(reversed(args)) if pascal else list(args)
        frame = [0, RETURN, *words]
        sp = STACK_TOP - 2 * len(frame)
        self.cpu.mem_write(STACK * 16 + sp, b"".join((v & 0xFFFF).to_bytes(2, "little") for v in frame))
        for register, value in ((UC_X86_REG_CS, cs), (UC_X86_REG_IP, ip), (UC_X86_REG_DS, self.ds),
                                (UC_X86_REG_ES, self.ds), (UC_X86_REG_SS, STACK), (UC_X86_REG_SP, sp),
                                *((r, v) for r, v in (registers or {}).items())):
            self.cpu.reg_write(register, value)
        result = Result()
        try:
            self.cpu.emu_start(cs * 16 + ip, RETURN * 16, count=limit)
            here = self.cpu.reg_read(UC_X86_REG_CS) * 16 + self.cpu.reg_read(UC_X86_REG_IP)
            if here != RETURN * 16:
                # Unicorn stops silently when the instruction limit is reached.
                result.error = f"did not return within {limit} instructions"
        except UcError as error:
            result.error = f"{error} at {self.cpu.reg_read(UC_X86_REG_CS):04X}:{self.cpu.reg_read(UC_X86_REG_IP):04X}"
        result.ax = self.cpu.reg_read(UC_X86_REG_AX)
        result.dx = self.cpu.reg_read(UC_X86_REG_DX)
        result.ports = list(self.ports)
        result.planes = [bytes(plane) for plane in self.planes]
        result.text = bytes(self.cpu.mem_read(0xA0000, 0x8000))
        return result


def string_at(cpu, segment: int, offset: int) -> str:
    out = bytearray()
    while len(out) < 128:
        byte = cpu.mem_read(segment * 16 + offset + len(out), 1)[0]
        if not byte:
            break
        out.append(byte)
    return out.decode("latin-1")



# --- tests -----------------------------------------------------------------------
# Each test names the original's code and data addresses (MAIN unless stated)
# and the product symbols, and returns one observation per trial.

@dataclass
class Test:
    name: str
    artifact: str
    original_code: dict[str, int]
    original_data: dict[str, int]
    product_names: dict[str, str]            # logical name -> product symbol
    trial: Callable                          # (machine, names, rng) -> Result
    trials: int = 200
    note: str = ""


def run_test(test: Test, build: Path, seed: int) -> dict:
    original, product = load_programs(test.artifact, build, test.original_code, test.original_data)
    names = {"original": {k: k for k in list(test.original_code) + list(test.original_data)},
             "product": test.product_names}
    differing = []
    for trial in range(test.trials):
        observations = []
        for program in (original, product):
            machine = Machine(program)
            rng = random.Random(seed * 1000003 + trial)
            observations.append(test.trial(machine, names[program.name], rng))
        if observations[0].observation() != observations[1].observation():
            differing.append({"trial": trial, "detail": describe(observations[0], observations[1])})
    return {"test": test.name, "trials": test.trials, "differing": len(differing),
            "first": differing[:3], "note": test.note}


def describe(a: Result, b: Result) -> str:
    for label, x, y in (("ax", a.ax, b.ax), ("dx", a.dx, b.dx), ("error", a.error, b.error)):
        if x != y:
            return f"{label}: original {x!r}, product {y!r}"
    if a.ports != b.ports:
        index = next((i for i, (p, q) in enumerate(zip(a.ports, b.ports)) if p != q), min(len(a.ports), len(b.ports)))
        return (f"port I/O {index}: original {a.ports[index:index + 3]}, product {b.ports[index:index + 3]} "
                f"({len(a.ports)} vs {len(b.ports)} events)")
    for plane, (p, q) in enumerate(zip(a.planes, b.planes)):
        if p != q:
            offset = next(i for i in range(len(p)) if p[i] != q[i])
            return f"plane {plane} offset {offset:04X}: original {p[offset]:02X}, product {q[offset]:02X}"
    if a.text != b.text:
        offset = next(i for i in range(len(a.text)) if a.text[i] != b.text[i])
        return f"text VRAM {offset:04X}: original {a.text[offset]:02X}, product {b.text[offset]:02X}"
    for key in a.state:
        if a.state[key] != b.state.get(key):
            return f"state {key}: original {a.state[key].hex()}, product {b.state.get(key, b'').hex()}"
    return "identical"


_GAME_FILES: dict[str, bytes] | None = None


def game_files() -> dict[str, bytes]:
    """Decoded members of both PAR archives on the attested original image."""
    global _GAME_FILES
    if _GAME_FILES is None:
        from prepare_th04_maine_diagnostic_hdi import Fat12, u16, u32
        from probe_th04_pf_archive import ARCHIVES, parse_archive
        fat = Fat12(bytearray((ROOT / ".analysis/runtime/images/zun.hdi").read_bytes()))
        folder = fat.find_entry([fat.root], b"GENSO      ")
        directory = [fat.cluster_offset(c) for c in fat.chain(u16(fat.image, folder + 26))]
        _GAME_FILES = {}
        for archive_id, expected in ARCHIVES.items():
            entry = fat.find_entry(directory, expected["fat_name"])
            blob = fat.file_bytes(u16(fat.image, entry + 26), u32(fat.image, entry + 28))
            _, members = parse_archive(blob, archive_id, expected)
            _GAME_FILES.update({name.lower(): data for name, data in members.items()})
    return _GAME_FILES


TESTS: list[Test] = []


def test(**kwargs):
    def register(function):
        TESTS.append(Test(trial=function, **kwargs))
        return function
    return register


@test(name="irand", artifact="main",
      original_code={"irand": 0x2172}, original_data={"seed": 0x3E2},
      product_names={"irand": "IRAND", "seed": "_random_seed"})
def _irand(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.poke(names["seed"], rng.getrandbits(32).to_bytes(4, "little"))
    result = machine.call(names["irand"], [])
    result.dx = 0   # DX is not part of irand()'s result
    result.state["seed"] = machine.peek(names["seed"], 4)
    return result


@test(name="palette_show", artifact="main",
      original_code={"palette_show": 0x1F04},
      original_data={"tone": 0x3A4, "palettes": 0x2A82, "note": 0x3D6},
      product_names={"palette_show": "PALETTE_SHOW", "tone": "_PaletteTone", "palettes": "_Palettes",
                     "note": "_PaletteNote"},
      note="Desktop palette path (PaletteNote = 0).")
def _palette_show(machine: Machine, names: dict, rng: random.Random) -> Result:
    tone = rng.choice((rng.randrange(-50, 260), 0, 100, 200, rng.randrange(0, 201)))
    machine.poke(names["tone"], (tone & 0xFFFF).to_bytes(2, "little"))
    machine.poke(names["palettes"], bytes(rng.getrandbits(8) for _ in range(48)))
    machine.poke(names["note"], b"\0\0")
    return machine.call(names["palette_show"], []).void()


@test(name="palette_show_lcd", artifact="main",
      original_code={"palette_show": 0x1F04},
      original_data={"tone": 0x3A4, "palettes": 0x2A82, "note": 0x3D6},
      product_names={"palette_show": "PALETTE_SHOW", "tone": "_PaletteTone", "palettes": "_Palettes",
                     "note": "_PaletteNote"},
      note="Notebook LCD palette path (PaletteNote != 0); the self-modified polarity byte is "
           "taken from port 871Eh, which reads 0 here.")
def _palette_show_lcd(machine: Machine, names: dict, rng: random.Random) -> Result:
    tone = rng.choice((rng.randrange(-50, 260), 0, 100, 200, rng.randrange(0, 201)))
    machine.poke(names["tone"], (tone & 0xFFFF).to_bytes(2, "little"))
    machine.poke(names["palettes"], bytes(rng.getrandbits(8) for _ in range(48)))
    machine.poke(names["note"], b"\1\0")
    return machine.call(names["palette_show"], []).void()


VSYNC = {"original_data": {"owner": 0x774, "count": 0x2AB2},
         "product": {"owner": "_vsync_OwnerMask", "count": "_vsync_Count1"}}


@test(name="vsync_wait", artifact="main",
      original_code={"vsync_wait": 0x2462}, original_data=VSYNC["original_data"],
      product_names={"vsync_wait": "VSYNC_WAIT", **VSYNC["product"]}, trials=20,
      note="Port path. The interrupt-counter path (vsync_OwnerMask set) waits until "
           "vsync_Count1 changes in both and was checked by reading: Unicorn cannot "
           "change memory during a call without corrupting a later far return.")
def _vsync_wait(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.poke(names["owner"], b"\0")
    machine.reads = rng.choice((0, 1))     # start inside or outside a blank
    return machine.call(names["vsync_wait"], []).void()


def _fade_test(name: str, original: int, product: str):
    @test(name=name, artifact="main",
          original_code={"fade": original},
          original_data={"tone": 0x3A4, "palettes": 0x2A82, "note": 0x3D6, **VSYNC["original_data"]},
          product_names={"fade": product, "tone": "_PaletteTone", "palettes": "_Palettes",
                         "note": "_PaletteNote", **VSYNC["product"]},
          trials=40, note="Port writes only; the VSync polls may differ in count.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        machine.poke(names["palettes"], bytes(rng.getrandbits(8) for _ in range(48)))
        machine.poke(names["note"], b"\0\0")
        machine.poke(names["owner"], b"\0")
        speed = rng.choice((0, 1, 2, 0xFFFF))
        result = machine.call(names["fade"], [speed]).void().writes_only()
        result.state["tone"] = machine.peek(names["tone"], 2)
        return result


_fade_test("palette_black_out", 0x0666, "PALETTE_BLACK_OUT")
_fade_test("palette_black_in", 0x0622, "PALETTE_BLACK_IN")
_fade_test("palette_white_out", 0x24C8, "PALETTE_WHITE_OUT")
_fade_test("palette_white_in", 0x2488, "PALETTE_WHITE_IN")


STRINGS = 0x0080   # segment for string arguments


def _text_position(rng: random.Random) -> tuple[int, int]:
    x = rng.choice((rng.randrange(0, 80), rng.randrange(60, 80), rng.randrange(0, 0x1000)))
    y = rng.choice((rng.randrange(0, 25), rng.randrange(20, 30)))
    return x, y


@test(name="gaiji_putca", artifact="main",
      original_code={"putca": 0x1B0C}, original_data={"tvram": 0x768},
      product_names={"putca": "GAIJI_PUTCA", "tvram": "_TextVramSeg"})
def _gaiji_putca(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.poke(names["tvram"], (0xA000).to_bytes(2, "little"))
    x, y = _text_position(rng)
    result = machine.call(names["putca"], [x, y, rng.getrandbits(16), rng.getrandbits(16)]).void()
    return result


@test(name="gaiji_putsa", artifact="main",
      original_code={"putsa": 0x1B50}, original_data={"tvram": 0x768},
      product_names={"putsa": "GAIJI_PUTSA", "tvram": "_TextVramSeg"},
      note="Includes empty strings and positions whose offsets wrap.")
def _gaiji_putsa(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.poke(names["tvram"], (0xA000).to_bytes(2, "little"))
    text = bytes(rng.randrange(1, 256) for _ in range(rng.choice((0, 1, 5, 40))))
    machine.cpu.mem_write(STRINGS * 16, text + b"\0")
    x, y = _text_position(rng)
    return machine.call(names["putsa"], [x, y, STRINGS, 0, rng.getrandbits(16)]).void()


@test(name="heap", artifact="main",
      original_code={"assign_dos": 0x2508, "unassign": 0x2724, "allocbyte": 0x2578, "free": 0x267C},
      original_data={},
      product_names={"assign_dos": "MEM_ASSIGN_DOS", "unassign": "MEM_UNASSIGN",
                     "allocbyte": "HMEM_ALLOCBYTE", "free": "HMEM_FREE"},
      trials=60, note="Random allocation/free sequences; only live handles are freed.")
def _heap(machine: Machine, names: dict, rng: random.Random) -> Result:
    returns = []
    paragraphs = rng.choice((0x200, 0x800, 0x1000, 0x1800))
    first = machine.call(names["assign_dos"], [paragraphs])
    returns.append(("assign", first.ax))
    live: list[int] = []
    for _ in range(rng.randrange(5, 40)):
        if live and rng.random() < 0.4:
            handle = live.pop(rng.randrange(len(live)))
            machine.call(names["free"], [handle])
            returns.append(("free", handle))
        else:
            size = rng.choice((1, 15, 16, 17, 100, 4000, 32000, 65535, rng.randrange(1, 9000)))
            handle = machine.call(names["allocbyte"], [size]).ax
            returns.append(("alloc", size, handle))
            if handle:
                live.append(handle)
    last = machine.call(names["unassign"], [])
    returns.append(("unassign", last.ax))
    result = Result(ports=[event for event in machine.ports if event[0] == "int"])
    result.state["returns"] = repr(returns).encode()
    result.error = first.error or last.error
    return result


SUPER = {"original_code": {"assign_dos": 0x2508, "entry": 0x2A74, "cancel": 0x2AFE, "free": 0x2748},
         "original_data": {"patnum": 0x7A8, "patsize": 0x2EC4, "patdata": 0x2AC4, "buffer": 0x7A6,
                           "palettes": 0x2A82},
         "product": {"assign_dos": "MEM_ASSIGN_DOS", "entry": "SUPER_ENTRY_BFNT", "cancel": "SUPER_CANCEL_PAT",
                     "free": "SUPER_FREE", "patnum": "_super_patnum", "patsize": "_super_patsize",
                     "patdata": "_super_patdata", "buffer": "_super_buffer", "palettes": "_Palettes"}}


def _super_state(machine: Machine, names: dict) -> bytes:
    """Pattern count, every slot's size, data segment and pattern bytes, and the palette."""
    count = word(machine.peek(names["patnum"], 2), 0)
    out = bytearray(count.to_bytes(2, "little"))
    for slot in range(min(count, 512)):
        size = word(machine.peek(names["patsize"], 2, 2 * slot), 0)
        segment = word(machine.peek(names["patdata"], 2, 2 * slot), 0)
        out += size.to_bytes(2, "little") + segment.to_bytes(2, "little")
        if segment:
            plane = (size >> 8) * (size & 0xFF)
            out += bytes(machine.cpu.mem_read(segment * 16, plane * 5))
    return bytes(out + machine.peek(names["palettes"], 48))


@test(name="super_bfnt", artifact="main", original_code=SUPER["original_code"],
      original_data=SUPER["original_data"], product_names=SUPER["product"], trials=12,
      note="Real BFT files; loads, random cancels, a second load and super_free(). DOS read "
           "chunking differs and is not compared.")
def _super_bfnt(machine: Machine, names: dict, rng: random.Random) -> Result:
    files = {name: data for name, data in game_files().items() if name.endswith(".bft")}
    for name, data in files.items():
        machine.host_files[name] = data
    order = sorted(files)
    machine.call(names["assign_dos"], [0x1800])
    log = []

    def load():
        name = rng.choice(order)
        machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
        log.append(("entry", name, machine.call(names["entry"], [STRINGS, 0]).ax, _super_state(machine, names)))

    load()
    count = word(machine.peek(names["patnum"], 2), 0)
    for _ in range(rng.randrange(0, 4)):
        slot = rng.randrange(0, count + 2)
        log.append(("cancel", slot, machine.call(names["cancel"], [slot]).ax, _super_state(machine, names)))
    load()
    result = machine.call(names["free"], []).void()
    log.append(("free", _super_state(machine, names), machine.peek(names["buffer"], 2)))
    # DOS reads differ in buffering only; compare what was loaded.
    result.ports = []
    result.state["log"] = repr(log).encode()
    return result


def stream_ports(machine: Machine, seed: int) -> None:
    """Every port read returns the next byte of a fixed stream for that port."""
    counters: dict[int, int] = {}

    def read(port: int) -> int:
        if port == 0xA0:
            return Machine._default_port(machine, port)
        index = counters.get(port, 0)
        counters[port] = index + 1
        return random.Random(seed * 65537 + port * 4099 + index).getrandbits(8)
    machine.port_reads = read


def _load_files(machine: Machine, suffix: str) -> list[str]:
    files = {name: data for name, data in game_files().items() if name.endswith(suffix)}
    machine.host_files.update(files)
    return sorted(files)


@test(name="palette_entry_rgb", artifact="main",
      original_code={"entry": 0x219C}, original_data={"palettes": 0x2A82},
      product_names={"entry": "PALETTE_ENTRY_RGB", "palettes": "_Palettes"}, trials=20,
      note="Every RGB file in the archives, and a missing one.")
def _palette_entry_rgb(machine: Machine, names: dict, rng: random.Random) -> Result:
    names_list = _load_files(machine, ".rgb") + ["missing.rgb"]
    machine.poke(names["palettes"], bytes(rng.getrandbits(8) for _ in range(48)))
    name = rng.choice(names_list)
    machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
    result = machine.call(names["entry"], [STRINGS, 0])
    result.dx = 0
    result.ports = []
    result.state["palettes"] = machine.peek(names["palettes"], 48)
    return result


GAIJI = {"original_code": {"assign_dos": 0x2508, "backup": 0x1A36, "restore": 0x1A5A, "entry": 0x1A76},
         "product": {"assign_dos": "MEM_ASSIGN_DOS", "backup": "GAIJI_BACKUP", "restore": "GAIJI_RESTORE",
                     "entry": "GAIJI_ENTRY_BFNT"}}


@test(name="gaiji_backup_restore", artifact="main", original_code=GAIJI["original_code"], original_data={},
      product_names=GAIJI["product"], trials=6,
      note="Back up the CG RAM gaiji from a fixed port stream, then restore them.")
def _gaiji_backup_restore(machine: Machine, names: dict, rng: random.Random) -> Result:
    stream_ports(machine, rng.getrandbits(16))
    machine.call(names["assign_dos"], [0x1000])
    returns = [machine.call(names["backup"], []).ax]
    if rng.random() < 0.3:
        returns.append(machine.call(names["backup"], []).ax)    # a second backup
    returns.append(machine.call(names["restore"], []).ax)
    returns.append(machine.call(names["restore"], []).ax)       # nothing left to restore
    result = Result(ports=[event for event in machine.ports if event[0] != "int"])
    result.state["returns"] = repr(returns).encode()
    return result


@test(name="gaiji_entry_bfnt", artifact="main", original_code=GAIJI["original_code"], original_data={},
      product_names=GAIJI["product"], trials=8,
      note="Gaiji BFT files from the archives into CG RAM; DOS read chunking is not compared.")
def _gaiji_entry_bfnt(machine: Machine, names: dict, rng: random.Random) -> Result:
    choices = _load_files(machine, ".bft") + ["missing.bft"]
    name = rng.choice([n for n in choices if "ft" in n or n == "missing.bft"] or choices)
    machine.call(names["assign_dos"], [0x1000])
    machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
    result = machine.call(names["entry"], [STRINGS, 0])
    result.dx = 0
    result.ports = [event for event in machine.ports if event[0] != "int"]
    result.state["file"] = name.encode()
    return result


def _ports_test(name: str, original: int, product: str, artifact: str = "main"):
    @test(name=name, artifact=artifact, original_code={"f": original}, original_data={},
          product_names={"f": product}, trials=3)
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        return machine.call(names["f"], []).void()


_ports_test("egc_off", 0x08D0, "EGC_OFF")
_ports_test("egc_start", 0x08F0, "EGC_START")


@test(name="pi_load", artifact="op",
      original_code={"pi_load": (0x0DA1, 0x00ED)}, original_data={"headers": 0x2388, "buffers": 0x2370},
      product_names={"pi_load": "@PI_LOAD$QINXC", "headers": "_pi_headers", "buffers": "_pi_buffers"},
      trials=16, note="OP's pi_load() with every PI file in the archives; header and the whole "
                      "decoded image are compared. Two loads into the same slot free the first.")
def _pi_load(machine: Machine, names: dict, rng: random.Random) -> Result:
    choices = _load_files(machine, ".pi")
    returns, images = [], []
    for _ in range(2):
        slot = rng.randrange(0, 6)
        name = rng.choice(choices)
        machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
        returns.append((name, slot, machine.call(names["pi_load"], [slot, STRINGS, 0]).ax))
        header = machine.peek(names["headers"], 0x48, 0x48 * slot)
        offset, segment = word(machine.peek(names["buffers"], 4, 4 * slot), 0), word(machine.peek(names["buffers"], 4, 4 * slot), 2)
        size = word(header, 20) * word(header, 22) // 2
        images.append(header + bytes(machine.cpu.mem_read(segment * 16 + offset, min(size, 0x40000))))
    result = Result()
    result.state["returns"] = repr(returns).encode()
    result.state["images"] = b"".join(images)
    return result


PI_OP = {"original_code": {"pi_load": (0x0DA1, 0x00ED), "pi_put_8": (0x0DA1, 0x0065),
                           "pi_palette_apply": (0x0DA1, 0x0040)},
         "original_data": {"headers": 0x2388, "buffers": 0x2370, "palettes": 0x1A96, "tone": 0x0586,
                           "clip_top": 0x514, "clip_height": 0x516, "clip_segment": 0x51A},
         "product": {"pi_load": "@PI_LOAD$QINXC", "pi_put_8": "@PI_PUT_8$QIII",
                     "pi_palette_apply": "@PI_PALETTE_APPLY$QI", "headers": "_pi_headers",
                     "buffers": "_pi_buffers", "palettes": "_Palettes", "tone": "_PaletteTone",
                     "clip_top": "_ClipYT", "clip_height": "_ClipYH"}}


def _full_screen_clip(machine: Machine, names: dict) -> None:
    """The game's startup calls grc_setclip(0, 0, 639, 399)."""
    machine.poke(names["clip_top"], (0).to_bytes(2, "little"))
    machine.poke(names["clip_height"], (399).to_bytes(2, "little"))
    if "clip_segment" in names:
        machine.poke(names["clip_segment"], (0xA800).to_bytes(2, "little"))


def _load_pi(machine: Machine, names: dict, rng: random.Random) -> tuple[int, str, int]:
    choices = [n for n in _load_files(machine, ".pi") if n != "ed00.pi"]
    slot, name = rng.randrange(0, 6), rng.choice(choices)
    machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
    return slot, name, machine.call(names["pi_load"], [slot, STRINGS, 0]).ax


@test(name="pi_put_8", artifact="op", original_code=PI_OP["original_code"],
      original_data=PI_OP["original_data"], product_names=PI_OP["product"], trials=24,
      note="pi_put_8() through graph_pack_put_8(), including positions clipped at every edge.")
def _pi_put_8(machine: Machine, names: dict, rng: random.Random) -> Result:
    _full_screen_clip(machine, names)
    slot, name, loaded = _load_pi(machine, names, rng)
    x = rng.choice((rng.randrange(-200, 640), 0, rng.randrange(-700, -300), rng.randrange(400, 700)))
    y = rng.choice((rng.randrange(-100, 400), 0, rng.randrange(300, 420), rng.randrange(-450, -100)))
    result = machine.call(names["pi_put_8"], [x, y, slot]).void().hardware_only()
    result.state["load"] = repr((name, slot, loaded, x, y)).encode()
    return result


@test(name="pi_palette_apply", artifact="op", original_code=PI_OP["original_code"],
      original_data=PI_OP["original_data"], product_names=PI_OP["product"], trials=12)
def _pi_palette_apply(machine: Machine, names: dict, rng: random.Random) -> Result:
    slot, name, loaded = _load_pi(machine, names, rng)
    machine.poke(names["tone"], (rng.choice((0, 50, 100, 150, 200))).to_bytes(2, "little"))
    result = machine.call(names["pi_palette_apply"], [slot]).void().hardware_only()
    result.state["palettes"] = machine.peek(names["palettes"], 48)
    result.state["load"] = repr((name, slot, loaded)).encode()
    return result


OP_DRAW = {"original_code": {"setcolor": 0x10D2, "round_boxfill": 0x0FF0, "polygon_c": 0x0DC2,
                             "gaiji_putc": 0x3E34, "gaiji_puts": 0x3D8A, "super_entry": 0x2A86,
                             "super_put_rect": 0x2B66},
           "product": {"setcolor": "GRCG_SETCOLOR", "round_boxfill": "GRCG_ROUND_BOXFILL",
                       "polygon_c": "GRCG_POLYGON_C", "gaiji_putc": "GRAPH_GAIJI_PUTC",
                       "gaiji_puts": "GRAPH_GAIJI_PUTS", "super_entry": "SUPER_ENTRY_BFNT",
                       "super_put_rect": "SUPER_PUT_RECT"}}


def _coordinate(rng: random.Random, limit: int) -> int:
    return rng.choice((rng.randrange(0, limit), rng.randrange(-40, 40), rng.randrange(limit - 40, limit + 40)))


@test(name="grcg_round_boxfill", artifact="op", original_code=OP_DRAW["original_code"], original_data={},
      product_names=OP_DRAW["product"], trials=150)
def _round_boxfill(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.call(names["setcolor"], [0xC0, rng.randrange(16)])
    corners = [_coordinate(rng, 640), _coordinate(rng, 400), _coordinate(rng, 640), _coordinate(rng, 400)]
    radius = rng.choice((0, 1, 4, 16, rng.randrange(0, 200)))
    return machine.call(names["round_boxfill"], corners + [radius]).void()


@test(name="grcg_polygon_c", artifact="op", original_code=OP_DRAW["original_code"], original_data={},
      product_names=OP_DRAW["product"], trials=150,
      note="Regular polygons as the music room draws them, partly off-screen, and some arbitrary outlines.")
def _polygon_c(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.call(names["setcolor"], [0xC0, rng.randrange(1, 16)])
    # Convex regular polygons, as the music room draws them, partly off-screen.
    count = rng.randrange(3, 8)
    cx, cy = _coordinate(rng, 640), _coordinate(rng, 400)
    radius, angle = rng.choice((8, 32, 64, 96)), rng.random() * 6.283
    import math
    if rng.random() < 0.3:      # also arbitrary outlines, which take the same path
        machine.cpu.mem_write(STRINGS * 16, b"".join(
            (_coordinate(rng, 640) & 0xFFFF).to_bytes(2, "little") + (_coordinate(rng, 400) & 0xFFFF).to_bytes(2, "little")
            for _ in range(count)))
        return machine.call(names["polygon_c"], [STRINGS, 0, count]).void()
    points = b"".join((round(cx + radius * math.cos(angle + k * 6.2832 / count)) & 0xFFFF).to_bytes(2, "little")
                      + (round(cy + radius * math.sin(angle + k * 6.2832 / count)) & 0xFFFF).to_bytes(2, "little")
                      for k in range(count))
    machine.cpu.mem_write(STRINGS * 16, points)
    return machine.call(names["polygon_c"], [STRINGS, 0, count]).void()


@test(name="graph_gaiji_putc", artifact="op", original_code=OP_DRAW["original_code"], original_data={},
      product_names=OP_DRAW["product"], trials=60, note="Glyph rows come from a fixed CG RAM port stream.")
def _graph_gaiji_putc(machine: Machine, names: dict, rng: random.Random) -> Result:
    stream_ports(machine, rng.getrandbits(16))
    return machine.call(names["gaiji_putc"], [_coordinate(rng, 640), _coordinate(rng, 400),
                                              rng.getrandbits(8), rng.randrange(16)]).void()


@test(name="graph_gaiji_puts", artifact="op", original_code=OP_DRAW["original_code"], original_data={},
      product_names=OP_DRAW["product"], trials=60, note="Glyph rows come from a fixed CG RAM port stream.")
def _graph_gaiji_puts(machine: Machine, names: dict, rng: random.Random) -> Result:
    stream_ports(machine, rng.getrandbits(16))
    text = bytes(rng.randrange(1, 256) for _ in range(rng.choice((0, 1, 4, 12))))
    machine.cpu.mem_write(STRINGS * 16, text + b"\0")
    return machine.call(names["gaiji_puts"], [_coordinate(rng, 640), _coordinate(rng, 400),
                                              rng.choice((8, 16, 24)), STRINGS, 0, rng.randrange(16)]).void()


@test(name="super_put_rect", artifact="op", original_code=OP_DRAW["original_code"], original_data={},
      product_names=OP_DRAW["product"], trials=150,
      note="Real BFT patterns, including partly and fully clipped positions; VRAM is compared.")
def _super_put_rect(machine: Machine, names: dict, rng: random.Random) -> Result:
    # Only sprite BFTs: drawing a slot without a pattern reads segment 0.
    name = rng.choice([n for n in _load_files(machine, ".bft") if not n.startswith("gameft")])
    machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
    loaded = machine.call(names["super_entry"], [STRINGS, 0]).ax
    machine.ports.clear()
    if not 0 < loaded < 0x8000:
        raise RuntimeError(f"{name} did not load: {loaded}")
    result = machine.call(names["super_put_rect"], [_coordinate(rng, 640), _coordinate(rng, 400),
                                                    rng.randrange(0, loaded)]).void()
    # Inside the clip rectangle both call super_put(), whose product version
    # writes the planes directly instead of through the GRCG: compare VRAM.
    result.ports = []
    result.state["load"] = repr((name, loaded)).encode()
    return result


@test(name="graph_pack_put_8_noclip", artifact="maine",
      original_code={"noclip": 0x35F2}, original_data={},
      product_names={"noclip": "GRAPH_PACK_PUT_8_NOCLIP"}, trials=150,
      note="MAINE's row blitter (used by the cutscenes), including rows that start left of the screen.")
def _pack_put_8_noclip(machine: Machine, names: dict, rng: random.Random) -> Result:
    width = rng.choice((8, 16, 64, 320, 640))
    # Bytes around the row, so reads before or after it are visible.
    machine.cpu.mem_write(STRINGS * 16, bytes(rng.getrandbits(8) for _ in range(1024)))
    x = rng.choice((rng.randrange(-700, 640), 0, rng.randrange(-64, 8), rng.randrange(600, 660)))
    y = rng.choice((rng.randrange(0, 400), 400, rng.randrange(380, 410)))
    return machine.call(names["noclip"], [x, y, STRINGS, 256, width]).void()


_ports_test("egc_on", 0x0846, "EGC_ON", "maine")


def _graph_copy_page_test(name: str, artifact: str, original: int):
    @test(name=name, artifact=artifact, original_code={"copy": original}, original_data={},
          product_names={"copy": "GRAPH_COPY_PAGE"}, trials=6,
          note="Both pages filled with random data, then copied in either direction.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        machine.enable_pages()
        for page in (0, 1):
            machine._out(machine.cpu, 0xA6, 1, page, None)
            for plane, base in enumerate((0xA8000, 0xB0000, 0xB8000, 0xE0000)):
                data = bytes(rng.getrandbits(8) for _ in range(0x8000))
                machine.cpu.mem_write(base, data)
                machine.planes[plane][:] = data
        start = rng.choice((0, 1))
        machine._out(machine.cpu, 0xA6, 1, start, None)
        machine.ports.clear()
        result = machine.call(names["copy"], [rng.choice((0, 1))])
        result.dx = 0
        result.planes = machine.all_pages()
        return result


_graph_copy_page_test("graph_copy_page", "op", 0x156C)
_graph_copy_page_test("graph_copy_page_maine", "maine", 0x11C2)


PI_MAINE = {"original_code": {"pi_load": (0x0CC7, 0x00F5), "pi_put_8": (0x0CC7, 0x006D),
                              "pi_put_quarter_8": (0x0CC7, 0x013B)},
            "original_data": {"headers": 0x17BA, "buffers": 0x17A2},
            "product": {"pi_load": "@PI_LOAD$QINXC", "pi_put_8": "@PI_PUT_8$QIII",
                        "pi_put_quarter_8": "@PI_PUT_QUARTER_8$QIIII", "headers": "_pi_headers",
                        "buffers": "_pi_buffers"}}


@test(name="pi_put_8_maine", artifact="maine", original_code=PI_MAINE["original_code"],
      original_data=PI_MAINE["original_data"], product_names=PI_MAINE["product"], trials=16)
def _pi_put_8_maine(machine: Machine, names: dict, rng: random.Random) -> Result:
    slot, name, loaded = _load_pi(machine, names, rng)
    x = rng.choice((rng.randrange(-200, 640), 0, 160, rng.randrange(400, 700)))
    y = rng.choice((rng.randrange(-100, 400), 0, rng.randrange(300, 420)))
    result = machine.call(names["pi_put_8"], [x, y, slot]).void().hardware_only()
    result.state["load"] = repr((name, slot, loaded, x, y)).encode()
    return result


@test(name="pi_put_quarter_8", artifact="maine", original_code=PI_MAINE["original_code"],
      original_data=PI_MAINE["original_data"], product_names=PI_MAINE["product"], trials=24,
      note="Each quarter of the 640x400 ending sheets, at positions past every edge.")
def _pi_put_quarter_8(machine: Machine, names: dict, rng: random.Random) -> Result:
    # Quarters exist only in the 640x400 ending sheets; a smaller image would
    # be read past its end.
    choices = [n for n in _load_files(machine, ".pi") if n.startswith("ed") and n != "ed00.pi"]
    slot, name = rng.randrange(0, 6), rng.choice(choices)
    machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
    loaded = machine.call(names["pi_load"], [slot, STRINGS, 0]).ax
    x = rng.choice((rng.randrange(-200, 640), 0, 160, rng.randrange(400, 700)))
    y = rng.choice((rng.randrange(-100, 400), 0, 64, rng.randrange(300, 420)))
    quarter = rng.randrange(0, 4)
    result = machine.call(names["pi_put_quarter_8"], [x, y, slot, quarter]).void().hardware_only()
    result.state["load"] = repr((name, slot, loaded, x, y, quarter)).encode()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("--only", nargs="*", help="test names")
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = [run_test(t, args.build_dir.resolve(), args.seed) for t in TESTS
               if not args.only or t.name in args.only]
    for result in results:
        status = "same" if not result["differing"] else f"{result['differing']} differ"
        print(f"{result['test']}: {result['trials']} trials, {status}")
        for entry in result["first"]:
            print(f"  trial {entry['trial']}: {entry['detail']}")
    if args.output:
        args.output.write_text(json.dumps(results, indent=1) + "\n")
    return 0 if all(not r["differing"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

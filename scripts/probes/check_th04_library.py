#!/usr/bin/env python3
"""Run the original game's library routines and the product's on the same
inputs in a CPU and compare what they do.

The product once rewrote master.lib and similar routines in C or its own
assembly; it now links master.lib's own code, and the tests keep checking the
routines' behaviour. Each test puts the same logical state into both programs, using the
product's symbols and the original's addresses, and calls both with the same
arguments; installed interrupt handlers are called directly. Return
registers, port I/O and BIOS/DOS calls, graphics VRAM (GRCG and both pages),
text VRAM, files, the heap layout and the state variables must be identical.
Differences nothing can observe are filtered in the test that meets them,
with the reason. The three programs contain the same master.lib; `again()`
reruns a test against another program's copy.
See docs/reconstruction/product/TH04_LIBRARY_DIFFERENTIAL.md.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

from unicorn import (UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_INTR, UC_HOOK_MEM_WRITE,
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
        self.mcb_first = 0          # nonzero: DOS memory is an MCB chain
        self.gdc_mode = 0           # INT 18h AH=31h result in AL
        self.strategy = 0
        self.files: dict[int, bytearray] = {}
        self.positions: dict[int, int] = {}
        self.host_files: dict[str, bytes] = {}
        self.names: dict[int, str] = {}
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
        # Any write to port 64h re-arms the VSync interrupt; the value is
        # ignored, and master.lib versions write whatever AL holds.
        self.ports.append(("out", port, size, None if port == 0x64 else value))
        if port == 0xA6 and self.paged and (value & 1) != self.page:
            self._switch_page(value & 1)
        if port == 0x7C:
            self.grcg["mode"], self.grcg["index"] = value & 0xFF, 0
        elif port == 0x7E:
            self.grcg["tile"][self.grcg["index"] & 3] = value & 0xFF
            self.grcg["index"] += 1

    def every(self, instructions: int, action: Callable[["Machine"], None]) -> None:
        """Run `action` every few instructions, as a timer interrupt would.
        A code hook may change memory safely; a memory hook may not."""
        state = {"count": 0}

        def hook(cpu, _address, _size, _data):
            state["count"] += 1
            if state["count"] % instructions == 0:
                action(self)
        self.cpu.hook_add(UC_HOOK_CODE, hook)

    def tick(self, name: str, instructions: int = 50) -> None:
        """Advance a 16-bit counter regularly, as the VSync interrupt does."""
        def advance(machine: "Machine") -> None:
            value = word(machine.peek(name, 2), 0)
            machine.poke(name, ((value + 1) & 0xFFFF).to_bytes(2, "little"))
        self.every(instructions, advance)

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
        if number != 0x21:
            # BIOS and console calls are only recorded, with the registers
            # they read: graphics on/off (INT 18h 40h/41h) take none, the
            # display mode (42h) only CH, fast console output (INT 29h) AL.
            ah = ax >> 8
            if number == 0x18 and ah in (0x40, 0x41):
                self.ports.append(("int", number, ah))
            elif number == 0x18 and ah == 0x42:
                self.ports.append(("int", number, ah, cpu.reg_read(UC_X86_REG_CX) >> 8))
            elif number == 0x18 and ah == 0x31:
                self.ports.append(("int", number, ah))
                cpu.reg_write(UC_X86_REG_AX, (ax & 0xFF00) | self.gdc_mode)
                cpu.reg_write(UC_X86_REG_BX, cpu.reg_read(UC_X86_REG_BX) & 0x00FF)
            elif number == 0x29:
                self.ports.append(("int", number, ax & 0xFF))
            else:
                self.ports.append(("int", number, *(cpu.reg_read(r) for r in (
                    UC_X86_REG_AX, UC_X86_REG_BX, UC_X86_REG_CX, UC_X86_REG_DX))))
            return
        self.ports.append(("int", number, ax >> 8) if ax >> 8 != 0x02 else
                          ("int", number, 2, cpu.reg_read(UC_X86_REG_DX) & 0xFF))
        function = ax >> 8
        carry = 0
        if function == 0x02:                         # character output: DL
            ax = (ax & 0xFF00) | (cpu.reg_read(UC_X86_REG_DX) & 0xFF)
        elif self.mcb_first and function in (0x48, 0x49, 0x52, 0x58):
            carry, ax = self._mcb_dos(cpu, function, ax)
        elif function == 0x48:                       # allocate BX paragraphs
            size = cpu.reg_read(UC_X86_REG_BX)
            if self.free + size > HEAP_END:
                carry, ax = 1, 8
                cpu.reg_write(UC_X86_REG_BX, HEAP_END - self.free)
            else:
                ax, self.free = self.free, self.free + size
        elif function in (0x49, 0x4A):              # free / resize: accept
            ax = cpu.reg_read(UC_X86_REG_ES)
        elif function == 0x35:                     # get vector AL -> ES:BX
            vector = bytes(cpu.mem_read((ax & 0xFF) * 4, 4))
            cpu.reg_write(UC_X86_REG_BX, word(vector, 0))
            cpu.reg_write(UC_X86_REG_ES, word(vector, 2))
        elif function == 0x25:                     # set vector AL = DS:DX
            cpu.mem_write((ax & 0xFF) * 4, cpu.reg_read(UC_X86_REG_DX).to_bytes(2, "little")
                          + cpu.reg_read(UC_X86_REG_DS).to_bytes(2, "little"))
        elif function in (0x3C, 0x3D):             # create / open DS:DX
            name = string_at(cpu, cpu.reg_read(UC_X86_REG_DS), cpu.reg_read(UC_X86_REG_DX)).lower()
            if function == 0x3C:
                self.host_files[name] = b""
            if name in self.host_files:
                handle = next(h for h in range(5, 40) if h not in self.files)
                self.files[handle] = bytearray(self.host_files[name])
                self.names[handle] = name
                self.positions[handle] = 0
                ax = handle
            else:
                carry, ax = 1, 2
        elif function in (0x3E, 0x3F, 0x40, 0x42) and cpu.reg_read(UC_X86_REG_BX) not in self.files:
            carry, ax = 1, 6                       # invalid handle
        elif function == 0x3F:                     # read BX, CX bytes to DS:DX
            handle, count = cpu.reg_read(UC_X86_REG_BX), cpu.reg_read(UC_X86_REG_CX)
            data = self.files[handle][self.positions[handle]:self.positions[handle] + count]
            cpu.mem_write(cpu.reg_read(UC_X86_REG_DS) * 16 + cpu.reg_read(UC_X86_REG_DX), bytes(data))
            self.positions[handle] += len(data)
            ax = len(data)
        elif function == 0x40:                     # write BX, CX bytes from DS:DX
            handle, count = cpu.reg_read(UC_X86_REG_BX), cpu.reg_read(UC_X86_REG_CX)
            at, file = self.positions[handle], self.files[handle]
            if at + count > 0x100000:              # past the disk: nothing written
                count = 0
            elif count == 0:                       # truncate here
                del file[at:]
            else:
                data = bytes(cpu.mem_read(cpu.reg_read(UC_X86_REG_DS) * 16 + cpu.reg_read(UC_X86_REG_DX), count))
                file[len(file):at] = bytes(max(0, at - len(file)))
                file[at:at + count] = data
                self.positions[handle] = at + count
            ax = count
        elif function == 0x3E:                     # close: the file keeps its contents
            handle = cpu.reg_read(UC_X86_REG_BX)
            self.host_files[self.names.pop(handle)] = bytes(self.files.pop(handle))
            ax = 0
        elif function == 0x42:                     # seek
            handle = cpu.reg_read(UC_X86_REG_BX)
            where = (cpu.reg_read(UC_X86_REG_CX) << 16) | cpu.reg_read(UC_X86_REG_DX)
            base = (0, self.positions[handle], len(self.files[handle]))[ax & 0xFF]
            self.positions[handle] = (base + where) & 0xFFFFFFFF
            ax = self.positions[handle] & 0xFFFF
            cpu.reg_write(UC_X86_REG_DX, self.positions[handle] >> 16)
        elif function == 0x33:                     # break flag / boot drive query
            pass
        elif function in (0x44, 0x45, 0x46, 0x57, 0x5C):  # handle services not modelled
            carry, ax = 1, 1
        else:
            raise RuntimeError(f"unemulated DOS function {function:02X}h")
        cpu.reg_write(UC_X86_REG_AX, ax & 0xFFFF)
        # Unicorn does not perform the INT: execution continues after it, so
        # the result flags go straight into the register.
        flags = cpu.reg_read(UC_X86_REG_EFLAGS)
        cpu.reg_write(UC_X86_REG_EFLAGS, (flags & ~1) | carry)

    # --- DOS memory chain ------------------------------------------------------
    PSP = 0x0FF0
    LIST_OF_LISTS = (0x0060, 0x0026)

    def enable_mcb(self, blocks: list[tuple[int, int, int, bytes]]) -> None:
        """Lay out DOS memory as an MCB chain of (segment, owner, size, data)
        blocks, each directly after the previous one, and serve 48h/49h/52h/
        58h from it as DOS does."""
        self.mcb_first = blocks[0][0]
        for index, (segment, owner, size, data) in enumerate(blocks):
            last = index == len(blocks) - 1
            if not last:
                assert blocks[index + 1][0] == segment + 1 + size
            self._mcb_write(segment, "Z" if last else "M", owner, size)
            self.cpu.mem_write((segment + 1) * 16, data)
        segment, offset = self.LIST_OF_LISTS
        self.cpu.mem_write(segment * 16 + offset - 2, self.mcb_first.to_bytes(2, "little"))

    def _mcb_write(self, segment: int, flag: str, owner: int, size: int) -> None:
        self.cpu.mem_write(segment * 16, flag.encode() + owner.to_bytes(2, "little") + size.to_bytes(2, "little"))

    def mcb_chain(self) -> list[tuple[int, str, int, int]]:
        chain, segment = [], self.mcb_first
        while True:
            raw = bytes(self.cpu.mem_read(segment * 16, 5))
            flag, owner, size = chr(raw[0]), word(raw, 1), word(raw, 3)
            if flag not in "MZ":
                raise RuntimeError(f"MCB chain broken at {segment:04X}")
            chain.append((segment, flag, owner, size))
            if flag == "Z":
                return chain
            segment += 1 + size

    def _mcb_dos(self, cpu, function: int, ax: int) -> tuple[int, int]:
        if function == 0x52:
            segment, offset = self.LIST_OF_LISTS
            cpu.reg_write(UC_X86_REG_ES, segment)
            cpu.reg_write(UC_X86_REG_BX, offset)
            return 0, ax
        if function == 0x58:
            if ax & 0xFF == 0:
                return 0, self.strategy
            self.strategy = cpu.reg_read(UC_X86_REG_BX)
            return 0, ax
        if function == 0x49:
            mcb = (cpu.reg_read(UC_X86_REG_ES) - 1) & 0xFFFF
            if mcb not in {b[0] for b in self.mcb_chain()}:
                return 1, 9
            flag = chr(self.cpu.mem_read(mcb * 16, 1)[0])
            self._mcb_write(mcb, flag, 0, word(bytes(self.cpu.mem_read(mcb * 16 + 3, 2)), 0))
            return 0, ax
        # 48h. DOS merges free neighbours while it searches.
        chain = self.mcb_chain()
        merged: list[list] = []
        for segment, flag, owner, size in chain:
            if merged and merged[-1][2] == 0 and owner == 0:
                merged[-1][1], merged[-1][3] = flag, merged[-1][3] + 1 + size
            else:
                merged.append([segment, flag, owner, size])
        for segment, flag, owner, size in merged:
            self._mcb_write(segment, flag, owner, size)
        want = cpu.reg_read(UC_X86_REG_BX)
        free = [b for b in merged if b[2] == 0 and b[3] >= want]
        if not free:
            cpu.reg_write(UC_X86_REG_BX, max([b[3] for b in merged if b[2] == 0], default=0))
            return 1, 8
        block = (free[0] if self.strategy & 3 == 0 else
                 min(free, key=lambda b: b[3]) if self.strategy & 3 == 1 else free[-1])
        segment, flag, _owner, size = block
        if size == want:
            self._mcb_write(segment, flag, self.PSP, size)
            return 0, segment + 1
        rest = size - want - 1
        if self.strategy & 3 == 2:                 # last fit: the top end
            self._mcb_write(segment, "M", 0, rest)
            self._mcb_write(segment + 1 + rest, flag, self.PSP, want)
            return 0, segment + 2 + rest
        self._mcb_write(segment, "M", self.PSP, want)
        self._mcb_write(segment + 1 + want, flag, 0, rest)
        return 0, segment + 1

    # --- calls -----------------------------------------------------------------
    def call(self, symbol: str | tuple[int, int], args: list[int], *, far: bool = True, pascal: bool = True,
             registers: dict | None = None, limit: int = 400_000_000) -> Result:
        """Far-call a symbol, or a (segment, offset) such as an installed
        interrupt handler; for a handler, pass the FLAGS word as the argument."""
        if not far:
            raise NotImplementedError("only far library routines are tested")
        cs, ip = symbol if isinstance(symbol, tuple) else self.program.far(symbol)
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


_ARCHIVES: dict[str, tuple[bytes, list[str]]] | None = None


def archives() -> dict[str, tuple[bytes, list[str]]]:
    """Both PF archives as stored on the attested original image, with their
    member names."""
    global _ARCHIVES
    if _ARCHIVES is None:
        from prepare_th04_maine_diagnostic_hdi import Fat12, u16, u32
        from probe_th04_pf_archive import ARCHIVES, parse_archive
        fat = Fat12(bytearray((ROOT / ".analysis/runtime/images/zun.hdi").read_bytes()))
        folder = fat.find_entry([fat.root], b"GENSO      ")
        directory = [fat.cluster_offset(c) for c in fat.chain(u16(fat.image, folder + 26))]
        _ARCHIVES = {}
        for archive_id, expected in ARCHIVES.items():
            entry = fat.find_entry(directory, expected["fat_name"])
            blob = fat.file_bytes(u16(fat.image, entry + 26), u32(fat.image, entry + 28))
            _, members = parse_archive(blob, archive_id, expected)
            _ARCHIVES[archive_id] = (bytes(blob), sorted(members))
    return _ARCHIVES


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


def again(source: str, name: str, artifact: str, code: dict, data: dict | None = None,
          product: dict | None = None) -> None:
    """Run an existing test against another program's copy of the routine.
    OP and MAINE link another master.lib version than MAIN."""
    base = next(t for t in TESTS if t.name == source)
    TESTS.append(replace(base, name=name, artifact=artifact, original_code=code,
                         original_data=base.original_data if data is None else data,
                         product_names={**base.product_names, **(product or {})}))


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
         "product": {"owner": "_vsync_OldMask", "count": "_vsync_Count1"}}


@test(name="vsync_wait", artifact="main",
      original_code={"vsync_wait": 0x2462}, original_data=VSYNC["original_data"],
      product_names={"vsync_wait": "VSYNC_WAIT", **VSYNC["product"]}, trials=20,
      note="Port path, and the interrupt-counter path with a ticking vsync_Count1.")
def _vsync_wait(machine: Machine, names: dict, rng: random.Random) -> Result:
    owner = rng.choice((0, 1))
    machine.poke(names["owner"], bytes([owner]))
    if owner:
        machine.poke(names["count"], rng.getrandbits(16).to_bytes(2, "little"))
        machine.tick(names["count"])
    machine.reads = rng.choice((0, 1))     # start inside or outside a blank
    result = machine.call(names["vsync_wait"], []).void()
    result.state["owner"] = bytes([owner])
    return result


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


SUPER = {"original_code": {"assign_dos": 0x2508, "entry": 0x2A74, "cancel": 0x2AFE, "free": 0x2748,
                           "allocbyte": 0x2578, "hfree": 0x267C},
         "original_data": {"patnum": 0x7A8, "patsize": 0x2EC4, "patdata": 0x2AC4, "buffer": 0x7A6,
                           "palettes": 0x2A82},
         "product": {"assign_dos": "MEM_ASSIGN_DOS", "entry": "SUPER_ENTRY_BFNT", "cancel": "SUPER_CANCEL_PAT",
                     "free": "SUPER_FREE", "allocbyte": "HMEM_ALLOCBYTE", "hfree": "HMEM_FREE",
                     "patnum": "_super_patnum", "patsize": "_super_patsize",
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
      note="Real BFT files; loads, random cancels, a second load and super_free(), between "
           "unrelated heap blocks; the heap layout afterwards is probed by allocating. DOS read "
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

    others = []

    def other():
        if others and rng.random() < 0.4:
            handle = others.pop(rng.randrange(len(others)))
            machine.call(names["hfree"], [handle])
            log.append(("hfree", handle))
        else:
            size = rng.choice((16, 100, 3000, 20000))
            others.append(machine.call(names["allocbyte"], [size]).ax)
            log.append(("alloc", size, others[-1]))

    for _ in range(rng.randrange(0, 3)):
        other()
    load()
    other()
    count = word(machine.peek(names["patnum"], 2), 0)
    for _ in range(rng.randrange(0, 4)):
        slot = rng.randrange(0, count + 2)
        log.append(("cancel", slot, machine.call(names["cancel"], [slot]).ax, _super_state(machine, names)))
    load()
    result = machine.call(names["free"], []).void()
    log.append(("free", _super_state(machine, names), machine.peek(names["buffer"], 2)))
    log.append(("probe", [machine.call(names["allocbyte"], [size]).ax
                          for size in (16, 9216, 100, 40000, 3000, 16, 16)]))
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


def _ports_test(name: str, original: int, product: str, artifact: str = "main", data: dict | None = None):
    """A routine without arguments: port I/O, BIOS and console calls, the BIOS
    work area, and the named variables."""
    data = data or {}
    @test(name=name, artifact=artifact, original_code={"f": original},
          original_data={k: v[0] for k, v in data.items()},
          product_names={"f": product, **{k: v[1] for k, v in data.items()}}, trials=3)
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        machine.cpu.mem_write(0x400, bytes(rng.getrandbits(8) for _ in range(0x200)))
        for key in data:
            machine.poke(names[key], bytes(rng.getrandbits(8) for _ in range(data[key][2])))
        result = machine.call(names["f"], []).void()
        result.state["bios"] = bytes(machine.cpu.mem_read(0x400, 0x200))
        for key in data:
            result.state[key] = machine.peek(names[key], data[key][2])
        return result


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


def _frame_delay_test(name: str, original: tuple[int, int], product: str):
    @test(name=name, artifact="op", original_code={"delay": original},
          original_data={"count": 0x1AC6}, product_names={"delay": product, "count": "_vsync_Count1"},
          trials=12, note="vsync_Count1 ticks as the VSync interrupt would; the counter on return is compared.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        machine.poke(names["count"], rng.getrandbits(16).to_bytes(2, "little"))
        machine.tick(names["count"], 200)
        frames = rng.choice((0, 1, 2, 5, 30))
        result = machine.call(names["delay"], [frames]).void()
        result.state["count"] = machine.peek(names["count"], 2)
        return result


_frame_delay_test("frame_delay", (0x0DA1, 0x002B), "@FRAME_DELAY$QI")
_frame_delay_test("frame_delay_2", (0x0DA1, 0x0CCE), "@FRAME_DELAY_2$QI")


RESPAL_ID = b"pal98 grb\0"


@test(name="respal", artifact="op",
      original_code={"create": 0x2F48, "free": 0x2FBE, "exist": 0x2F0C}, original_data={},
      product_names={"create": "RESPAL_CREATE", "free": "RESPAL_FREE", "exist": "RESPAL_EXIST"},
      trials=300,
      note="Random DOS memory chains (a free hole below the program, blocks above it, "
           "tagged and decoy blocks), random call sequences, random allocation strategy.")
def _respal(machine: Machine, names: dict, rng: random.Random) -> Result:
    blocks, segment = [], 0x0300
    low = rng.choice((3, 4, 5, 8, 0x20, 0x7E))          # the hole below the program
    blocks.append((segment, rng.choice((0, 0, machine.PSP)), low, b""))
    segment += 1 + low
    blocks.append((segment, 8, HEAP - segment - 1, b""))  # the program and its data
    segment = HEAP
    for _ in range(rng.randrange(1, 7)):
        size = rng.choice((3, 4, 5, 6, 0x10, 0x40))
        owner = rng.choice((0, 0, machine.PSP, 0xFFFF))
        data = RESPAL_ID if rng.random() < 0.2 else RESPAL_ID[:rng.randrange(0, 10)] + b"x"
        blocks.append((segment, owner, size, data))
        segment += 1 + size
    full = rng.random() < 0.15                           # no room for 4 paragraphs
    blocks.append((segment, machine.PSP if full else 0, HEAP_END - segment - 1, b""))
    if full:
        blocks[0] = (blocks[0][0], machine.PSP, low, b"")
    machine.enable_mcb(blocks)
    machine.strategy = rng.choice((0, 1, 2))
    machine.ports.clear()
    calls = []
    for _ in range(rng.randrange(1, 6)):
        name = rng.choice(("create", "create", "free", "free", "exist"))
        called = machine.call(names[name], [])
        calls.append((name, None if name == "free" else called.ax, called.error))
    result = Result()
    result.state["calls"] = repr(calls).encode()
    result.state["chain"] = repr(machine.mcb_chain()).encode()
    result.state["strategy"] = bytes([machine.strategy])
    result.state["headers"] = b"".join(bytes(machine.cpu.mem_read((s + 1) * 16, 16))
                                       for s, _f, _o, _z in machine.mcb_chain())
    result.ports = list(machine.ports)
    return result


# OP and MAINE copies of the routines tested above. Addresses are read from
# the far calls of found game code, or from the routines' own code.
PALETTE_DATA = {"op": {"tone": 0x586, "palettes": 0x1A96, "note": 0x5B8, "owner": 0x856, "count": 0x1AC6},
                "maine": {"tone": 0x132, "palettes": 0xECA, "note": 0x164, "owner": 0x402, "count": 0xEFA}}
for _artifact, _code in (("op", {"irand": 0x204E, "show": 0x1DE0, "wait": 0x2648, "black_in": 0x0622,
                                 "black_out": 0x0666, "white_in": 0x266E, "seed": 0x5C4,
                                 "heap": (0x26E2, 0x28FE, 0x2752, 0x2856),
                                 "super": (0x2A86, 0x2B10, 0x2922), "super_data": (0x88A, 0x1ED8, 0x1AD8, 0x888),
                                 "gaiji": (0x1332, 0x1356, 0x1372), "egc": (0x0838, 0x084E, 0x086E)}),
                         ("maine", {"irand": 0x1C5A, "show": 0x19EC, "wait": 0x2206, "black_in": 0x0622,
                                    "black_out": 0x0666, "white_in": 0x222C, "white_out": 0x226C, "seed": 0x170,
                                    "heap": (0x22E0, 0x24FC, 0x2350, 0x2454),
                                    "super": (0x2684, 0x270E, 0x2520),
                                    "super_data": (0x436, 0x130C, 0xF0C, 0x434),
                                    "gaiji": (0x0EEE, 0x0F12, 0x0F2E), "egc": (0x0846, 0x085C, 0x087C)})):
    _data = PALETTE_DATA[_artifact]
    again("irand", f"irand_{_artifact}", _artifact, {"irand": _code["irand"]}, {"seed": _code["seed"]})
    for _source in ("palette_show", "palette_show_lcd"):
        again(_source, f"{_source}_{_artifact}", _artifact, {"palette_show": _code["show"]},
              {k: _data[k] for k in ("tone", "palettes", "note")})
    again("vsync_wait", f"vsync_wait_{_artifact}", _artifact, {"vsync_wait": _code["wait"]},
          {k: _data[k] for k in ("owner", "count")})
    for _fade in ("black_in", "black_out", "white_in", "white_out"):
        if _fade in _code:
            again(f"palette_{_fade}", f"palette_{_fade}_{_artifact}", _artifact, {"fade": _code[_fade]}, _data)
    _assign, _unassign, _allocbyte, _hfree = _code["heap"]
    again("heap", f"heap_{_artifact}", _artifact,
          {"assign_dos": _assign, "unassign": _unassign, "allocbyte": _allocbyte, "free": _hfree})
    _entry, _cancel, _free = _code["super"]
    _patnum, _patsize, _patdata, _buffer = _code["super_data"]
    again("super_bfnt", f"super_bfnt_{_artifact}", _artifact,
          {"assign_dos": _assign, "entry": _entry, "cancel": _cancel, "free": _free,
           "allocbyte": _allocbyte, "hfree": _hfree},
          {"patnum": _patnum, "patsize": _patsize, "patdata": _patdata, "buffer": _buffer,
           "palettes": _data["palettes"]})
    _backup, _restore, _gentry = _code["gaiji"]
    for _source in ("gaiji_backup_restore", "gaiji_entry_bfnt"):
        again(_source, f"{_source}_{_artifact}", _artifact,
              {"assign_dos": _assign, "backup": _backup, "restore": _restore, "entry": _gentry})
    _on, _off, _start = _code["egc"]
    if _artifact == "op":
        _ports_test("egc_on_op", _on, "EGC_ON", "op")
    _ports_test(f"egc_off_{_artifact}", _off, "EGC_OFF", _artifact)
    _ports_test(f"egc_start_{_artifact}", _start, "EGC_START", _artifact)

again("gaiji_putca", "gaiji_putca_maine", "maine", {"putca": 0x0FC4}, {"tvram": 0x3F6})
again("gaiji_putsa", "gaiji_putsa_maine", "maine", {"putsa": 0x1008}, {"tvram": 0x3F6})

# OP's start-up and exit routines. MAINE links the product's copies but never
# calls them.
for _name, _address, _symbol in (("text_cursor_hide", 0x2520, "TEXT_CURSOR_HIDE"),
                                 ("text_cursor_show", 0x2526, "TEXT_CURSOR_SHOW"),
                                 ("text_systemline_hide", 0x252C, "TEXT_SYSTEMLINE_HIDE"),
                                 ("text_systemline_show", 0x2532, "TEXT_SYSTEMLINE_SHOW"),
                                 ("key_beep_off", 0x1D5E, "KEY_BEEP_OFF"),
                                 ("key_beep_on", 0x1D6A, "KEY_BEEP_ON")):
    _ports_test(_name, _address, _symbol, "op")
_ports_test("graph_start", 0x1D32, "GRAPH_START", "op",
            {"tone": (0x586, "_PaletteTone", 2), "palettes": (0x1A96, "_Palettes", 48),
             "note": (0x5B8, "_PaletteNote", 2)})


STUB = 0x0070   # 0070:0000 RETF, 0070:0001 IRET


def _vector(machine: Machine, number: int) -> tuple[int, int]:
    raw = bytes(machine.cpu.mem_read(number * 4, 4))
    return word(raw, 2), word(raw, 0)


@test(name="vsync_irq", artifact="op",
      original_code={"start": 0x2552, "end": 0x2600},
      original_data={"count1": 0x1AC6, "count2": 0x1AC8, "owner": 0x856, "proc": 0x850},
      product_names={"start": "VSYNC_START", "end": "VSYNC_END", "count1": "_vsync_Count1",
                     "count2": "_vsync_Count2", "owner": "_vsync_OldMask", "proc": "_vsync_Proc"},
      trials=60,
      note="vsync_start() twice, the installed VSync and CRT BIOS handlers fired, vsync_end(); "
           "24 and 31 kHz modes, with and without vsync_Proc.")
def _vsync_irq(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.cpu.mem_write(STUB * 16, b"\xCB\xCF")
    old_vsync = rng.getrandbits(32).to_bytes(4, "little")
    machine.cpu.mem_write(0x0A * 4, old_vsync)
    machine.cpu.mem_write(0x18 * 4, (1).to_bytes(2, "little") + STUB.to_bytes(2, "little"))
    machine.cpu.mem_write(0x45C, bytes([rng.choice((0, 0x40)) | (rng.getrandbits(8) & 0xBF)]))
    machine.gdc_mode = rng.choice((0x00, 0x0C, 0x04, 0x08, 0xFF, 0x0D))
    machine.poke(names["owner"], b"\0")
    stream_ports(machine, rng.getrandbits(16))
    log = [("start", machine.call(names["start"], []).error)]
    handler, crt = _vector(machine, 0x0A), _vector(machine, 0x18)
    log.append(("installed", handler != (word(old_vsync, 2), word(old_vsync, 0)), crt != (STUB, 1)))
    log.append(("start again", machine.call(names["start"], []).error))
    proc = rng.choice((0, STUB << 16))
    machine.poke(names["proc"], proc.to_bytes(4, "little"))
    for _ in range(rng.randrange(0, 14)):
        log.append(("vsync", machine.call(handler, [0x0202]).error,
                    machine.peek(names["count1"], 2), machine.peek(names["count2"], 2)))
    log.append(("crt", machine.call(crt, [0x0202]).error))
    log.append(("end", machine.call(names["end"], []).error, _vector(machine, 0x0A), _vector(machine, 0x18)))
    log.append(("end again", machine.call(names["end"], []).error))
    # vsync_end() in OP and MAINE restores the vectors through dos_setvect(),
    # which also reads the current vector (DOS 35h); reading has no effect.
    result = Result(ports=[event for event in machine.ports if event[:3] != ("int", 0x21, 0x35)])
    result.state["log"] = repr(log).encode()
    result.state["owner"] = machine.peek(names["owner"], 1)
    return result


again("vsync_irq", "vsync_irq_maine", "maine", {"start": 0x2110, "end": 0x21BE},
      {"count1": 0xEFA, "count2": 0xEFC, "owner": 0x402, "proc": 0x3FC})


def _js_ports(machine: Machine, rng: random.Random, board: bool = False) -> None:
    stream_ports(machine, rng.getrandbits(16))
    if not board and rng.random() < 0.3:         # no sound board: the port floats
        streamed = machine.port_reads
        machine.port_reads = lambda port: 0xFF if port == 0x188 else streamed(port)


@test(name="js_start", artifact="op", original_code={"start": 0x323A}, original_data={"exist": 0x57C},
      product_names={"start": "JS_START", "exist": "_js_bexist"}, trials=60,
      note="OPN status and data reads from a random stream, or a missing board.")
def _js_start(machine: Machine, names: dict, rng: random.Random) -> Result:
    _js_ports(machine, rng)
    result = machine.call(names["start"], [])
    result.dx = 0
    result.state["exist"] = machine.peek(names["exist"], 2)
    return result


@test(name="js_sense", artifact="op", original_code={"sense": 0x349A}, original_data={},
      product_names={"sense": "JS_SENSE"}, trials=60)
def _js_sense(machine: Machine, names: dict, rng: random.Random) -> Result:
    _js_ports(machine, rng, board=True)           # only called when js_start() found one
    result = machine.call(names["sense"], [])
    result.dx = 0
    return result


again("js_start", "js_start_maine", "maine", {"start": 0x2B6E}, {"exist": 0x128})
again("js_sense", "js_sense_maine", "maine", {"sense": 0x2CFC})


@test(name="grcg_setcolor", artifact="op", original_code={"setcolor": 0x10D2}, original_data={},
      product_names={"setcolor": "GRCG_SETCOLOR"}, trials=100)
def _grcg_setcolor(machine: Machine, names: dict, rng: random.Random) -> Result:
    mode = rng.choice((0x80, 0xC0, 0x00, rng.getrandbits(8)))
    color = rng.choice((rng.randrange(0, 16), rng.getrandbits(16)))
    return machine.call(names["setcolor"], [mode, color]).void()


again("grcg_setcolor", "grcg_setcolor_maine", "maine", {"setcolor": 0x0C82})


@test(name="grcg_byteboxfill_x", artifact="op", original_code={"fill": 0x0CA4},
      original_data={"clip_top": 0x514, "clip_height": 0x516, "clip_segment": 0x51A},
      product_names={"fill": "GRCG_BYTEBOXFILL_X", "clip_top": "_ClipYT", "clip_height": "_ClipYH",
                     "clip_segment": "_ClipYT_seg"},
      trials=150, note="Under a random GRCG tile, with boxes past the top and bottom clip.")
def _grcg_byteboxfill_x(machine: Machine, names: dict, rng: random.Random) -> Result:
    _full_screen_clip(machine, names)
    machine._out(machine.cpu, 0x7C, 1, 0xC0, None)
    for _ in range(4):
        machine._out(machine.cpu, 0x7E, 1, rng.getrandbits(8), None)
    machine.ports.clear()
    left, right = sorted(rng.randrange(0, 80) for _ in range(2))
    top, bottom = sorted(rng.choice((rng.randrange(-50, 450), rng.randrange(0, 400))) for _ in range(2))
    return machine.call(names["fill"], [left, top, right, bottom]).void()


again("grcg_byteboxfill_x", "grcg_byteboxfill_x_maine", "maine", {"fill": 0x0BEA},
      {"clip_top": 0xE2, "clip_height": 0xE4, "clip_segment": 0xE8})


@test(name="graph_scrollup", artifact="maine", original_code={"scroll": 0x1988},
      original_data={"lines": 0x120, "zoom": 0x124},
      product_names={"scroll": "GRAPH_SCROLLUP", "lines": "_graph_VramLines", "zoom": "_graph_VramZoom"},
      trials=100, note="GDC status read from a random stream.")
def _graph_scrollup(machine: Machine, names: dict, rng: random.Random) -> Result:
    lines, zoom = rng.choice(((400, 0), (200, 1), (400, 0)))
    machine.poke(names["lines"], lines.to_bytes(2, "little"))
    machine.poke(names["zoom"], zoom.to_bytes(2, "little"))
    stream = random.Random(rng.getrandbits(32))
    machine.port_reads = lambda port: stream.getrandbits(8) if port == 0xA0 else 0
    line = rng.choice((0, 1, 100, 399, 400, rng.randrange(0, 0x10000)))
    return machine.call(names["scroll"], [line]).void()


def _graph_pi_free_test(name: str, artifact: str, pi: dict, free: int, allocbyte: int):
    @test(name=name, artifact=artifact, original_code={**pi["original_code"], "free": free, "allocbyte": allocbyte},
          original_data=pi["original_data"],
          product_names={**pi["product"], "free": "GRAPH_PI_FREE", "allocbyte": "HMEM_ALLOCBYTE"},
          trials=16, note="graph_pi_free() of a loaded slot; the heap is probed by allocating afterwards.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        slots = []
        for _ in range(rng.randrange(1, 4)):
            slots.append(_load_pi(machine, names, rng))
        slot = rng.choice(slots)[0]
        header = machine.data_address(names["headers"]) + 0x48 * slot - machine.ds * 16
        buffer = machine.peek(names["buffers"], 4, 4 * slot)
        result = machine.call(names["free"], [machine.ds, header, word(buffer, 2), word(buffer, 0)]).void()
        result = result.hardware_only()
        result.state["header"] = machine.peek(names["headers"], 0x48, 0x48 * slot)
        result.state["probe"] = repr([(s[1], s[2]) for s in slots] + [
            machine.call(names["allocbyte"], [size]).ax for size in (16, 1000, 40000, 64000, 16)]).encode()
        return result


_graph_pi_free_test("graph_pi_free", "op", PI_OP, 0x1618, 0x2752)
_graph_pi_free_test("graph_pi_free_maine", "maine", PI_MAINE, 0x1274, 0x2350)


FILE_OP = {"original_code": {"ropen": 0x0A7A, "read": 0x09C6, "seek": 0x0AB6, "close": 0x095A,
                             "create": 0x096A, "write": 0x0AF8, "append": 0x089A, "exist": 0x09AA},
           "original_data": {"buffer_size": 0x540, "buffer": 0x1A82},
           "product": {"ropen": "FILE_ROPEN", "read": "FILE_READ", "seek": "FILE_SEEK", "close": "FILE_CLOSE",
                       "create": "FILE_CREATE", "write": "FILE_WRITE", "append": "FILE_APPEND",
                       "exist": "FILE_EXIST", "buffer_size": "_file_BufferSize",
                       "buffer": "_file_Buffer"}}
FILE_BUFFER = 0x0200   # segment of the optional file buffer
READ_BUFFER = 0x0100   # segment for file_read()/file_write() data


@test(name="file_io", artifact="op", original_code=FILE_OP["original_code"],
      original_data=FILE_OP["original_data"], product_names=FILE_OP["product"], trials=300,
      note="Random sequences of open, read, seek, write, create, append, close and exist on "
           "small files, unbuffered as the game runs them and with a buffer; every result, the "
           "bytes read and the files afterwards are compared.")
def _file_io(machine: Machine, names: dict, rng: random.Random) -> Result:
    machine.host_files.update({"a.dat": bytes(rng.getrandbits(8) for _ in range(rng.randrange(0, 700))),
                               "b.dat": bytes(rng.getrandbits(8) for _ in range(rng.randrange(0, 70)))})
    if rng.random() < 0.5:
        size = rng.choice((16, 64, 256, 0x400))
        machine.poke(names["buffer_size"], size.to_bytes(2, "little"))
        machine.poke(names["buffer"], (FILE_BUFFER << 16).to_bytes(4, "little"))
    log = []

    def name_arg():
        name = rng.choice(("a.dat", "b.dat", "c.dat", "missing.dat"))
        machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
        return name

    operations = ["ropen", "read", "read", "seek", "write", "write", "close", "create", "append", "exist"]
    if "size" in names:
        operations.append("size")
    for _ in range(rng.randrange(3, 25)):
        operation = rng.choice(operations)
        if operation in ("ropen", "create", "append", "exist"):
            entry = (operation, name_arg(), machine.call(names[operation], [STRINGS, 0]).ax)
        elif operation == "read":
            count = rng.choice((0, 1, 7, 100, 300, 0x800))
            machine.cpu.mem_write(READ_BUFFER * 16, bytes(0x800))
            got = machine.call(names["read"], [READ_BUFFER, 0, count]).ax
            entry = ("read", count, got, bytes(machine.cpu.mem_read(READ_BUFFER * 16, min(count, 0x800))))
        elif operation == "seek":
            position, direction = rng.choice((0, 5, 100, 1000, -3, -100)), rng.randrange(0, 3)
            machine.call(names["seek"], [(position >> 16) & 0xFFFF, position & 0xFFFF, direction])
            entry = ("seek", position, direction)
        elif operation == "write":
            data = bytes(rng.getrandbits(8) for _ in range(rng.choice((0, 1, 10, 200, 600))))
            machine.cpu.mem_write(READ_BUFFER * 16, data)
            entry = ("write", len(data), machine.call(names["write"], [READ_BUFFER, 0, len(data)]).ax)
        elif operation == "size":
            called = machine.call(names["size"], [])
            entry = ("size", called.ax, called.dx)
        else:
            machine.call(names["close"], [])
            entry = ("close",)
        log.append(entry)
    machine.call(names["close"], [])
    result = Result(ports=list(machine.ports))
    result.state["log"] = repr(log).encode()
    result.state["files"] = repr(sorted(machine.host_files.items())).encode()
    return result


again("file_io", "file_io_maine", "maine",
      {"ropen": 0x0A88, "read": 0x09D4, "seek": 0x0AC4, "close": 0x0968, "create": 0x0978,
       "write": 0x0B14, "append": 0x08A8, "exist": 0x09B8, "size": 0x0B06},
      {"buffer_size": 0xEC, "buffer": 0xEB6}, {"size": "FILE_SIZE"})


@test(name="dos_puts2", artifact="op", original_code={"puts": 0x07B8}, original_data={},
      product_names={"puts": "DOS_PUTS2"}, trials=40)
def _dos_puts2(machine: Machine, names: dict, rng: random.Random) -> Result:
    text = bytes(rng.choice((10, 13, 32, 65, 0x82, rng.randrange(1, 256))) for _ in range(rng.randrange(0, 60)))
    machine.cpu.mem_write(STRINGS * 16, text + b"\0")
    return machine.call(names["puts"], [STRINGS, 0]).void()


PF_ARCHIVE_NAMES = {"main": b"\x93\x8c\x95\xfb\x8c\xb6\x91z.\x8b\xbd",
                    "op_end": b"\x8c\xb6\x91z\x8b\xbded.dat"}


def _pf_test(name: str, artifact: str, archive: str, code: dict, bufsiz: tuple[int, int]):
    @test(name=name, artifact=artifact, original_code=code, original_data={"bufsiz": bufsiz[0]},
          product_names={"pfstart": "PFSTART", "pfend": "PFEND", "assign_dos": "MEM_ASSIGN_DOS",
                         "allocbyte": "HMEM_ALLOCBYTE", "bufsiz": "_bbufsiz"},
          trials=40,
          note="pfstart() on the real archive, then DOS opens, reads, seeks and closes through the "
               "installed INT 21h handler: members by name in several forms, plain and missing "
               "files, write opens, the other hooked functions, a second pfstart(). Results, "
               "error flags, bytes read, every DOS call, the restored vector after pfend() and "
               "the heap layout are compared.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        blob, members = archives()[archive]
        archive_name = PF_ARCHIVE_NAMES[archive]
        machine.host_files[archive_name.decode("latin-1").lower()] = blob
        machine.host_files["plain.txt"] = bytes(rng.getrandbits(8) for _ in range(300))
        machine.call(names["assign_dos"], [0x2000])
        machine.poke(names["bufsiz"], bufsiz[1].to_bytes(2, "little"))
        # +2: INT 21h; RETF 2, which keeps DOS's flags as DOS itself does.
        machine.cpu.mem_write(STUB * 16, b"\xCB\xCF\xCD\x21\xCA\x02\x00")
        machine.cpu.mem_write(0x21 * 4, (2).to_bytes(2, "little") + STUB.to_bytes(2, "little"))
        machine.cpu.mem_write(STRINGS * 16, archive_name + b"\0")
        log = [("pfstart", machine.call(names["pfstart"], [STRINGS, 0]).error)]
        hook = _vector(machine, 0x21)
        log.append(("hooked", hook != (STUB, 2)))
        handles = [5]

        def dos(**registers):
            reg = {UC_X86_REG_AX: registers.get("ax", 0), UC_X86_REG_BX: registers.get("bx", 0),
                   UC_X86_REG_CX: registers.get("cx", 0), UC_X86_REG_DX: registers.get("dx", 0),
                   UC_X86_REG_DS: registers.get("ds", machine.ds)}
            called = machine.call(hook, [0x0202], registers=reg)
            return (called.ax, called.dx if registers.get("ax", 0) >> 8 == 0x42 else None,
                    machine.cpu.reg_read(UC_X86_REG_EFLAGS) & 1, called.error)

        for _ in range(rng.randrange(4, 30)):
            operation = rng.choice(("open", "open", "read", "read", "read", "seek", "close", "other",
                                    "pfstart"))
            if operation == "open":
                target = rng.choice(members + ["plain.txt", "missing.bft"])
                target = rng.choice((target, target.lower(), "A:\\" + target, "data\\" + target))
                machine.cpu.mem_write(READ_BUFFER * 16, target.encode() + b"\0")
                got = dos(ax=0x3D00 | rng.choice((0, 0, 0, 2)), ds=READ_BUFFER, dx=0)
                if not got[2]:
                    handles.append(got[0])
                log.append(("open", target, got))
            elif operation == "read":
                count = rng.choice((0, 1, 16, 300, 4000, 0x8000))
                machine.cpu.mem_write(READ_BUFFER * 16, bytes(0x8000))
                got = dos(ax=0x3F00, bx=rng.choice(handles), cx=count, ds=READ_BUFFER, dx=0)
                log.append(("read", count, got, bytes(machine.cpu.mem_read(READ_BUFFER * 16, min(got[0], 0x8000)))
                            if not got[2] else b""))
            elif operation == "seek":
                offset = rng.choice((0, 1, 100, 5000, -1, -100))
                got = dos(ax=0x4200 | rng.randrange(0, 3), bx=rng.choice(handles),
                          cx=(offset >> 16) & 0xFFFF, dx=offset & 0xFFFF)
                log.append(("seek", offset, got))
            elif operation == "other":
                function = rng.choice((0x40, 0x44, 0x45, 0x46, 0x57, 0x5C))
                al = rng.choice((0, 1, 2, 6, 7, 10, 12, 13, 31, 40))
                log.append(("other", function, al, dos(ax=(function << 8) | al, bx=rng.choice(handles), cx=0)))
            elif operation == "pfstart":                 # while hooked: only the name changes
                machine.cpu.mem_write(STRINGS * 16, archive_name + b"\0")
                log.append(("pfstart again", machine.call(names["pfstart"], [STRINGS, 0]).error))
            else:
                # A successful close leaves AX undefined, in DOS and master.lib.
                got = dos(ax=0x3E00, bx=rng.choice(handles))
                log.append(("close", got if got[2] else (None, *got[1:])))
        log.append(("pfend", machine.call(names["pfend"], []).error, _vector(machine, 0x21)))
        log.append(("probe", [machine.call(names["allocbyte"], [size]).ax for size in (16, 1000, 9000, 40000, 16)]))
        result = Result(ports=list(machine.ports))
        result.state["log"] = repr(log).encode()
        return result


_pf_test("pf_archive", "op", "op_end", {"pfstart": 0x2FE2, "pfend": 0x309E, "assign_dos": 0x26E2,
                                        "allocbyte": 0x2752}, (0x5BE, 0x2000))
_pf_test("pf_archive_main", "main", "main", {"pfstart": 0x3284, "pfend": 0x3340, "assign_dos": 0x2508,
                                             "allocbyte": 0x2578}, (0x3DC, 0x1000))
_pf_test("pf_archive_maine", "maine", "op_end", {"pfstart": 0x2916, "pfend": 0x29D2, "assign_dos": 0x22E0,
                                                 "allocbyte": 0x2350}, (0x16A, 0x1000))


def _efs_text(rng: random.Random) -> bytes:
    """Synthetic EFS data for the parser's corner cases: comments, digits in
    and right after them, FFh inside the file, long and unterminated sounds,
    numbers past 16 bits."""
    parts = []
    for _ in range(rng.randrange(0, 20)):
        kind = rng.randrange(0, 9)
        if kind == 0:
            parts.append(b"; comment 12 " + bytes([rng.randrange(32, 127)]) + b"\r\n")
        elif kind == 1:
            parts.append(b"0,")
        elif kind == 2:
            parts.append(b"\xff")
        elif kind == 3:
            parts.append(b"".join(b"%d," % rng.randrange(1, 3000) for _ in range(rng.choice((255, 256, 257, 300)))))
        elif kind == 4:
            parts.append(b"%d;x 7\n" % rng.randrange(1, 70000))
        elif kind == 5:
            parts.append(b"%d" % rng.randrange(0, 100))
        else:
            parts.append(b"".join(b"%d " % rng.randrange(20, 5000) for _ in range(rng.randrange(1, 20))) + b"0\r\n")
    return b"".join(parts)


def _bgm_test(name: str, artifact: str, code: dict):
    @test(name=name, artifact=artifact, original_code=code, original_data={},
          product_names={"init": "BGM_INIT", "finish": "BGM_FINISH", "read": "BGM_READ_SDATA",
                         "sound": "BGM_SOUND", "assign_dos": "MEM_ASSIGN_DOS", "allocbyte": "HMEM_ALLOCBYTE"},
          trials=40,
          note="bgm_init(), miko.efs and synthetic EFS data read once or twice, effects started "
               "between firings of the installed timer handler, bgm_finish(). Results, port I/O, "
               "DOS calls, the restored timer vector and the heap layout are compared.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        machine.host_files["miko.efs"] = game_files()["miko.efs"]
        machine.host_files["test.efs"] = _efs_text(rng)
        machine.cpu.mem_write(0x501, bytes([rng.choice((0, 0x80)) | rng.getrandbits(7)]))
        machine.cpu.mem_write(STUB * 16, b"\xCB\xCF")
        machine.cpu.mem_write(0x08 * 4, (1).to_bytes(2, "little") + STUB.to_bytes(2, "little"))
        stream_ports(machine, rng.getrandbits(16))
        machine.call(names["assign_dos"], [0x2000])
        machine.ports.clear()
        log = [("init", machine.call(names["init"], [rng.choice((2048, 1024, 0, -1, 100))]).ax)]
        for _ in range(rng.choice((1, 1, 2))):
            efs = rng.choice(("miko.efs", "test.efs", "test.efs", "missing.efs"))
            machine.cpu.mem_write(STRINGS * 16, efs.encode() + b"\0")
            log.append(("read", efs, machine.call(names["read"], [STRINGS, 0]).ax))
        timer = _vector(machine, 0x08)
        log.append(("hooked", timer != (STUB, 1)))
        for _ in range(rng.randrange(1, 6)):
            log.append(("sound", machine.call(names["sound"], [rng.choice((1, 2, 5, 16, 0, 17, 40))]).ax))
            for _ in range(rng.randrange(0, 120)):
                error = machine.call(timer, [0x0202]).error
                if error:
                    log.append(("tick", error))
        log.append(("finish", machine.call(names["finish"], []).error, _vector(machine, 0x08)))
        log.append(("probe", [machine.call(names["allocbyte"], [size]).ax for size in (16, 1000, 9000, 16)]))
        # The original bgm_init() starts with master.lib's get_machine(), which
        # only queries the machine (INT 10h 0Fh, DOS 33h, INT 2Fh 1600h).
        result = Result(ports=[event for event in machine.ports
                               if event[:2] not in (("int", 0x10), ("int", 0x2F)) and event[:3] != ("int", 0x21, 0x33)])
        result.state["log"] = repr(log).encode()
        return result


_bgm_test("bgm_beep", "op", {"init": 0x3B6E, "finish": 0x3D12, "read": 0x3632, "sound": 0x3A64,
                             "assign_dos": 0x26E2, "allocbyte": 0x2752})
_bgm_test("bgm_beep_main", "main", {"init": 0x3DB4, "finish": 0x3F58, "read": 0x3878, "sound": 0x3CAA,
                                    "assign_dos": 0x2508, "allocbyte": 0x2578})
_bgm_test("bgm_beep_maine", "maine", {"init": 0x33D0, "finish": 0x3574, "read": 0x2E94, "sound": 0x32C6,
                                      "assign_dos": 0x22E0, "allocbyte": 0x2350})


def _cdg_test(name: str, artifact: str, code: dict, slots: int, heap: dict):
    @test(name=name, artifact=artifact, original_code={**code, **heap}, original_data={"slots": slots},
          product_names={"load_single": "CDG_LOAD_SINGLE", "load_all": "CDG_LOAD_ALL",
                         "assign_dos": "MEM_ASSIGN_DOS", "allocbyte": "HMEM_ALLOCBYTE", "slots": "_cdg_slots"},
          trials=30, note="Real CDG files loaded whole or one image at a time into random slots, "
                          "including occupied ones; slot headers, loaded planes and the heap are compared.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        files = _load_files(machine, ".cdg")
        machine.call(names["assign_dos"], [0x2000])
        log = []
        for _ in range(rng.randrange(1, 5)):
            name = rng.choice(files)
            machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
            slot = rng.choice((0, 1, 5, 10, 32))
            count = game_files()[name][10]
            if rng.random() < 0.5:
                log.append(("all", name, slot, machine.call(names["load_all"], [slot, STRINGS, 0]).error))
            else:
                image = rng.randrange(0, max(count, 1))
                log.append(("single", name, slot, image,
                            machine.call(names["load_single"], [slot, STRINGS, 0, image]).error))
        table = machine.peek(names["slots"], 16 * 64)
        planes = []
        for slot in range(64):
            header = table[16 * slot:16 * slot + 16]
            size = word(header, 0)
            for segment, length in ((word(header, 12), size), (word(header, 14), size * 4)):
                if segment:
                    planes.append(bytes(machine.cpu.mem_read(segment * 16, length)))
        log.append(("probe", [machine.call(names["allocbyte"], [size]).ax for size in (16, 1000, 9000, 16)]))
        result = Result().hardware_only()
        result.state["log"] = repr(log).encode()
        result.state["slots"] = table
        result.state["planes"] = b"".join(planes)
        return result


_cdg_test("cdg_load", "op", {"load_single": (0x0DA1, 0x0B70), "load_all": (0x0DA1, 0x0C2E)}, 0x2716,
          {"assign_dos": 0x26E2, "allocbyte": 0x2752})
_cdg_test("cdg_load_maine", "maine", {"load_single": (0x0CC7, 0x0B0E), "load_all": (0x0CC7, 0x0BCC)}, 0x1B46,
          {"assign_dos": 0x22E0, "allocbyte": 0x2350})


def _super_put_test(name: str, artifact: str, entry: int, put: int):
    @test(name=name, artifact=artifact, original_code={"super_entry": entry, "super_put": put}, original_data={},
          product_names={"super_entry": "SUPER_ENTRY_BFNT", "super_put": "SUPER_PUT"}, trials=150,
          note="Real BFT patterns at positions across every screen edge; VRAM is compared.")
    def trial(machine: Machine, names: dict, rng: random.Random) -> Result:
        name = rng.choice([n for n in _load_files(machine, ".bft") if not n.startswith("gameft")])
        machine.cpu.mem_write(STRINGS * 16, name.encode() + b"\0")
        loaded = machine.call(names["super_entry"], [STRINGS, 0]).ax
        if not 0 < loaded < 0x8000:
            raise RuntimeError(f"{name} did not load: {loaded}")
        machine.ports.clear()
        result = machine.call(names["super_put"], [_coordinate(rng, 640), _coordinate(rng, 400),
                                                   rng.randrange(0, loaded)]).void()
        result.ports = []          # the product writes the planes directly
        result.state["load"] = repr((name, loaded)).encode()
        return result


_super_put_test("super_put_op", "op", 0x2A86, 0x2D5A)
_super_put_test("super_put_maine", "maine", 0x2684, 0x275E)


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

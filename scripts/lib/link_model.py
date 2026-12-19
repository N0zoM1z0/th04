"""Check linked DOS images against the symbolic references of their OMF inputs.

The model places every segment of every linked object and library member on
its TLINK MAP contribution. Each FIXUPP entry then has one correct value for
that layout, computed from the symbol and addend instead of from another
linked image. Fields without a fixup are the only ones that can hold a
literal address, and `screen_literals()` lists those.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict, deque
from typing import NamedTuple

from .omf_link import FAR16, OFFSET16, WIDTH, Fixup, Module

INITIALIZED = {"CODE", "DATA", "CONST", "INITDATA", "EXITDATA", "FAR_DATA"}
NEAR_FORMS = (b"\x90\x0e\xe8", b"\x90\x90\xe9")
# Table bases that an index register brings back into the table. master.lib's
# _bgm_play() reads note_dat[BX - 'A' * 2] with BX = note * 2, so the field
# names note_dat - 130 although every access lands inside note_dat.
INDEXED_TABLE_BASES = {("note_dat", -130)}


class Contribution(NamedTuple):
    frame: int
    offset: int
    size: int
    kind: str
    name: str
    group: str
    module: str
    acbp: int

    @property
    def start(self) -> int:
        return self.frame * 16 + self.offset


class Target(NamedTuple):
    frame: int | None               # paragraph the field is relative to
    address: int                    # load address including the addend
    base: int                       # load address of the symbol or segment
    key: tuple[int, int] | None     # contribution holding the symbol
    symbol: str | None


def word(image: bytes, at: int) -> int:
    return int.from_bytes(image[at:at + 2], "little")


class LinkModel:
    def __init__(self, rows: list[Contribution], objects: dict[str, Module], library: dict[str, Module]):
        """`objects` is in link order; `library` members are taken as the MAP lists them."""
        queues = defaultdict(deque)
        for row in rows:
            queues[row.kind, row.name, row.module.lower()].append(row)
        linked = {module.name.lower() for module in objects.values()}
        self.modules = list(objects.values())
        self.origins = list(objects)
        self.product = len(objects)
        for name in dict.fromkeys(row.module.lower() for row in rows):
            if name not in linked:
                if name not in library:
                    raise ValueError(f"MAP module without an OMF input: {name}")
                self.modules.append(library[name])
                self.origins.append(name)
        self.place: dict[tuple[int, int], Contribution] = {}
        for number, module in enumerate(self.modules):
            for index, segment in enumerate(module.segments, 1):
                queue = queues[segment.kind, segment.name, module.name.lower()]
                if not queue and not segment.size:
                    continue
                if not queue or queue[0].size != segment.size:
                    raise ValueError(f"{module.name}: {segment.name} does not match the MAP")
                self.place[number, index] = queue.popleft()
        if any(queues.values()):
            raise ValueError("MAP contributions without a SEGDEF")

        # Frames named by a fixup: the first paragraph of the combined
        # segment, or of the lowest segment in the group.
        self.segment_frame: dict[tuple[str, str], int] = {}
        for row in rows:
            key = row.kind, row.name
            self.segment_frame[key] = min(self.segment_frame.get(key, 0xFFFF), row.start >> 4)
        self.group_frame: dict[str, int] = {}
        self.group_of: dict[tuple[str, str], str] = {}
        self.definitions: dict[str, tuple[int, int, int]] = {}
        self.aliases: dict[str, str] = {}
        self.symbols = defaultdict(list)
        for number, module in enumerate(self.modules):
            for name, members in module.groups:
                for member in members:
                    key = module.segments[member - 1].kind, module.segments[member - 1].name
                    self.group_of[key] = name
                    self.group_frame[name] = min(self.group_frame.get(name, 0xFFFF), self.segment_frame[key])
            for name, (_, segment, offset) in module.publics.items():
                if self.definitions.setdefault(name, (number, segment, offset)) == (number, segment, offset):
                    self.symbols[number, segment].append((offset, name))
            self.aliases.update(module.aliases)
        for values in self.symbols.values():
            values.sort()
        self.extents = sorted((row.start, row.start + row.size, key) for key, row in self.place.items() if row.size)
        self.covered = defaultdict(set)
        for number, module in enumerate(self.modules):
            for fixup in module.fixups:
                self.covered[number, fixup.segment].update(
                    range(fixup.offset, fixup.offset + WIDTH[fixup.location]))

    def identity(self, key: tuple[int, int]) -> tuple[str, int]:
        """Layout-independent name of a contribution."""
        return self.origins[key[0]], key[1]

    def owner_at(self, address: int) -> tuple[int, int] | None:
        index = bisect_right(self.extents, (address, 1 << 30)) - 1
        return self.extents[index][2] if index >= 0 and address < self.extents[index][1] else None

    def segment_paragraph(self, number: int, index: int) -> int:
        segment = self.modules[number].segments[index - 1]
        return self.segment_frame[segment.kind, segment.name]

    def frame_of(self, number: int, index: int) -> int:
        """The frame TLINK gives a segment, its group's if it has one.

        TLINK also extends a group over segments placed between its members,
        such as MAINE's SHARED, so this comes from the MAP and not from GRPDEF.
        """
        return self.place[number, index].frame

    def resolve(self, number: int, fixup: Fixup) -> Target:
        module = self.modules[number]
        method, index = fixup.target
        symbol = key = None
        if method == 2:
            symbol = module.externs[index - 1]
            while symbol not in self.definitions and symbol in self.aliases:
                symbol = self.aliases[symbol]
            if symbol not in self.definitions:
                raise ValueError(f"{module.name}: unresolved {symbol}")
            owner, segment, offset = self.definitions[symbol]
            if not segment:
                return Target(None, offset + fixup.addend, offset, None, symbol)
            key = owner, segment
            base, own = self.place[key].start + offset, self.frame_of(owner, segment)
        elif method == 0:
            key = number, index
            # TLINK does not apply the group to a target named by its segment.
            base, own = self.place[key].start, self.segment_paragraph(number, index)
        else:
            symbol = module.groups[index - 1][0]
            own = self.group_frame[symbol]
            base = own * 16
        method, index = fixup.frame
        if method == 0:
            frame = self.segment_paragraph(number, index)
        elif method == 1:
            frame = self.group_frame[module.groups[index - 1][0]]
        elif method == 4:
            frame = self.segment_paragraph(number, fixup.segment)
        elif method == 5:
            frame = own
        else:
            raise ValueError(f"{module.name}: unsupported frame method {method}")
        addend = fixup.addend
        if addend >= 0x8000 and (key is None or base + addend > self.place[key].start + self.place[key].size):
            addend -= 0x10000
        return Target(frame, base + addend, base, key, symbol)


def check_fixups(model: LinkModel, image: bytes, relocations: list[int]) -> dict:
    """Compare every fixed-up field with the address of its symbolic target."""
    counts = Counter()
    problems, beyond = [], defaultdict(list)
    expected_relocations = []
    far_frames, near_frames = defaultdict(set), defaultdict(set)
    for number, module in enumerate(model.modules):
        owner = "product" if number < model.product else "runtime"
        segment_fields = {(fixup.segment, fixup.offset) for fixup in module.fixups if fixup.location == 2}
        for fixup in module.fixups:
            row = model.place[number, fixup.segment]
            site = row.start + fixup.offset
            target = model.resolve(number, fixup)
            key = target.key
            where = f"{module.name}:{row.name}+{fixup.offset:04X}"
            value = word(image, site)
            if fixup.self_relative:
                form, ok = "near transfer", value == (target.address - site - 2) & 0xFFFF
            elif fixup.location == FAR16 and image[site - 1:site + 2] in NEAR_FORMS:
                # TLINK rewrites far transfers inside one frame as
                # NOP; PUSH CS; CALL NEAR or NOP; NOP; JMP NEAR.
                form = "far transfer made near"
                ok = word(image, site + 2) == (target.address - site - 4) & 0xFFFF
            elif fixup.location == FAR16:
                form = "far pointer"
                ok = (value == (target.address - target.frame * 16) & 0xFFFF
                      and word(image, site + 2) == target.frame)
                expected_relocations.append(site + 2)
            elif fixup.location == 2:
                form, ok = "segment", value == target.frame
                expected_relocations.append(site)
            elif fixup.location in OFFSET16:
                form = "offset"
                ok = value == (target.address - (target.frame or 0) * 16) & 0xFFFF
            else:
                raise ValueError(f"{where}: unsupported fixup location {fixup.location}")
            kind = model.place[key].kind if key else "absolute" if target.frame is None else "group"
            counts[owner, row.kind, kind, form] += 1
            if not ok:
                problems.append(f"{where}: {form} to {target.symbol or kind} has the wrong value")
            if not key or form == "segment":
                continue
            if kind == "CODE" and not fixup.self_relative:
                # `dw offset label, seg label` is a far pointer in two fixups.
                near = form == "offset" and (fixup.segment, fixup.offset + 2) not in segment_fields
                (near_frames if near else far_frames)[key].add(
                    row.frame if form == "far transfer made near" else target.frame)
            holder = model.place[key]
            if (target.symbol, target.address - target.base) in INDEXED_TABLE_BASES:
                beyond[holder.module, target.symbol, target.address - target.base, None].append(where)
            elif not holder.start <= target.address <= holder.start + holder.size:
                problems.append(f"{where}: {target.symbol or kind}{target.address - target.base:+d} leaves {holder.module}")
            elif target.symbol and target.address != target.base:
                names = model.symbols[key]
                offset, landed = target.base - holder.start, target.address - holder.start
                end = next((value for value, _ in names if value > offset), holder.size)
                if not offset <= landed < end:
                    inside = [name for value, name in names if value <= landed]
                    beyond[holder.module, target.symbol, target.address - target.base,
                           inside[-1] if inside else None].append(where)
    frames = []
    for key, near in near_frames.items():
        # The CS a far caller loads must be the frame the near offsets assume.
        holder = model.place[key]
        if far_frames[key] and near != far_frames[key]:
            problems.append(f"{holder.module}: near and far references assume different CS frames")
        elif not far_frames[key] and near != {holder.frame}:
            frames.append(f"{holder.module}:{holder.name} has no far caller, but its near offsets are "
                          "relative to a frame other than the MAP's")
    if sorted(expected_relocations) != sorted(relocations):
        problems.append("MZ relocations differ from the segment fixups")
    return {"counts": counts, "problems": problems, "beyond_symbol": beyond, "uncalled_frames": frames}


def decode(model: LinkModel, image: bytes, key: tuple[int, int]):
    """Decode one CODE contribution, restarting at symbols and referenced labels.

    Yields blocks of instructions. A block ends where an opcode byte is a
    linker-fixed word, which happens only in jump tables and inline data.
    """
    from capstone import CS_ARCH_X86, CS_MODE_16, Cs

    if not hasattr(model, "_entries"):
        entries = defaultdict(set)
        for number, module in enumerate(model.modules):
            for fixup in module.fixups:
                target = model.resolve(number, fixup)
                if target.key and fixup.location != 2:
                    entries[target.key].add(target.address - model.place[target.key].start)
        for owner, names in model.symbols.items():
            entries[owner].update(offset for offset, _ in names)
        model._entries = entries
    decoder = Cs(CS_ARCH_X86, CS_MODE_16)
    decoder.detail = True
    decoder.skipdata = True
    row, covered = model.place[key], model.covered[key]
    body = image[row.start:row.start + row.size]
    cuts = sorted(at for at in model._entries[key] if 0 < at < row.size)
    begin = 0
    while begin < row.size:
        block, restart = [], None
        for instruction in decoder.disasm(body[begin:], begin):
            at = instruction.address
            end = at + instruction.size
            if at in covered:
                break
            inside = bisect_right(cuts, at)
            if inside < len(cuts) and cuts[inside] < end:
                # A label inside an immediate is a self-modified field. Any
                # other overlap means inline data was decoded out of step.
                if not (instruction.id and instruction.imm_size and cuts[inside] >= at + instruction.imm_offset):
                    restart = cuts[inside]
                    break
            block.append(instruction)
            if end in model._entries[key]:
                restart = end
                break
        yield block
        if restart is None:
            after = bisect_right(cuts, block[-1].address if block else begin)
            restart = cuts[after] if after < len(cuts) else row.size
        begin = restart


def screen_literals(model: LinkModel, image: bytes) -> dict[str, list]:
    """List fields without a fixup that could hold a literal address.

    Displacements are reported whatever their value. Immediates and data
    words are reported when they equal the DGROUP offset of a symbol.
    """
    from capstone import CS_GRP_BRANCH_RELATIVE
    from capstone.x86_const import X86_OP_MEM, X86_REG_BP

    base = model.group_frame["DGROUP"] * 16
    names = {}
    for key, row in model.place.items():
        if row.size and model.group_of.get((row.kind, row.name)) == "DGROUP":
            names.setdefault(row.start - base, f"{row.module}:{row.name}")
            for offset, name in model.symbols[key]:
                names[row.start + offset - base] = name
    result = {"displacements": [], "immediates": [], "data_words": []}
    for key, row in model.place.items():
        if not row.size or row.kind not in INITIALIZED:
            continue
        covered = model.covered[key]
        common = {"owner": "product" if key[0] < model.product else "runtime", "module": row.module}
        if row.kind != "CODE":
            for at in range(row.size - 1):
                value = word(image, row.start + at)
                if at not in covered and at + 1 not in covered and value >= 0x90 and value in names:
                    result["data_words"].append(common | {"at": at, "value": value, "equals": names[value]})
            continue
        for block in decode(model, image, key):
            for ins in block:
                if not ins.id:
                    continue
                text = {"at": ins.address, "instruction": f"{ins.mnemonic} {ins.op_str}"}
                if ins.disp_size == 2 and ins.address + ins.disp_offset not in covered and any(
                        op.type == X86_OP_MEM and op.mem.base != X86_REG_BP for op in ins.operands):
                    result["displacements"].append(common | text)
                if ins.imm_size in (2, 4) and not ins.group(CS_GRP_BRANCH_RELATIVE):
                    at = ins.address + ins.imm_offset
                    value = word(image, row.start + at)
                    if at not in covered and value >= 0x90 and value in names:
                        result["immediates"].append(common | text | {"value": value, "equals": names[value]})
    return result


def falls_through(model: LinkModel, image: bytes) -> list[str]:
    """Product CODE contributions whose last block can run into the next module."""
    found = []
    for key, row in model.place.items():
        if row.kind != "CODE" or not row.size or key[0] >= model.product:
            continue
        blocks = list(decode(model, image, key))
        last = [ins for ins in blocks[-1] if ins.id]
        while last and last[-1].mnemonic == "nop":
            last.pop()
        end = blocks[-1][-1].address + blocks[-1][-1].size if blocks[-1] else 0
        if end < row.size:
            continue  # ends in a table of linker-fixed words
        if not last or not last[-1].mnemonic.startswith(("ret", "iret", "jmp", "ljmp")):
            found.append(f"{row.module}:{row.name} ends with "
                         + (f"{last[-1].mnemonic} {last[-1].op_str}" if last else "data"))
    return found

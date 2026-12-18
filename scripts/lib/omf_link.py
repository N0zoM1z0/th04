"""Read the link-relevant parts of OMF objects and libraries.

A module is reduced to its segments, publics, externals and FIXUPP entries.
Each fixup keeps its symbolic target and the addend stored in the fixed-up
field, so a linked image can be checked against the source reference instead
of against another linked image.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .omf import OMFError, OMFRecord, parse_omf

# LOCATION field: bytes patched by the linker.
WIDTH = {0: 1, 1: 2, 2: 2, 3: 4, 4: 1, 5: 2, 9: 4, 11: 6, 13: 4}
OFFSET16, FAR16 = {1, 5}, 3


@dataclass(frozen=True)
class Segment:
    name: str
    kind: str
    acbp: int
    size: int


@dataclass(frozen=True)
class Fixup:
    segment: int            # 1-based SEGDEF index holding the field
    offset: int             # field offset in that segment
    location: int           # OMF LOCATION code
    self_relative: bool
    frame: tuple[int, int | None]   # OMF frame method and index
    target: tuple[int, int | None]  # 0 = SEGDEF, 1 = GRPDEF, 2 = EXTDEF
    addend: int             # displacement plus the value stored in the field


@dataclass
class Module:
    name: str
    segments: list[Segment] = field(default_factory=list)
    groups: list[tuple[str, list[int]]] = field(default_factory=list)
    publics: dict[str, tuple[int, int, int]] = field(default_factory=dict)  # group, segment, offset
    externs: list[str] = field(default_factory=list)
    aliases: dict[str, str] = field(default_factory=dict)
    fixups: list[Fixup] = field(default_factory=list)


def _index(data: bytes, at: int) -> tuple[int, int]:
    if data[at] & 0x80:
        return (data[at] & 0x7F) << 8 | data[at + 1], at + 2
    return data[at], at + 1


def _name(data: bytes, at: int) -> tuple[str, int]:
    end = at + 1 + data[at]
    return data[at + 1:end].decode("cp437"), end


def _communal_size(data: bytes, at: int) -> int:
    """Skip one COMDEF length field."""
    return at + {0x81: 3, 0x84: 4, 0x88: 5}.get(data[at], 1)


def read_module(raw: bytes) -> Module:
    return _read(parse_omf(raw))


def _read(records: tuple[OMFRecord, ...] | list[OMFRecord]) -> Module:
    module = Module(_name(records[0].data, 0)[0])
    names = [""]
    threads: dict[tuple[bool, int], tuple[int, int | None]] = {}
    block: tuple[int, int, bytes] | None = None
    for record in records:
        data, at = record.data, 0
        wide = 4 if record.record_type & 1 else 2
        kind = record.name.removesuffix("32")
        if kind in ("LNAMES", "LLNAMES"):
            while at < len(data):
                name, at = _name(data, at)
                names.append(name)
        elif kind == "SEGDEF":
            acbp, at = data[0], 1
            if acbp >> 5 == 0:
                at += 3
            size, at = int.from_bytes(data[at:at + wide], "little"), at + wide
            if acbp & 2 and not size:
                size = 0x10000
            name, at = _index(data, at)
            klass, at = _index(data, at)
            module.segments.append(Segment(names[name], names[klass], acbp, size))
        elif kind == "GRPDEF":
            name, at = _index(data, 0)
            members = []
            while at < len(data):
                if data[at] != 0xFF:
                    raise OMFError(f"{module.name}: unsupported GRPDEF member")
                member, at = _index(data, at + 1)
                members.append(member)
            module.groups.append((names[name], members))
        elif kind in ("PUBDEF", "LPUBDEF"):
            group, at = _index(data, 0)
            segment, at = _index(data, at)
            if not segment:
                at += 2
            while at < len(data):
                name, at = _name(data, at)
                offset, at = int.from_bytes(data[at:at + wide], "little"), at + wide
                _, at = _index(data, at)
                module.publics[name] = group, segment, offset
        elif kind in ("EXTDEF", "LEXTDEF"):
            while at < len(data):
                name, at = _name(data, at)
                _, at = _index(data, at)
                module.externs.append(name)
        elif kind in ("COMDEF", "LCOMDEF"):
            while at < len(data):
                name, at = _name(data, at)
                _, at = _index(data, at)
                far = data[at] == 0x61
                at = _communal_size(data, at + 1)
                if far:
                    at = _communal_size(data, at)
                module.externs.append(name)
        elif kind == "ALIAS":
            while at < len(data):
                alias, at = _name(data, at)
                module.aliases[alias], at = _name(data, at)
        elif kind == "LEDATA":
            segment, at = _index(data, 0)
            block = segment, int.from_bytes(data[at:at + wide], "little"), data[at + wide:]
        elif kind in ("LIDATA", "COMDAT"):
            block = None
        elif kind == "FIXUPP":
            while at < len(data):
                head = data[at]
                if not head & 0x80:
                    method, value = (head >> 2) & 7, None
                    at += 1
                    if method < 3:
                        value, at = _index(data, at)
                    threads[bool(head & 0x40), head & 3] = method, value
                    continue
                if block is None:
                    raise OMFError(f"{module.name}: FIXUPP without a preceding LEDATA")
                locat, fixdat, at = head << 8 | data[at + 1], data[at + 2], at + 3
                value = None
                if fixdat & 0x80:
                    frame = threads[True, (fixdat >> 4) & 3]
                else:
                    method = (fixdat >> 4) & 7
                    if method < 3:
                        value, at = _index(data, at)
                    frame = method, value
                if fixdat & 8:
                    method, value = threads[False, fixdat & 3]
                else:
                    method = fixdat & 3
                    value, at = _index(data, at)
                displacement = 0
                if not fixdat & 4:
                    displacement, at = int.from_bytes(data[at:at + wide], "little"), at + wide
                segment, base, payload = block
                where, location = locat & 0x3FF, (locat >> 10) & 0xF
                if location not in WIDTH or where + WIDTH[location] > len(payload):
                    raise OMFError(f"{module.name}: bad fixup location")
                stored = 0 if location == 2 else int.from_bytes(
                    payload[where:where + min(WIDTH[location], 2)], "little")
                module.fixups.append(Fixup(segment, base + where, location, not locat & 0x4000,
                                           frame, (method & 3, value), displacement + stored))
    return module


def read_library(raw: bytes) -> dict[str, Module]:
    """Read every module of an OMF library, keyed by lower-case module name."""
    if raw[0] != 0xF0:
        raise OMFError("not an OMF library")
    page = int.from_bytes(raw[1:3], "little") + 3
    modules, at = {}, page
    while raw[at] == 0x80:
        records = []
        while not records or records[-1].record_type not in (0x8A, 0x8B):
            end = at + 3 + int.from_bytes(raw[at + 1:at + 3], "little")
            # TLIB inserts LIBMOD comments without fixing their checksum.
            if raw[at] != 0x88 and sum(raw[at:end]) & 0xFF:
                raise OMFError(f"library record checksum failed at {at:#x}")
            records.append(OMFRecord(at, raw[at], end - at - 3, raw[at + 3:end - 1], raw[end - 1]))
            at = end
        module = _read(records)
        # The MAP lists library members by their LIBMOD name.
        module.name = next((_name(record.data, 2)[0] for record in records
                            if record.record_type == 0x88 and record.data[1] == 0xA3), module.name)
        modules[module.name.lower()] = module
        at = -(-at // page) * page
    return modules

"""Choose the objects of a DOS product link.

The original programs took master.lib from a library, so TLINK linked only the
members something referenced. The product's master.lib modules are the
assembly of src/shared outside ZUN's own modules; they link the same way.
Everything else links as an ordinary object.
"""
from __future__ import annotations

from pathlib import Path

from .omf_link import read_module

# ZUN's shared assembly: linked into every program that lists it.
ZUN_SHARED_ASM = frozenset({
    "src/shared/formats/cdg_load.asm",
    "src/shared/formats/cdg_put.asm",
    "src/shared/formats/cdg_put_noalpha_8.asm",
    "src/shared/formats/cdg_state.asm",
    "src/shared/hardware/bgimage_state.asm",
    "src/shared/hardware/bgimager.asm",
    "src/shared/hardware/graph_putsa_fx.asm",
    "src/shared/hardware/hflip_lut.asm",
    "src/shared/hardware/hflip_state.asm",
    "src/shared/hardware/input_s.asm",
    "src/shared/hardware/input_state.asm",
    "src/shared/hardware/vram_state.asm",
})


def is_library_member(source: str) -> bool:
    return (source.startswith("src/shared/") and source.endswith(".asm")
            and source not in ZUN_SHARED_ASM)


def library_closure(roots: list[Path], members: list[Path]) -> list[Path]:
    """The members the roots reference, directly or through other members.

    A member links when it publishes a name that a linked object declares
    external and no root defines, as TLINK pulls library members. The result
    keeps the members' order.
    """
    defined: set[str] = set()
    wanted: set[str] = set()
    for path in roots:
        module = read_module(path.read_bytes())
        defined.update(module.publics)
        wanted.update(module.externs)
    owner: dict[str, Path] = {}
    names: dict[Path, tuple[set[str], set[str]]] = {}
    for path in members:
        module = read_module(path.read_bytes())
        names[path] = set(module.publics), set(module.externs)
        for name in module.publics:
            if name in owner:
                raise ValueError(f"{name} is public in both {owner[name]} and {path}")
            owner[name] = path
    chosen: set[Path] = set()
    pending = list(wanted - defined)
    while pending:
        path = owner.get(pending.pop())
        if path is None or path in chosen:
            continue
        chosen.add(path)
        publics, externs = names[path]
        defined.update(publics)
        pending.extend(externs - defined)
    return [path for path in members if path in chosen]

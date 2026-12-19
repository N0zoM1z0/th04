"""Stage a C/C++ source and its quoted-include closure under DOS 8.3 names.

DOS programs such as TC4J's PC-98 IDE see a long host name only as a
truncated alias, so an include like "src/main/playfield/motion.hpp" fails.
`stage()` copies the closure into a new tree in which every path component
fits 8.3 and rewrites each quoted include to the staged path, relative to the
tree root. Code bytes are unchanged; only include strings differ.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

INCLUDE = re.compile(rb'^([ \t]*#[ \t]*include[ \t]*)"([^"]+)"', re.MULTILINE)


def _closure(source: Path, roots: list[Path]) -> dict[Path, list[tuple[bytes, Path]]]:
    """Every reachable file with its (include text, resolved file) pairs."""
    found: dict[Path, list[tuple[bytes, Path]]] = {}
    pending = [source.resolve()]
    while pending:
        path = pending.pop()
        if path in found:
            continue
        edges = []
        for match in INCLUDE.finditer(path.read_bytes()):
            name = match[2].decode("ascii")
            for root in (path.parent, *roots):
                candidate = (root / name).resolve()
                if candidate.is_file():
                    edges.append((match[2], candidate))
                    pending.append(candidate)
                    break
            else:
                raise FileNotFoundError(f"{path}: include {name} not found")
        found[path] = edges
    return found


def _short(component: str, taken: set[str]) -> str:
    stem, dot, extension = component.partition(".")
    extension = extension[:3]
    candidate = stem[:8] + (dot + extension if dot else "")
    number = 1
    while candidate.lower() in taken:
        suffix = str(number)
        candidate = stem[:8 - len(suffix)] + suffix + (dot + extension if dot else "")
        number += 1
    taken.add(candidate.lower())
    return candidate


def stage(source: Path, roots: list[Path], base: Path, destination: Path) -> Path:
    """Copy the closure of `source` below `destination`; return the staged source.

    `base` is the directory that host paths are made relative to before they
    are shortened, normally the repository or build work tree.
    """

    base = base.resolve()
    closure = _closure(source, [root.resolve() for root in roots])
    names: dict[Path, Path] = {}
    taken: dict[Path, set[str]] = {}
    mapped: dict[tuple[Path, str], str] = {}
    for path in sorted(closure):
        parts = path.relative_to(base).parts
        short = Path()
        host = Path()
        for part in parts:
            key = (host, part)
            if key not in mapped:
                mapped[key] = _short(part, taken.setdefault(short, set()))
            short = short / mapped[key]
            host = host / part
        names[path] = short
    for path, edges in closure.items():
        data = path.read_bytes()
        rewrite = {text: names[target].as_posix().encode("ascii") for text, target in edges}
        data = INCLUDE.sub(lambda m: m[1] + b'"' + rewrite[m[2]] + b'"', data)
        target = destination / names[path]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        shutil.copystat(path, target)
    return names[source.resolve()]

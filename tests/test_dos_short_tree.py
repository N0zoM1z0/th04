from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from lib.dos_short_tree import stage


class DosShortTreeTests(unittest.TestCase):
    def _write(self, root: Path, relative: str, text: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="ascii")

    def test_long_names_are_shortened_and_includes_rewritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "tree"
            self._write(root, "src/boss/mugetsu_main033.cpp",
                        '#include "src/playfield/motion.hpp"\n#include <stdio.h>\nint x;\n')
            self._write(root, "src/playfield/motion.hpp", '#include "local_long_name.h"\n')
            self._write(root, "src/playfield/local_long_name.h", "int y;\n")
            out = Path(temporary) / "out"
            staged = stage(root / "src/boss/mugetsu_main033.cpp", [root], root, out)
            files = [path.relative_to(out) for path in out.rglob("*") if path.is_file()]
            for path in files:
                for part in path.parts:
                    stem, _, extension = part.partition(".")
                    self.assertLessEqual(len(stem), 8, path)
                    self.assertLessEqual(len(extension), 3, path)
            text = (out / staged).read_text(encoding="ascii")
            self.assertIn('#include "src/playfiel/motion.hpp"', text)
            self.assertIn("#include <stdio.h>", text)
            self.assertTrue(text.endswith("int x;\n"))
            nested = (out / "src/playfiel/motion.hpp").read_text(encoding="ascii")
            self.assertIn('#include "src/playfiel/local_lo.h"', nested)

    def test_colliding_truncations_get_distinct_names(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "tree"
            self._write(root, "main.cpp", '#include "abcdefgh_one.h"\n#include "abcdefgh_two.h"\n')
            self._write(root, "abcdefgh_one.h", "1\n")
            self._write(root, "abcdefgh_two.h", "2\n")
            out = Path(temporary) / "out"
            stage(root / "main.cpp", [root], root, out)
            self.assertEqual(len({path.name.lower() for path in out.iterdir()}), 3)

    def test_missing_include_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "tree"
            self._write(root, "main.cpp", '#include "absent.h"\n')
            with self.assertRaises(FileNotFoundError):
                stage(root / "main.cpp", [root], root, Path(temporary) / "out")


if __name__ == "__main__":
    unittest.main()

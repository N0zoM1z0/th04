from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import decoded_function_acceptance as acceptance


class DecodedAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.entries = acceptance.rows(acceptance.LEDGER, acceptance.HEADER)
        cls.boundaries = acceptance.rows(ROOT / "config/th04_function_boundaries.csv")
        cls.units = acceptance.rows(ROOT / "config/units.csv")
        cls.evidence = acceptance.rows(ROOT / "config/evidence.csv")

    def check(self, entries: list[dict[str, str]]) -> None:
        acceptance.validate(entries, self.boundaries, self.units, self.evidence)

    def test_current_three_artifact_ledger(self) -> None:
        self.check(self.entries)
        self.assertEqual({row["artifact"] for row in self.entries}, acceptance.ARTIFACTS)

    def test_rejects_cross_artifact_credit(self) -> None:
        entries = deepcopy(self.entries)
        entries[0]["artifact"] = "th04-maine"
        with self.assertRaisesRegex(ValueError, "artifact identity mismatch"):
            self.check(entries)

    def test_rejects_unreviewed_or_widened_boundary(self) -> None:
        entries = deepcopy(self.entries)
        entries[0]["size"] = "0x69"
        with self.assertRaisesRegex(ValueError, "physical decoded ownership mismatch"):
            self.check(entries)

    def test_rejects_duplicate_or_missing_exact(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate or unknown"):
            self.check([*self.entries, deepcopy(self.entries[0])])
        with self.assertRaisesRegex(ValueError, "missing decoded-exact"):
            self.check(self.entries[1:])

    def test_rejects_missing_function_scoped_raw_evidence(self) -> None:
        entries = deepcopy(self.entries)
        entries[0]["raw_evidence_id"] = "ev-th04-op-bgimage-raw-v489"
        with self.assertRaisesRegex(ValueError, "function-scoped raw evidence"):
            self.check(entries)

    def test_rejects_source_other_than_the_boundary(self) -> None:
        entries = deepcopy(self.entries)
        entries[0]["source"] = "src/zun/config/cfg_init.cpp"
        with self.assertRaisesRegex(ValueError, "mismatched maintained source"):
            self.check(entries)

    def test_rejects_false_equal_raw_hash_evidence(self) -> None:
        evidence = deepcopy(self.evidence)
        raw_id = self.entries[0]["raw_evidence_id"]
        next(row for row in evidence if row["id"] == raw_id)["output_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "function-scoped raw evidence"):
            acceptance.validate(self.entries, self.boundaries, self.units, evidence)

    def test_rejects_malformed_producer_receipt_digest(self) -> None:
        evidence = deepcopy(self.evidence)
        next(row for row in evidence if row["id"] == "ev-th04-op-vram-aggregate-v509")[
            "output_sha256"
        ] = "0" * 62
        with self.assertRaisesRegex(ValueError, "producer-scoped exact evidence"):
            acceptance.validate(self.entries, self.boundaries, self.units, evidence)


if __name__ == "__main__":
    unittest.main()

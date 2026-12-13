"""P1 regression test for the 12 December review: a rollback index keeps receiving changes.

Documentation contract only: the skill ships no runnable reindex controller.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "references" / "04-zero-downtime-alias-reindexing-and-benchmarks.md"


class RollbackIndexFreshnessContractTests(unittest.TestCase):
    def test_reference_keeps_rollback_target_fresh_and_fenced(self) -> None:
        text = re.sub(r"\s+", " ", REFERENCE.read_text(encoding="utf-8"))
        for rule in ("Swap the read alias atomically only after catching up to a fenced commit watermark",
                     "Continue versioned dual indexing or replay through the rollback window for edits, tombstones and ACL changes",
                     "Block reversal until the old target passes the same freshness",
                     "shadow-synced through the current commit fence"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()

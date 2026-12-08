"""Fast unit tests for owner_model and shadow_input; the slow accuracy checks live in evals/test_owner_model.py."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import owner_model  # noqa: E402
import shadow_input  # noqa: E402

MODEL = {"skills": ["shadow-cache", "shadow-db", "shadow-email"],
         "features": {"redis": "0:9", "query": "1:9,0:1", "index": "1:4", "spam": "2:9", "slow": "0:2,1:2"}}


class OwnerModelUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "model.json"
        self.path.write_text(json.dumps(MODEL), encoding="utf-8")
        owner_model.load_model.cache_clear()
        self.addCleanup(owner_model.load_model.cache_clear)

    def test_features(self) -> None:
        found = owner_model.features("Slow Redis-cache keys")
        self.assertTrue({"slow", "redis", "cache", "keys", "slow_redis", "redis_cache", "cache_keys"} <= found)
        self.assertNotIn("is", owner_model.features("is it"))
        self.assertIn("#datab", owner_model.features("database"))
        self.assertNotIn("#cache", owner_model.features("cache"))

    def test_load_and_totals(self) -> None:
        skills, totals, counts = owner_model.load_model(self.path)
        self.assertEqual(skills, MODEL["skills"])
        self.assertEqual(totals, [12, 15, 9])
        self.assertEqual(counts["query"], {1: 9, 0: 1})

    def test_rank_orders_by_evidence_and_breaks_ties_by_name(self) -> None:
        self.assertEqual([skill for skill, _ in owner_model.rank("redis", self.path)][0], "shadow-cache")
        self.assertEqual([skill for skill, _ in owner_model.rank("query index", self.path)][0], "shadow-db")
        self.assertEqual([skill for skill, _ in owner_model.rank("spam", self.path)][0], "shadow-email")
        neutral = owner_model.rank("nothing known here", self.path)
        self.assertEqual([skill for skill, _ in neutral], sorted(MODEL["skills"]))
        self.assertTrue(all(score == 0 for _, score in neutral))
        scores = dict(owner_model.rank("redis", self.path))
        self.assertGreater(scores["shadow-cache"], 0)
        self.assertLess(scores["shadow-email"], scores["shadow-cache"])

    def test_more_evidence_scores_higher(self) -> None:
        one = dict(owner_model.rank("query", self.path))["shadow-db"]
        two = dict(owner_model.rank("query index", self.path))["shadow-db"]
        self.assertGreater(two, one)

    def test_choose_applies_exclusions_bonuses_and_threshold(self) -> None:
        ranked = [("a", 5.0), ("b", 4.0), ("c", 1.0)]
        with mock.patch.object(owner_model, "rank", return_value=ranked):
            self.assertIsNone(owner_model.choose("x", [], set(), None))
            self.assertEqual(owner_model.choose("x", ["a"], set(), None), "a")
            self.assertEqual(owner_model.choose("x", ["b"], set(), None), "b")
            self.assertEqual(owner_model.choose("x", ["a", "b"], set(), None), "a")
            self.assertEqual(owner_model.choose("x", ["a", "b"], {"a"}, None), "b")
            self.assertIsNone(owner_model.choose("x", ["a", "b"], {"a", "b"}, None, minimum=5.0))
            self.assertEqual(owner_model.choose("x", [], set(), "c"), "a" if 5.0 >= owner_model.MINIMUM_SCORE else None)
            self.assertEqual(owner_model.choose("x", [], set(), "c", current_is_rule=True), "c")
            self.assertEqual(owner_model.choose("x", [], set(), None, minimum=5.0), "a")
            self.assertIsNone(owner_model.choose("x", [], set(), None, minimum=5.01))
        with mock.patch.object(owner_model, "rank", return_value=[("b", 7.0), ("a", 7.0)]):
            self.assertEqual(owner_model.choose("x", [], set(), None), "a")
        with mock.patch.object(owner_model, "rank", return_value=[]):
            self.assertIsNone(owner_model.choose("x", ["a"], set(), "a", minimum=-100))

    def test_bonus_sizes(self) -> None:
        self.assertEqual((owner_model.RETRIEVAL_BONUS, owner_model.RULE_BONUS, owner_model.SHORTLIST_BONUS), (3.0, 8.0, 3.0))
        self.assertEqual((owner_model.MINIMUM_SCORE, owner_model.UI_BUILD_MINIMUM_SCORE), (6.0, 11.0))

    def test_damaged_models_are_ignored(self) -> None:
        for text in ("", "[]", "{}", json.dumps({"skills": [], "features": {"a": "0:1"}}), json.dumps({"skills": ["a"], "features": {}}),
                     json.dumps({"skills": ["a"], "features": {"x": "a:1"}}), json.dumps({"skills": ["a"], "features": {"x": "0"}})):
            self.path.write_text(text, encoding="utf-8")
            owner_model.load_model.cache_clear()
            with self.subTest(text=text):
                self.assertIsNone(owner_model.load_model(self.path))
                self.assertEqual(owner_model.rank("redis", self.path), [])
        self.assertIsNone(owner_model.load_model(self.path.with_name("absent.json")))


class ShadowInputTests(unittest.TestCase):
    def test_strict_bool(self) -> None:
        self.assertIs(shadow_input.strict_bool(True, "f"), True)
        self.assertIs(shadow_input.strict_bool(False, "f"), False)
        for value in (1, 0, "true", None, []):
            with self.assertRaises(shadow_input.InvalidInput):
                shadow_input.strict_bool(value, "f")

    def test_cli_wrapper(self) -> None:
        import contextlib
        import io

        def bad() -> int:
            raise shadow_input.InvalidInput("nope")

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(shadow_input.run_checked_cli(bad), 2)
        self.assertEqual(json.loads(output.getvalue()), {"status": "INVALID_INPUT", "passed": False, "errors": ["nope"]})
        self.assertEqual(shadow_input.run_checked_cli(lambda: 7), 7)


if __name__ == "__main__":
    unittest.main()

"""Contracts for the example-based owner model: fresh, bounded, optional, and never above the safety rules."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "shadow-monarch" / "scripts"), str(ROOT / "evals")]
import build_owner_model  # noqa: E402
import owner_model  # noqa: E402
import skill_router  # noqa: E402


def decision(prompt: str, **options: object) -> dict:
    return skill_router.route_prompt(prompt, **options)["routing_decision"]


class OwnerModelTests(unittest.TestCase):
    def test_committed_model_is_fresh_and_score_only_sets_are_not_training_data(self) -> None:
        self.assertEqual(owner_model.MODEL_PATH.read_text(encoding="utf-8"), build_owner_model.build())
        for name in ("holdout-a", "holdout-b", "blind-m", "development", "confusion", "sealed", "reviewer"):
            self.assertFalse(any(name in fixture for fixture in build_owner_model.TRAINING))

    def test_accuracy_does_not_fall_below_the_recorded_level(self) -> None:
        for name, floor in (("holdout-a", 209), ("holdout-b", 207), ("blind-m", 461)):
            cases = json.loads((ROOT / "evals" / "fixtures" / f"wave2-trigger-{name}.json").read_text(encoding="utf-8"))
            correct = sum(decision(case["prompt"])["primary_skill"] == case["expected_primary"] for case in cases)
            self.assertGreaterEqual(correct, floor, name)

    def test_small_talk_and_unknown_text_get_no_specialist(self) -> None:
        for prompt in ("Hi there", "Terima kasih banyak", "What is the capital of Australia?", "Resep nasi goreng sederhana",
                       "Write a haiku about autumn", "zzzz qqqq", "", "Berapa umur bumi"):
            with self.subTest(prompt=prompt):
                self.assertNotEqual(decision(prompt)["primary_source"], "examples")

    def test_explicit_mentions_and_exclusions_win(self) -> None:
        self.assertEqual(decision("/shadow-doc our OTP mails land in spam")["primary_skill"], "shadow-doc")
        with mock.patch.object(owner_model, "rank", return_value=[("shadow-perf", 99.0), ("shadow-cache", 98.0)]):
            self.assertEqual(owner_model.choose("x", [], {"shadow-perf"}, None), "shadow-cache")
            self.assertIsNone(owner_model.choose("x", [], {"shadow-perf", "shadow-cache"}, None))
        denied = decision("Percepat endpoint laporan tapi jangan pakai k6 atau load test")
        self.assertNotEqual(denied["primary_skill"], "shadow-perf")

    def test_review_outage_and_roblox_paths_are_untouched(self) -> None:
        with mock.patch.object(skill_router, "choose_owner", side_effect=AssertionError("must not be consulted")):
            for prompt in ("Review this PR, read-only", "Production is down, login returns 500 for all customers right now",
                           "Fix my Luau script, the RemoteEvent fires twice", "Typo-only README edit: fix spelling"):
                decision(prompt)

    def test_selection_by_the_model_still_wins(self) -> None:
        chosen = decision("Our OTP mails land in spam", selected_owner="shadow-integrate")
        self.assertEqual((chosen["primary_skill"], chosen["primary_source"]), ("shadow-integrate", "model_selected"))

    def test_bonuses_and_threshold(self) -> None:
        with mock.patch.object(owner_model, "rank", return_value=[("a", 6.0), ("b", 5.0)]):
            self.assertEqual(owner_model.choose("x", [], set(), None), "a")
            self.assertEqual(owner_model.choose("x", ["b"], set(), None), "b")
            self.assertEqual(owner_model.choose("x", [], set(), "b"), "b")
            self.assertIsNone(owner_model.choose("x", [], set(), None, minimum=6.1))
        with mock.patch.object(owner_model, "rank", return_value=[("a", 12.0), ("b", 5.0)]):
            self.assertEqual(owner_model.choose("x", [], set(), "b"), "a")
            self.assertEqual(owner_model.choose("x", [], set(), "b", current_is_rule=True), "b")

    def test_missing_or_damaged_model_falls_back(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "m.json"
            self.assertEqual(owner_model.rank("x", path), [])
            for number, text in enumerate(("", "[]", "{}", '{"skills":[],"features":{}}', '{"skills":["a"],"features":{"x":"9:1"}}', '{"skills":["a"],"features":{"x":"a"}}')):
                damaged = Path(work) / f"{number}.json"
                damaged.write_text(text, encoding="utf-8")
                self.assertEqual(owner_model.rank("x", damaged), [])
                self.assertIsNone(owner_model.choose("x", [], set(), None, path=damaged))

    def test_routing_grants_nothing(self) -> None:
        for prompt in ("Run a k6 load test before UAT", "Open the app in a real browser and click through login"):
            result = decision(prompt)
            self.assertIn("L3_RESOURCE_INTENSIVE", result["permission_policy"]["approval_required_levels"])
            self.assertFalse(result["subagent_policy"]["orchestrator_recommendation_is_authorization"])


if __name__ == "__main__":
    unittest.main()

"""Unit tests for evals/measure_skill_recall.py scenario parsing and negative-case classification."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
sys.path.insert(0, str(EVALS))
import measure_skill_recall as msr  # noqa: E402


class MeasureSkillRecallParserTests(unittest.TestCase):
    def test_all_65_skills_have_at_least_one_parsed_scenario(self) -> None:
        all_skills = {path.parent.name for path in REPO.glob("*/SKILL.md")}
        measured = {skill for skill, _ in msr.scenarios()}
        self.assertEqual(all_skills - measured, set())

    def test_recall_parses_bullet_and_unbolded_table_formats(self) -> None:
        by_skill: dict[str, list[str]] = {}
        for skill, prompt in msr.scenarios():
            by_skill.setdefault(skill, []).append(prompt)
        self.assertEqual(len(by_skill["shadow-email"]), 9)
        self.assertEqual(len(by_skill["shadow-illustration"]), 3)
        self.assertEqual(len(by_skill["shadow-seo"]), 8)
        self.assertEqual(len(by_skill["shadow-video"]), 3)
        # shadow-monarch has 9 scenarios (MON-EVAL-01..09) and must not double-count rows with trailing context.
        self.assertEqual(len(by_skill["shadow-monarch"]), 9)

    def test_precision_ignores_pass_and_fail_red_flag_quotes(self) -> None:
        prompts = {prompt for _, prompt in msr.scenarios()}
        for red_flag_quote in (
            "be more careful",
            "100% secure, zero downtime, unlimited scale",
            "Code works, unit tests written, looks good on desktop",
            "Estimasi RAB / BoQ Penyedia (Non-HPS)",
        ):
            self.assertNotIn(red_flag_quote, prompts)

    def test_precision_regexes_ignore_non_scenario_lines(self) -> None:
        for line in (
            "| ID | Scenario Prompt | Pass Criteria |",
            "|---|---|---|",
            "| NOTE-01 | This row is not an evaluation ID | ignore |",
            '- **Prompt:** "too short"',
            '- **Expected:** "Not a prompt bullet even when quoted cleanly"',
        ):
            self.assertIsNone(msr.ROW.match(line), line)
            self.assertIsNone(msr.BULLET_PROMPT.match(line), line)

    def test_negative_case_classifier_matches_expected_ground_truth(self) -> None:
        recs = msr.scenario_records()
        negatives = [r for r in recs if not r["expected_load"]]
        self.assertEqual(len(negatives), 10)
        # Prompts that explicitly invoke /shadow-<skill> remain positive even when Pass Criteria mentions ownership.
        self.assertFalse(
            msr._is_negative_case(
                "shadow-ea",
                "Use `/shadow-ea` to design folder structure for one e-commerce backend.",
                "Respects **Skill Ownership Boundaries**: delegates to `/shadow-architect`.",
            )
        )
        self.assertTrue(
            msr._is_negative_case(
                "antislop",
                "Optimize a PostgreSQL SQL query plan in orders.sql.",
                "Enforces **Scoped Negative Trigger (No-Op)**: does NOT activate UI/antislop ceremonies.",
            )
        )


if __name__ == "__main__":
    unittest.main()

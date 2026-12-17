"""Unit tests for evals/measure_skill_recall.py scenario parsing across all 65 skills."""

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

    def test_precision_regexes_ignore_non_scenario_lines(self) -> None:
        for line in (
            "| ID | Scenario Prompt | Pass Criteria |",
            "|---|---|---|",
            "| NOTE-01 | This row is not an evaluation ID | ignore |",
            '- **Prompt:** "too short"',
            "- **Expected:** \"Not a prompt bullet even when quoted cleanly\"",
        ):
            self.assertIsNone(msr.ROW.match(line), line)
            self.assertIsNone(msr.BULLET_PROMPT.match(line), line)


if __name__ == "__main__":
    unittest.main()

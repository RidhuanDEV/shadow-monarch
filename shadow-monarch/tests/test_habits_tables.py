"""Every "Habits to drop" table in a SKILL.md stays tied to the module that holds its evidence.

For each row: the link points to an existing file of the same skill, the action is a real instruction, and every code
token written in backticks in the row still appears in the linked module. A summary that quotes `maxBytes` or `L4` is
only trustworthy while the module still says so. Skills without the section are not checked.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[2]
HEADING = "## Habits to drop"


def tables() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for skill_md in sorted(REPO.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        if HEADING not in text:
            continue
        section = text.split(HEADING, 1)[1].split("\n## ", 1)[0]
        found[skill_md.parent.name] = [
            line for line in section.splitlines()
            if line.startswith("| ") and "Default habit" not in line and ":---" not in line
        ]
    return found


def cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split(" | ")]


class HabitsTablesTests(unittest.TestCase):
    def test_the_pilot_skills_have_a_table(self) -> None:
        self.assertIn("shadow-sec", tables())

    def test_every_row_has_three_cells_and_a_real_action(self) -> None:
        for skill, rows in tables().items():
            self.assertGreaterEqual(len(rows), 5, skill)
            for row in rows:
                habit, action, link = cells(row)
                self.assertGreater(len(habit), 8, f"{skill}: {row}")
                self.assertGreater(len(action), 25, f"{skill}: {habit}")
                self.assertRegex(link, r"\]\(references/[^)]+\.md\)", f"{skill}: {habit}")

    def test_every_link_points_to_a_module_of_the_same_skill(self) -> None:
        for skill, rows in tables().items():
            for row in rows:
                target = re.search(r"\]\((references/[^)]+\.md)\)", row).group(1)
                self.assertTrue((REPO / skill / target).is_file(), f"{skill}: {target}")

    def test_every_code_token_of_a_row_is_still_in_its_module(self) -> None:
        for skill, rows in tables().items():
            for row in rows:
                habit, action, link = cells(row)
                module = (REPO / skill / re.search(r"\]\((references/[^)]+\.md)\)", link).group(1)).read_text(encoding="utf-8")
                for token in re.findall(r"`([^`]+)`", f"{habit} {action}"):
                    self.assertIn(token, module, f"{skill}: `{token}` is not in the module that the row points to ({habit})")

    def test_a_row_without_a_code_token_shares_a_long_word_with_its_module(self) -> None:
        # Rows with a backticked token are bound by the token test. A row without one (for example
        # "Keeping the anonymous session ID after login") is bound by a word of 7 or more letters that must appear
        # in the linked module, so a wrong link cannot go unnoticed.
        for skill, rows in tables().items():
            for row in rows:
                habit, action, link = cells(row)
                if re.search(r"`[^`]+`", f"{habit} {action}"):
                    continue
                module = (REPO / skill / re.search(r"\]\((references/[^)]+\.md)\)", link).group(1)).read_text(encoding="utf-8").lower()
                words = re.findall(r"[A-Za-z]{7,}", f"{habit} {action}")
                self.assertTrue(any(word.lower() in module for word in words), f"{skill}: nothing ties this row to its module ({habit})")

    def test_no_two_rows_of_a_skill_share_a_habit(self) -> None:
        for skill, rows in tables().items():
            habits = [cells(row)[0].lower() for row in rows]
            self.assertEqual(len(habits), len(set(habits)), skill)


if __name__ == "__main__":
    unittest.main()

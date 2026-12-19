"""The "Habits to drop" table in shadow-sec/SKILL.md stays tied to the references that hold its evidence.

Each row names the module that contains the details. The row is only trustworthy while that module still says what the
row says, so the test checks the pointer and a few phrases that the row depends on.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"

# row keyword -> (module number, phrases that the module must still contain)
EVIDENCE = {
    "localhost": ("05", ["::ffff:", "redirect"]),
    "fetch()": ("05", ["maxBytes", "5s"]),
    "endsWith": ("04", ["Set", "Vary: Origin"]),
    "userWebsite": ("04", ["isSafeHttpHref", "mailto:"]),
    "Escaping SQL": ("03", ["shell: false", "--"]),
    "req.body.email": ("03", ["$ne", "Zod"]),
    "git rm .env": ("06", ["rotate", "revoke", "L4", "gitleaks"]),
    "NEXT_PUBLIC_": ("06", ["VITE_", "server"]),
    "npm audit fix": ("07", ["--force", "lockfile"]),
    "sqlmap": ("07", ["L3", "L0"]),
    "Restarting a compromised pod": ("08", ["BEFORE", "evidence"]),
    "firewall": ("08", ["L4", "rollback"]),
    "\"internal\" route": ("01", ["100% public", "AuthZ"]),
    "100% ASVS": ("02", ["NOT_RUN", "file:line"]),
}


def habit_rows() -> list[str]:
    text = SKILL.read_text(encoding="utf-8")
    section = text.split("## Habits to drop", 1)[1].split("\n## ", 1)[0]
    return [line for line in section.splitlines() if line.startswith("| ") and "Default habit" not in line and "---" not in line]


def module(number: str) -> str:
    return next((SKILL_DIR / "references").glob(f"{number}-*.md")).read_text(encoding="utf-8")


class HabitsTableTests(unittest.TestCase):
    def test_every_row_points_to_an_existing_module(self) -> None:
        for row in habit_rows():
            link = re.search(r"\]\((references/[^)]+\.md)\)", row)
            self.assertIsNotNone(link, row)
            self.assertTrue((SKILL_DIR / link.group(1)).is_file(), link.group(1))

    def test_each_row_matches_the_module_it_points_to(self) -> None:
        rows = habit_rows()
        self.assertEqual(len(rows), len(EVIDENCE))
        for keyword, (number, phrases) in EVIDENCE.items():
            row = next((r for r in rows if keyword.lower() in r.lower()), None)
            self.assertIsNotNone(row, keyword)
            self.assertIn(f"references/{number}-", row, keyword)
            body = module(number).lower()
            for phrase in phrases:
                self.assertIn(phrase.lower(), body, f"{keyword}: {number} no longer says {phrase!r}")

    def test_no_row_is_a_bare_prohibition(self) -> None:
        for row in habit_rows():
            habit, action, _ = [cell.strip() for cell in row.strip("| ").split(" | ")]
            self.assertGreater(len(action), 25, habit)


if __name__ == "__main__":
    unittest.main()

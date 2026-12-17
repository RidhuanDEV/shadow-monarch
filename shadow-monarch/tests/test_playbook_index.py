"""playbook_index: every other playbook of the selected skills is listed with when to load it.

Precision probes: things that must NOT be listed. Recall probes: things that must be listed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import skill_router  # noqa: E402


def make_skill(root: Path, name: str, guide: str, refs: dict[str, str]) -> None:
    (root / name / "references").mkdir(parents=True)
    (root / name / "SKILL.md").write_text(f"---\nname: {name}\n---\n\n{guide}\n", encoding="utf-8")
    for rel, body in refs.items():
        target = root / name / "references" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")


class PlaybookIndexUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def paths(self, skills: list[str], recommended: list[str] | None = None) -> dict[str, str]:
        entries = skill_router._playbook_index(skills, recommended or [], self.root)
        return {entry["path"]: entry["when"] for entry in entries}

    # Recall probes: must be listed
    def test_recall_table_row_uses_the_scenario_cell(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| Task | Tier | Load |\n| :-- | :-- | :-- |\n"
                   "| Cursor pagination and sorting | CORE | [p](references/03-page.md) |\n", {"03-page.md": "# 03"})
        self.assertEqual(self.paths(["s1"]), {"s1/references/03-page.md": "Cursor pagination and sorting"})

    def test_recall_link_in_first_cell_falls_back_to_the_next_cell(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| [Doc](references/a.md) | Keyboard focus and dialogs |\n", {"a.md": "# a"})
        self.assertEqual(self.paths(["s1"])["s1/references/a.md"], "Keyboard focus and dialogs")

    def test_recall_file_missing_from_the_guide_is_still_listed(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| Task | Load |\n| x | [p](references/a.md) |\n",
                   {"a.md": "# a", "unlinked-rules.md": "# u"})
        self.assertEqual(self.paths(["s1"])["s1/references/unlinked-rules.md"], "unlinked rules")

    def test_recall_nested_linked_file_is_listed(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| Vendor rules | [v](references/vendor/x.md) |\n", {"vendor/x.md": "# x"})
        self.assertIn("s1/references/vendor/x.md", self.paths(["s1"]))

    def test_recall_bullet_list_label(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n- [Retry rules](references/r.md): backoff and jitter\n", {"r.md": "# r"})
        self.assertEqual(self.paths(["s1"])["s1/references/r.md"], "Retry rules: backoff and jitter")

    def test_recall_skill_without_a_guide_heading_uses_whole_text(self) -> None:
        make_skill(self.root, "s1", "Load [rules](references/r.md) first.\n", {"r.md": "# r"})
        self.assertIn("s1/references/r.md", self.paths(["s1"]))

    # Precision probes: must NOT be listed
    def test_precision_recommended_playbook_is_not_repeated(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| a | [p](references/a.md) |\n| b | [p](references/b.md) |\n", {"a.md": "#", "b.md": "#"})
        self.assertEqual(list(self.paths(["s1"], ["s1/references/a.md"])), ["s1/references/b.md"])

    def test_precision_missing_target_and_non_reference_links_are_ignored(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| a | [p](references/gone.md) |\n| b | [d](docs/x.md) |\n", {})
        self.assertEqual(self.paths(["s1"]), {})

    def test_precision_duplicate_links_are_listed_once(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| a | [p](references/a.md) |\n| again | [p](references/a.md) |\n", {"a.md": "#"})
        self.assertEqual(self.paths(["s1"]), {"s1/references/a.md": "a"})

    def test_precision_other_skills_are_not_indexed(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| a | [p](references/a.md) |\n", {"a.md": "#"})
        make_skill(self.root, "s2", "## Reference Guide\n\n| b | [p](references/b.md) |\n", {"b.md": "#"})
        self.assertEqual(list(self.paths(["s1"])), ["s1/references/a.md"])

    def test_precision_unlinked_nested_and_non_markdown_files_are_ignored(self) -> None:
        make_skill(self.root, "s1", "## Reference Guide\n\n| a | [p](references/a.md) |\n",
                   {"a.md": "#", "vendor/hidden.md": "#", "data.json": "{}", "notes.txt": "x"})
        self.assertEqual(list(self.paths(["s1"])), ["s1/references/a.md"])

    def test_precision_extension_audit_playbook_is_never_listed(self) -> None:
        skill, _, rel = skill_router.EXTENSION_AUDIT_PLAYBOOK.partition("/references/")
        make_skill(self.root, skill, f"## Reference Guide\n\n| a | [p](references/{rel}) |\n", {rel: "#"})
        self.assertEqual(self.paths([skill]), {})

    def test_label_is_cut_at_110_characters(self) -> None:
        make_skill(self.root, "s1", f"## Reference Guide\n\n| {'word ' * 60} | [p](references/a.md) |\n", {"a.md": "#"})
        self.assertLessEqual(len(self.paths(["s1"])["s1/references/a.md"]), 110)


class PlaybookIndexRepoTests(unittest.TestCase):
    def test_every_top_level_reference_of_every_skill_is_reachable(self) -> None:
        skills = sorted(path.parent.name for path in REPO.glob("*/SKILL.md"))
        listed = {entry["path"]: entry for entry in skill_router._playbook_index(skills, [], REPO)}
        expected = {f"{skill}/references/{ref.name}"
                    for skill in skills for ref in (REPO / skill / "references").glob("*.md")} - {skill_router.EXTENSION_AUDIT_PLAYBOOK}
        self.assertGreater(len(expected), 300)
        self.assertEqual(sorted(expected - set(listed)), [])
        for entry in listed.values():
            self.assertTrue((REPO / entry["path"]).is_file(), entry["path"])
            self.assertTrue(entry["when"].strip(), entry["path"])

    def route(self, prompt: str) -> dict:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                             capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
        return json.loads(run.stdout)

    def test_route_output_lists_the_playbooks_the_keyword_match_missed(self) -> None:
        out = self.route("Build a login page with a form, plus the backend REST endpoint and JWT session handling.")
        listed = {entry["path"] for entry in out["playbook_index"]}
        self.assertIn("shadow-auth/references/03-sessions-cookies-csrf-and-revocation.md", listed)
        self.assertIn("shadow-auth/references/01-authn-threat-model-and-credentials.md", listed)
        self.assertFalse(listed & set(out["recommended_playbooks"]))

    def test_trivial_prompt_has_an_empty_index(self) -> None:
        self.assertEqual(self.route("apa itu HTTP?")["playbook_index"], [])


if __name__ == "__main__":
    unittest.main()

"""candidate_skills: ranked-but-not-loaded skills with their one-line description, so the agent can load one by meaning."""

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


class CandidateSkillsUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def skill(self, name: str, text: str | None) -> None:
        (self.root / name).mkdir()
        if text is not None:
            (self.root / name / "SKILL.md").write_text(text, encoding="utf-8")

    def listed(self, owners: list[str], retrieval: list[str], present: set[str] | None = None) -> list[str]:
        return [e["skill"] for e in skill_router._candidate_skills(owners, retrieval, present or set(), self.root)]

    # Recall probes
    def test_recall_quoted_and_unquoted_descriptions(self) -> None:
        self.skill("a", '---\nname: a\ndescription: "Use when A."\n---\n# A\n')
        self.skill("b", "---\nname: b\ndescription: Use when B.\n---\n")
        entries = skill_router._candidate_skills(["a", "b"], [], set(), self.root)
        self.assertEqual(entries, [{"skill": "a", "description": "Use when A."}, {"skill": "b", "description": "Use when B."}])

    def test_recall_owner_candidates_come_first_then_retrieval(self) -> None:
        for name in ("a", "b", "c"):
            self.skill(name, f"---\ndescription: {name}\n---\n")
        self.assertEqual(self.listed(["b"], ["c", "a"]), ["b", "c", "a"])

    # Precision probes
    def test_precision_loaded_skills_are_not_listed(self) -> None:
        for name in ("a", "b"):
            self.skill(name, f"---\ndescription: {name}\n---\n")
        self.assertEqual(self.listed(["a", "b"], [], {"a"}), ["b"])

    def test_precision_a_skill_in_both_lists_appears_once(self) -> None:
        self.skill("a", "---\ndescription: a\n---\n")
        self.assertEqual(self.listed(["a"], ["a"]), ["a"])

    def test_precision_description_outside_the_frontmatter_is_ignored(self) -> None:
        self.skill("a", "---\nname: a\n---\n# A\ndescription: not the real one\n")
        self.assertEqual(self.listed(["a"], []), [])

    def test_precision_missing_file_and_missing_description_are_skipped(self) -> None:
        self.skill("nofile", None)
        self.skill("nodesc", "---\nname: nodesc\n---\n")
        self.skill("nofront", "# Just a heading\ndescription: x\n")
        self.assertEqual(self.listed(["nofile", "nodesc", "nofront"], []), [])


class CandidateSkillsRepoTests(unittest.TestCase):
    def test_every_skill_has_a_short_description(self) -> None:
        skills = sorted(path.parent.name for path in REPO.glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 65)
        for skill in skills:
            description = skill_router._skill_description(skill, REPO)
            self.assertTrue(description, skill)
            self.assertLess(len(description), 260, skill)

    def route(self, prompt: str) -> dict:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                             capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
        return json.loads(run.stdout)

    def test_route_lists_unloaded_candidates_with_descriptions(self) -> None:
        out = self.route("Backend sets Access-Control-Allow-Origin from the request origin; also add a new onboarding checklist screen")
        candidates = out["candidate_skills"]
        self.assertTrue(candidates)
        loaded = set(out["companion_skills"]) | set(out["always_on_ui_skills"]) | {out["core_orchestrator"]}
        self.assertFalse({c["skill"] for c in candidates} & loaded)
        self.assertEqual(len({c["skill"] for c in candidates}), len(candidates))
        self.assertTrue(all(c["description"].startswith("Use when") for c in candidates))
        self.assertEqual(out["routing_decision"]["candidate_skills"], candidates)

    def test_trivial_prompt_has_no_candidates(self) -> None:
        self.assertEqual(self.route("apa itu HTTP?")["candidate_skills"], [])


if __name__ == "__main__":
    unittest.main()

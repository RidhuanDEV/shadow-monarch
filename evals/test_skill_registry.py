"""The skill registry covers every skill exactly once and cannot drift from the folders or descriptions."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "shadow-monarch" / "reference" / "skill-registry.json").read_text(encoding="utf-8"))
ROLES = {"primary", "supporting", "policy", "verification", "utility"}
KNOWN = {path.parent.name for path in ROOT.glob("*/SKILL.md")}


class SkillRegistryTests(unittest.TestCase):
    def test_every_skill_is_mapped_once(self) -> None:
        self.assertEqual(set(REGISTRY["skills"]), KNOWN)
        self.assertEqual(list(REGISTRY["skills"]), sorted(REGISTRY["skills"]))
        self.assertEqual(len(REGISTRY["domains"]), len(set(REGISTRY["domains"])))

    def test_entries_use_known_domains_roles_and_skills(self) -> None:
        for name, entry in REGISTRY["skills"].items():
            with self.subTest(skill=name):
                self.assertEqual(set(entry), {"home_domain", "secondary_domains", "roles", "contrast_with"})
                self.assertIn(entry["home_domain"], REGISTRY["domains"])
                self.assertLessEqual(set(entry["secondary_domains"]), set(REGISTRY["domains"]) - {entry["home_domain"]})
                self.assertTrue(entry["roles"] and set(entry["roles"]) <= ROLES and "primary" in entry["roles"])
                self.assertLessEqual(set(entry["contrast_with"]), KNOWN - {name})

    def test_contrasts_match_the_descriptions(self) -> None:
        for name, entry in REGISTRY["skills"].items():
            description = re.search(r'^description:\s*"(.*)"$', (ROOT / name / "SKILL.md").read_text(encoding="utf-8"), re.MULTILINE)[1]
            boundary = description.split("Not for", 1)
            named = re.findall(r"/([a-z][a-z0-9-]+)", boundary[1]) if len(boundary) > 1 else []
            self.assertEqual(entry["contrast_with"], named, name)

    def test_one_orchestrator(self) -> None:
        owners = [name for name, entry in REGISTRY["skills"].items() if entry["home_domain"] == "orchestrator"]
        self.assertEqual(owners, ["shadow-monarch"])


if __name__ == "__main__":
    unittest.main()

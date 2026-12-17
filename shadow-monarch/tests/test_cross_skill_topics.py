"""CROSS_SKILL_TOPICS: a topic word adds its specialist skill as a companion; unrelated prompts are untouched."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import skill_router  # noqa: E402

PATTERNS = {skill: pattern for pattern, skill in skill_router.CROSS_SKILL_TOPICS}


def companions(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                         capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
    return json.loads(run.stdout)["companion_skills"]


class TopicPatternTests(unittest.TestCase):
    def test_recall_auth_topics_match(self) -> None:
        for text in ("broken access control", "Access-Control review", "IDOR on /orders", "RBAC bypass", "ABAC policy",
                     "ReBAC graph", "privilege escalation", "tenant isolation", "audit kontrol akses", "hak akses admin",
                     "audit otorisasi"):
            self.assertTrue(PATTERNS["shadow-auth"].search(text), text)

    def test_recall_cache_topics_match(self) -> None:
        for text in ("add a cache", "caching layer", "cached responses", "Cache-Control header", "behind the CDN",
                     "stale-while-revalidate", "tambah caching"):
            self.assertTrue(PATTERNS["shadow-cache"].search(text), text)

    def test_precision_auth_pattern_ignores_near_misses(self) -> None:
        for text in ("accessibility audit", "access token expired", "outdoor lighting", "buat game bola",
                     "Authorization header in curl", "controlled access door", "idors", "rbacs"):
            self.assertFalse(PATTERNS["shadow-auth"].search(text), text)

    def test_precision_cache_pattern_ignores_near_misses(self) -> None:
        for text in ("cashier screen", "cachet and prestige", "cash register", "cacheless build", "cdnjs script tag name",
                     "kasir toko", "hatch the plan"):
            self.assertFalse(PATTERNS["shadow-cache"].search(text), text)


class TopicRouteTests(unittest.TestCase):
    def test_recall_prompts_gain_the_topic_skill(self) -> None:
        cases = (
            ("Audit this service for SSRF, injection and broken access control.", "shadow-auth"),
            ("Audit otorisasi dan kontrol akses di modul laporan.", "shadow-auth"),
            ("Bikin halaman dashboard React yang ambil data dari API, lengkap dengan cache dan error state.", "shadow-cache"),
            ("Tambah caching untuk hasil query laporan bulanan.", "shadow-cache"),
        )
        for prompt, skill in cases:
            self.assertIn(skill, companions(prompt), prompt)

    def test_the_missed_playbooks_are_now_loaded_or_indexed(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        for prompt, needed in (
            ("Audit this service for SSRF, injection and broken access control.",
             "shadow-auth/references/06-authz-rbac-abac-rebac-and-multi-tenant.md"),
            ("Bikin halaman dashboard React yang ambil data dari API, lengkap dengan cache dan error state.",
             "shadow-cache/references/04-tanstack-query-optimistic-ui-and-idempotency.md"),
        ):
            run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                                 capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
            out = json.loads(run.stdout)
            visible = set(out["recommended_playbooks"]) | {entry["path"] for entry in out["playbook_index"]}
            self.assertIn(needed, visible, prompt)

    def test_precision_unrelated_prompts_are_unchanged(self) -> None:
        for prompt in ("Design a landing page for a coffee roastery with a hero section.",
                       "Buat layar kasir (cashier) untuk toko, dengan tombol cetak struk.",
                       "Fix the typo in the README.", "apa itu HTTP?"):
            self.assertEqual(companions(prompt), [], prompt)

    def test_a_skill_already_present_is_not_added_twice(self) -> None:
        # shadow-auth is the primary skill in the first prompt and only a supporting skill in the second.
        for prompt in ("Check the orders API for IDOR and RBAC bypass.",
                       "Design REST endpoints with RBAC and cursor pagination."):
            listed = companions(prompt)
            self.assertEqual(listed.count("shadow-auth"), 1, prompt)
            self.assertEqual(len(listed), len(set(listed)), prompt)


if __name__ == "__main__":
    unittest.main()

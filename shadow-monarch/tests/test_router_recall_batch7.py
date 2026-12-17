"""Batch 7 vocabulary: remaining positive misses across all 65 skills + legacy-MVC ownership check.

Prompts are written fresh, not copied from the evaluation scenarios, with one trigger per prompt so mutations are caught.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REPO = Path(__file__).resolve().parents[2]

RECALL = {
    "shadow-email": (
        "Our worker logs SMTP acceptance yet half of corporate recipients never receive receipts.",
        "Customers received three identical invoice emails after a timeout retry.",
        "Bulk promo emails saturated the queue while password alerts stalled.",
        "Our bounce rate spiked after changing the transactional sending domain.",
    ),
    "shadow-seo": (
        "We are migrating 120,000 product SKUs to a new storefront path next week; keep organic traffic intact.",
        "Audit canonical URLs across localized product catalog pages.",
    ),
    "shadow-video": (
        "Write the tutorial script for chapter 4 from last year's admin manual.",
        "The login button label changed so our eight finished videos are now outdated.",
    ),
    "shadow-discovery": (
        "List the top product and technical risks before starting the procurement portal build.",
        "Prepare stakeholder mapping notes before finalizing the scope baseline.",
    ),
    "shadow-perf": (
        "Diagnose why TTFT p95 reached 3.9s even though database queries stay fast.",
        "Tim menghitung rata-rata p95 dari tiga layanan lalu menyatakan SLO terpenuhi.",
    ),
    "shadow-auth": (
        "The service stores partner API keys inside a plaintext column and compares strings directly.",
        "Switch secret token comparisons to timingSafeEqual across webhook verifiers.",
    ),
    "shadow-compat": (
        "The checkout date selector breaks on iPhone Safari even though Chrome works.",
        "Parsing space-separated timestamps returns Invalid Date for mobile visitors.",
    ),
    "shadow-refactor": (
        "Untuk mempercepat handler order, ubah saja await saveOrder(); await notify(); menjadi Promise.all.",
        "Do not blindly convert sequential await calls with side effects into Promise.all.",
    ),
}
EIGHT = tuple(RECALL)


def route(prompt: str) -> dict[str, object]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run(
        [sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=REPO,
    )
    return json.loads(run.stdout)


def companions(prompt: str) -> list[str]:
    out = route(prompt)
    return list(out["companion_skills"]) + list(out.get("always_on_ui_skills", []))


class Batch7VocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_eight(self) -> None:
        for prompt in (
            "Fix the typo in the README.",
            "Explain how a hash map works.",
            "Explain how a TCP three-way handshake works.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Configure Redis session TTL for logged-in users.",
            "Add a color token for the muted border in CSS.",
            "Format the currency amount in IDR with thousand separators.",
            "Check git status and compare our local branch with origin/main.",
            "Add a helper to format dates in YYYY-MM-DD in utils.ts.",
        ):
            listed = companions(prompt)
            for skill in EIGHT:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")

    def test_precision_routine_coding_does_not_load_shadow_perf(self) -> None:
        for prompt in (
            "Implement a CRUD endpoint for inventory categories.",
            "Add pagination to the orders list API and update the handler tests.",
        ):
            self.assertNotIn("shadow-perf", companions(prompt), prompt)

    def test_legacy_mvc_drift_review_stays_owned_by_shadow_quality(self) -> None:
        out = route(
            "Review a PR in a legacy CommonJS MVC app that adds an unsolicited usecases/ layer with TypeScript files."
        )
        decision = out["routing_decision"]
        assert isinstance(decision, dict)
        self.assertEqual(decision["primary_skill"], "shadow-quality")
        for unwanted in ("shadow-refactor", "shadow-test", "shadow-compat"):
            self.assertNotIn(unwanted, out["companion_skills"])


if __name__ == "__main__":
    unittest.main()

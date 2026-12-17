"""Batch 3 vocabulary: domain words for nine more skills load them as companions; ordinary prompts load none.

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
    "shadow-init": (
        "Add a linting convention to AGENTS.md without touching the rest of the file.",
        "Keep our existing docs/architecture.md untouched when updating the repository.",
    ),
    "shadow-accessibility": (
        "The settings screen removes focus styling with outline: none on action controls.",
        "Input fields rely on placeholders without <label> tags.",
        "NVDA does not announce the updated search result count.",
        "At 200% zoom the pricing table overflows horizontally.",
        "Status badges show colored dots tanpa teks beside them.",
    ),
    "shadow-data": (
        "Running npm run db:seed twice fails on unique key constraints.",
        "Fix our CSV export job that loads 500,000 ledger rows into memory.",
        "The staging deploy failed after a migration checksum mismatch.",
        "Inspect our wallet deduction handler for a balance race.",
        "The automated migration test leaves Postgres containers behind on failure.",
    ),
    "shadow-maintain": (
        "Investigate a SEV2 checkout crash affecting invoice creation in production.",
        "After deployment the service spiked to 12% 5xx within ten minutes.",
        "A production log line shows socket resets; verify root cause before taking action.",
    ),
    "shadow-plan": (
        "Add database indexing tasks in Sprint 3 for the billing module.",
        "Run a pre-mortem before launching the warehouse integration.",
        "Our lead wants to start coding US-104 before the async response shape is finalized.",
    ),
    "shadow-privacy": (
        "Customer records store NIK in plaintext database columns.",
        "Do not bundle marketing preferences into a pre-checked checkbox on signup.",
        "Engineering wants to wait a week before notifying DPO about an S3 exposure.",
        "The learning portal registers 9-year-old students with standard self-signup.",
    ),
    "antislop-human": (
        "Check if #666666 text on #FFFFFF is legible enough for body paragraphs.",
        "Add auto-playing parallax animations across the landing banner.",
        "Lighthouse Accessibility scored 100, so ship without manual keyboard checks.",
    ),
    "antislop-copywriting": (
        "Rewrite the product summary from this source text without inventing metrics.",
        "Keep the em dashes intact when editing these product essays.",
        "Clean up the founder's candid note without flattening its direct phrasing.",
    ),
    "shadow-ai-eng": (
        "Our assistant has 5s time-to-first-token on long documents.",
        "Keep the system prompt prefix static across requests.",
        "Abort streaming mid-generation when the user closes the tab.",
        "Long conversations hit message truncation after 40 turns.",
        "Handle HTTP 429 from the primary LLM provider without tight retry loops.",
        "The classifier reports 0.99 AUC due to target leakage.",
        "Reject untrusted .pkl uploads when serving user models.",
        "Review query decomposition so the model cannot override tenant retrieval filters.",
    ),
}
NINE = tuple(RECALL)


def companions(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run(
        [sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=REPO,
    )
    out = json.loads(run.stdout)
    return out["companion_skills"] + out.get("always_on_ui_skills", [])


class Batch3VocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_nine(self) -> None:
        for prompt in (
            "Tambah endpoint daftar produk dengan pagination.",
            "Fix the typo in the README.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Deploy the app to a VPS behind nginx.",
            "Explain how a hash map works.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Tulis laporan BAST dalam format DOCX.",
            "This inherited 10-year-old PHP billing monolith has zero tests.",
            "Context window is full — save a handoff for the next session.",
            "Refactor the order service to separate tax calculation.",
            "Check git status and compare our local branch with origin/main.",
        ):
            listed = companions(prompt)
            for skill in NINE:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

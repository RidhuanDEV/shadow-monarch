"""Batch 6 vocabulary: domain words for eleven remaining single-miss skills load them as companions; ordinary prompts load none.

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
    "shadow-bootstrap": (
        "Run the official CLI generator inside an existing monorepo without breaking workspace packages.",
        "Check pnpm-workspace.yaml before adding a new frontend package.",
    ),
    "shadow-browser": (
        "Check the billing page at 375x812 to verify buttons do not clip horizontally.",
        "Tombol simpan terpotong keluar layar di perangkat kecil.",
    ),
    "shadow-debug": (
        "Aplikasi backend produksi mengalami freeze 600ms setiap pagi tanpa catatan anomali.",
        "Layanan antrean mengalami OOM setiap 6 jam saat beban normal.",
    ),
    "shadow-ea": (
        "Review our 15-app agency catalog where two systems overlap on payroll reporting.",
        "Audit the 10-service application catalog for duplicated citizen records.",
    ),
    "shadow-handover": (
        "Do not embed live PostgreSQL passwords inside a table in BAST_Handover.docx.",
        "Avoid putting production root SSH keys inside BAST_final.docx.",
    ),
    "shadow-pmo": (
        "Validate the WBS schedule for circular dependencies before baseline sign-off.",
        "Task A has optimistic=12 while its expected duration is smaller; check the inputs.",
    ),
    "shadow-realtime": (
        "Pengguna di belakang load balancer tidak menerima pesan chat saat terhubung ke replica berbeda.",
        "Messages sent on Node 1 never arrive for clients connected to Node 2.",
    ),
    "shadow-observe": (
        "Support spends two hours mencari request terkait whenever a customer sends an error screenshot.",
        "Propagate a correlation ID from the gateway through every downstream worker log.",
    ),
    "shadow-presales": (
        "Include recurring licenses and maintenance in the 5-year TCO rather than initial build cost alone.",
        "Factor exchange-rate risk into our multi-year cloud and license estimate.",
    ),
    "shadow-ops": (
        "Tim ingin mengganti JWT signing key di produksi tanpa memutus sesi aktif pengguna.",
        "Plan zero-downtime secret rotation for production database credentials.",
    ),
    "shadow-git": (
        "Tiga AI subagent akan mengedit modul laporan dan billing di 1 folder kerja yang sama.",
        "Two agents should not edit unrelated tasks inside the same working folder.",
    ),
}
ELEVEN = tuple(RECALL)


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


class Batch6VocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_eleven(self) -> None:
        for prompt in (
            "Fix the typo in the README.",
            "Explain how a hash map works.",
            "Explain how a TCP three-way handshake works.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Configure Redis session TTL for logged-in users.",
            "Check the DNS SPF record syntax for our transactional mail domain.",
            "Add a color token for the muted border in CSS.",
            "Add email and password validation to the signup API.",
            "Format the currency amount in IDR with thousand separators.",
        ):
            listed = companions(prompt)
            for skill in ELEVEN:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

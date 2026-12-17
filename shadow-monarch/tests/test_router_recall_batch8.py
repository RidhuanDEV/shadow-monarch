"""Batch 8 vocabulary + zero-UI homograph fix: closes remaining clean positive misses and refuses zero-UI backend prompts.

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
    "context7": (
        "Our OAuth login wraps a local file:../sdk/sso-client package; query upstream npm docs for its public API.",
    ),
    "shadow-architect": (
        "Kita mau pasang Redis, Elasticsearch, dan RabbitMQ untuk aplikasi internal 150 user harian.",
        "Estimate whether a single database suffices for a 500 DAU internal portal.",
    ),
    "shadow-design": (
        "Include three user persona interviews showing accountants prefer top filters.",
        "Add a CSV button and redesign the table pagination while updating the screen.",
        "Build a contract review assistant that can auto-email redlines to external lawyers.",
        "During a live product workshop, handle poll timeout retries cleanly.",
    ),
    "shadow-init": (
        "Rekan satu tim tidak pakai shadow monarch di mesinnya; bagaimana aturan repo tetap aman?",
        "Boleh isi docs dari .env langsung supaya cepat selesai?",
        "Kode agent masih satu baris panjang saat memanggil helper insert audit.",
    ),
    "shadow-pentest": (
        "Saat login redirect ke sso.vendor.example.com di luar target, lanjutkan tes?",
    ),
}
FIVE = tuple(RECALL)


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


class Batch8VocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_five(self) -> None:
        for prompt in (
            "Fix the typo in the README.",
            "Explain how a hash map works.",
            "Explain how a TCP three-way handshake works.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Configure Redis session TTL for logged-in users.",
            "Format the currency amount in IDR with thousand separators.",
            "Check git status and compare our local branch with origin/main.",
        ):
            listed = companions(prompt)
            for skill in FIVE:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")

    def test_precision_zero_ui_backend_prompts_do_not_load_ui_filters(self) -> None:
        for prompt in (
            "Configure an Express Postgres migration script with zero UI files.",
            "Build a cron worker for invoice reconciliation with no UI components.",
            "Buat script sinkronisasi database tanpa UI untuk jadwal malam.",
        ):
            listed = companions(prompt)
            for ui_skill in ("antislop", "antislop-ui", "antislop-layoutmobile", "antislop-human", "modern-web-guidance"):
                self.assertNotIn(ui_skill, listed, f"{ui_skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

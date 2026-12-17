"""Batch 2 vocabulary: words that name a specialist domain bring that skill in; ordinary prompts bring none of them.

Prompts are written fresh, not copied from the evaluation scenarios.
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
    "shadow-design": (
        "Specify the empty, loading and error states for the settings page.",
        "Show a toast only when the background job finishes, not when the request is accepted.",
        "Make signup one click with a pre-checked consent box and hide the cancel button.",
    ),
    "shadow-refactor": (
        "Rewrite this module from scratch; it has no tests yet.",
        "This class is hard to unit-test because it calls Date.now directly; split it without changing behavior.",
        "Ganti algoritma ini tanpa downtime dan tanpa big-bang cutover.",
    ),
    "shadow-pentest": ("Serang situs staging ini dan cari celahnya.", "Lakukan tes DDoS di staging."),
    "shadow-idds": ("Buat halaman login untuk portal kementerian.", "Jalankan init-ai di proyek ini."),
    "antislop": ("Make the page flat white so it passes antislop.",),
    "shadow-marketing": ("Rancang flash sale akhir pekan.", "Bikin promo akhir pekan.", "Rancang kampanye peluncuran produk baru."),
    "shadow-architect": (
        "Kita pecah jadi microservices sejak hari pertama?",
        "Apakah Kafka cocok untuk aplikasi kecil ini?",
        "Desain arsitektur sistem untuk aplikasi kasir ini.",
        "Is it fine that the wallet balance is eventually consistent?",
    ),
    "shadow-compat": (
        "This is a breaking change for old mobile clients, and the new field wajib breaks them.",
        "The Linux CI job fails with MODULE_NOT_FOUND.",
        "Imports are case-sensitive on Linux but not on Windows.",
    ),
    "shadow-resilience": (
        "Redis mati 4 menit dan seluruh aplikasi error 500.",
        "Set our RPO objective for the orders database before the audit.",
        "Set our RTO objective for the orders database before the audit.",
        "Setelah restore backup, data yang sudah dihapus muncul lagi.",
    ),
}
NINE = tuple(RECALL)


def companions(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                         capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
    out = json.loads(run.stdout)
    return out["companion_skills"] + out.get("always_on_ui_skills", [])


class DomainVocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_nine(self) -> None:
        # Non-UI prompts only: UI prompts always load the antislop filters, which is existing behavior.
        for prompt in (
            "Tambah endpoint daftar produk dengan pagination.",
            "Fix the typo in the README.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Optimize the nightly report job that aggregates orders.",
            "Deploy the app to a VPS behind nginx.",
            "Add email and password validation to the signup API.",
            "Explain how a hash map works.",
            "Rewrite the README intro in a friendlier tone.",
            "Setelah deploy 40.000 klien WebSocket reconnect bersamaan, seperti DDoS ke server kita.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Parse the multipart form upload on the server.",
            "Does the API server need a database migration?",
        ):
            listed = companions(prompt)
            for skill in NINE:
                if skill == "antislop" and "form" in prompt:
                    continue  # existing behavior: the weak UI word "form" already loads the antislop filters
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

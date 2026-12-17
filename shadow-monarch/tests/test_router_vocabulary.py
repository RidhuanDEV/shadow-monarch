"""Domain vocabulary that must bring shadow-sec / shadow-quality in (recall) and ordinary prompts that must not (precision).

Prompts here are written fresh, not copied from the evaluation scenarios, so they test the vocabulary and not the benchmark.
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


def companions(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                         capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
    return json.loads(run.stdout)["companion_skills"]


class VocabularyRecallTests(unittest.TestCase):
    def check(self, skill: str, prompts: tuple[str, ...]) -> None:
        for prompt in prompts:
            self.assertIn(skill, companions(prompt), prompt)

    def test_security_vocabulary_loads_shadow_sec(self) -> None:
        self.check("shadow-sec", (
            "Our API sends Access-Control-Allow-Origin with the request origin and credentials enabled. Is that safe?",
            "We found a hardcoded API key in the repo and an AES ECB helper; please review it.",
            "Scan the project for CVEs and tell me which are reachable from user input.",
            "The service builds SQL by concatenation: db.query(\"SELECT * FROM users WHERE name = '\" + name + \"'\")",
            "Someone committed the .env file with the production password to GitHub. What now?",
            "The worker is a confused deputy: it trusts the forwarded tenant header.",
            "Our webhook form validates URLs by checking they do not contain localhost.",
        ))

    def test_quality_vocabulary_loads_shadow_quality(self) -> None:
        self.check("shadow-quality", (
            "Please review this PR for type casts and unrelated reformatting.",
            "This catch (err: any) block hides errors; enforce strict typing.",
            "Our test containers are never removed; add try/finally cleanup.",
            "The suite shows 95% overall but one critical test fails; can we ship?",
            "Someone added an unsolicited service layer to this legacy app.",
        ))

    def test_forwarded_identity_brings_shadow_auth_next_to_shadow_sec(self) -> None:
        listed = companions("The API gateway forwards the X-Tenant-Id header to a worker that never checks caller permissions.")
        self.assertIn("shadow-auth", listed)
        self.assertEqual(listed.count("shadow-auth"), 1)


class VocabularyPrecisionTests(unittest.TestCase):
    def test_ordinary_prompts_do_not_load_sec_or_quality(self) -> None:
        for prompt in (
            "Tambah halaman daftar produk dengan pagination.",
            "Design a landing page for a coffee roastery with a hero section.",
            "Buat komponen tombol dengan varian primary dan secondary.",
            "Write a SQL query to select the top 10 customers by revenue.",
            "Tambah dropdown select untuk memilih kota di form alamat.",
            "Explain how Docker volumes work in two lines.",
            "Rename the CSS class and fix the padding on the card.",
            "Refactor checkout service untuk memisahkan kalkulasi pajak.",
        ):
            listed = companions(prompt)
            self.assertNotIn("shadow-sec", listed, prompt)
            self.assertNotIn("shadow-quality", listed, prompt)


if __name__ == "__main__":
    unittest.main()

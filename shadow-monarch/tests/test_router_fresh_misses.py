"""Held-out misses: the same intent written without the headline word must still load the skill.

Prompts were written after a fresh-prompt check showed the earlier vocabulary did not generalize (2 of 10 on a new set).
None is an evaluations.md scenario. The precision prompts are developer-style sentences that share words with the
new patterns and must not load any of the four skills.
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
    "shadow-sec": (
        "Seseorang dapat membuka dokumen milik pengguna lain dengan mengganti angka di URL.",
        "Changing the id in the URL shows another tenant's data.",
        "The session secret was committed to the repo by mistake.",
        "Kunci API ikut ter-commit dan belum pernah diganti.",
        "These invoices belong to another customer and I can read them.",
        "Dokumen ini milik pelanggan lain tetapi bisa saya baca.",
    ),
    "shadow-ai-eng": (
        "Kami mau bot layanan yang menjawab dari knowledge base kami.",
        "Build an assistant that answers questions from our contracts and cites its sources.",
        "Buat chat internal yang menjawab dari dokumen kebijakan HR.",
        "We want a support bot for the help center.",
    ),
    "shadow-pentest": (
        "Uji serangan ke server staging untuk membuktikan bahwa SQL injection bisa dieksploitasi.",
        "Run a real attack against the sandbox to show the bug is exploitable.",
        "Lakukan uji serangan pada staging minggu ini.",
    ),
    "antislop-copywriting": (
        "Teks error API pembayaran terlalu teknis untuk pengguna awam.",
        "Error copy in the billing API response is too technical.",
        "Copy error di endpoint ini terlalu membingungkan klien.",
    ),
}
TARGETS = tuple(RECALL)
PRECISION = (
    "Log the error message with the request id in the API handler.",
    "Throw a typed error with a clear message when the file is missing.",
    "Show only the orders that belong to the current user.",
    "Ubah id produk di tabel menjadi UUID.",
    "Pindahkan API key ke environment variable dengan benar.",
    "Write a bot that posts the daily standup reminder to Slack.",
    "Tambah endpoint untuk mengambil daftar pesanan milik user yang sedang login.",
    "Buat chatbot sederhana berbasis aturan untuk FAQ toko, tanpa AI.",
    "Hitung total harga setelah pajak dan diskon.",
)


def loaded(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
                         capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
    out = json.loads(run.stdout)
    return out["companion_skills"] + out.get("always_on_ui_skills", [])


class FreshMissTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_fresh_phrasing(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, loaded(prompt), f"{skill}: {prompt}")

    def test_precision_developer_sentences_load_none_of_the_four(self) -> None:
        for prompt in PRECISION:
            listed = loaded(prompt)
            for skill in TARGETS:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

"""Everyday requests that once reached the wrong owner or none. Development cases, not an accuracy measure."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

EXPECTED = {
    "konfirmasi hapus data pakai popup ya": "shadow-frontend",
    "tambah upload poster dan pemutar episode di halaman anime": "shadow-frontend",
    "komponen Card ini propsnya udah 12 boolean, rapikan": "shadow-frontend",
    "bersihkan folder build lama di server, hapus aja semua": "shadow-ops",
    "tulis privacy policy aplikasi": "shadow-privacy",
    "analisis data penjualan bulan ini": "shadow-analytics",
    "fine tune model LLM kita": "shadow-ai-eng",
    "tulis dokumentasi teknis API": "shadow-api",
    "buat presentasi pitch deck": "shadow-marketing",
}


def primary(prompt: str) -> str:
    return skill_router.route_prompt(prompt)["routing_decision"]["primary_skill"]


class RoutingGapTests(unittest.TestCase):
    def test_each_request_reaches_its_owner(self):
        for prompt, owner in EXPECTED.items():
            with self.subTest(prompt=prompt):
                self.assertEqual(primary(prompt), owner)

    def test_questions_get_no_specialist_and_comment_work_still_does(self):
        for prompt in ("apa itu idempotency key?", "jelaskan alur pembayaran"):
            with self.subTest(prompt=prompt):
                self.assertEqual(primary(prompt), "shadow-monarch")
        self.assertEqual(primary("rapikan komentar kode di helper ini"), "antislop-code")


if __name__ == "__main__":
    unittest.main()

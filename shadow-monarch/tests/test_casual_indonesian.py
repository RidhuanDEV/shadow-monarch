from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from casual_indonesian import normalize, symptom_owner  # noqa: E402


class CasualNormalizeTests(unittest.TestCase):
    def test_informal_forms_are_rewritten(self):
        cases = {
            "bikinin popup konfirmasi dong": "buat modal konfirmasi dong",
            "benerin uinya": "perbaiki ui",
            "query lemot banget": "query lambat banget",
            "webnya down nih": "production down outage nih",
            "naikin ke server dong": "deploy ke production dong",
            "stoknya ga bisa minus": "stoknya tidak bisa minus",
            "tampilan admin jelek banget": "UI admin jelek banget",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(normalize(source), expected)

    def test_formal_indonesian_and_english_are_untouched(self):
        for text in (
            "Buat REST API login dengan RBAC multi-tenant.",
            "Perbaiki halaman pengaturan agar dapat dipakai dengan keyboard.",
            "The server is down for maintenance; draft the release notes.",
            "Add a pop quiz component",
            "Kami hanya punya satu server produksi.",
            "Deploy the service to the staging server",
        ):
            with self.subTest(text=text):
                self.assertEqual(normalize(text), text)

    def test_a_symptom_picks_an_owner_only_for_casual_requests(self):
        def owner(text):
            return symptom_owner(text, normalize(text))
        self.assertEqual(owner("webnya down nih"), "shadow-maintain")
        self.assertEqual(owner("datanya dobel kalo diklik simpan"), "shadow-concurrency")
        self.assertEqual(owner("uinya jelek banget"), "shadow-design")
        self.assertIsNone(owner("makasih ya udah dibantu"))
        self.assertIsNone(owner("gue cuma mau ngobrol aja"))
        self.assertIsNone(owner("The production service is down."))

    def test_raising_a_number_is_not_a_deployment(self):
        self.assertEqual(normalize("naikin penjualan lewat tiktok dong"), "tingkatkan penjualan lewat tiktok dong")

    def test_words_that_only_contain_nya_keep_it(self):
        self.assertEqual(normalize("gue cuma tanya, kamu punya contoh?"), "gue cuma tanya, kamu punya contoh?")


if __name__ == "__main__":
    unittest.main()

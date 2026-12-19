from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory_regulation_citations as inventory  # noqa: E402


def keys(text: str) -> list[str]:
    return [key for key, _ in inventory.citations(text)]


class CitationTests(unittest.TestCase):
    def test_recall_spellings_of_one_regulation_share_a_key(self) -> None:
        for text in ("UU No. 27 Tahun 2022", "UU 27/2022", "UU PDP (UU No. 27/2022)", "Undang-Undang Nomor 27 Tahun 2022",
                     "UU PDP No. 27/2022"):
            self.assertEqual(keys(text), ["UU 27/2022"], text)

    def test_recall_other_instruments(self) -> None:
        self.assertEqual(keys("Perpres 46/2025 dan Perpres Nomor 95 Tahun 2018"), ["Perpres 46/2025", "Perpres 95/2018"])
        self.assertEqual(keys("POJK.03/2022 dan POJK 11/2022"), ["POJK 3/2022", "POJK 11/2022"])
        self.assertEqual(keys("SEOJK.03/2017, SEOJK 21/2017"), ["SEOJK 3/2017", "SEOJK 21/2017"])
        self.assertEqual(keys("PP-27/2022"), ["PP 27/2022"])

    def test_precision_things_that_are_not_citations(self) -> None:
        for text in ("UUID 12/2020", "Perpres tanpa nomor", "PR 123/2020", "release 3/2021 notes", "uuid v4 2022",
                     "PP 12/1800", "APP 12/2021", "Tripp 3/2020", "section 4/2023 of the guide", "UU PDP mengatur persetujuan", "tanggal 12/2022"):
            self.assertEqual(keys(text), [], text)

    def test_the_original_spelling_is_kept(self) -> None:
        self.assertEqual(inventory.citations("lihat UU No.  27   Tahun 2022 ya"), [("UU 27/2022", "UU No. 27 Tahun 2022")])

    def test_same_number_with_a_different_instrument_is_flagged(self) -> None:
        counts = inventory.Counter({"UU 27/2022": 5, "PP 27/2022": 1, "Perpres 46/2025": 2})
        self.assertEqual(inventory.same_number_different_instrument(counts), ["PP 27/2022, UU 27/2022"])

    def test_the_report_runs_on_the_repo(self) -> None:
        report = inventory.render()
        self.assertIn("| Citation | Mentions | Skills | Spellings used |", report)
        self.assertIn("UU 27/2022", report)
        self.assertIn("shadow-privacy", report)
        self.assertIn("test inputs, not legal claims", report)


if __name__ == "__main__":
    unittest.main()

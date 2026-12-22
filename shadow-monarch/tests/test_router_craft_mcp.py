"""Naming an ArtCraft MCP server loads its playbook; maintaining that server does not."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from skill_router import route_prompt  # noqa: E402

WORK = (
    ("Pakai vectorcraft untuk bikin logo toko kopi", "shadow-illustration", "vectorcraft"),
    ("Use the vectorcraft MCP to draw a settings icon", "shadow-illustration", "vectorcraft"),
    ("Draw a mascot in vectorcraft and connect the two lines", "shadow-illustration", "vectorcraft"),
    ("Pakai figcraft untuk desain layar login aplikasi kasir", "shadow-design", "figcraft"),
    ("Rapikan warna foto produk ini di photocraft", "shadow-illustration", "photocraft"),
    ("Buat brosur A5 dua halaman di designcraft", "shadow-illustration", "designcraft"),
    ("Buat animasi logo 3 detik dengan effectcraft", "shadow-video", "effectcraft"),
    ("Mixing podcast ini di soundcraft", "shadow-video", "soundcraft"),
    ("Redaksi nomor KTP di PDF ini pakai pdfcraft", "shadow-doc", "pdfcraft"),
)
OTHER = (
    ("Audit keamanan MCP vectorcraft sebelum di-install", "vectorcraft"),
    ("MCP figcraft gagal connect, kenapa errornya?", "figcraft"),
    ("Install the pdfcraft MCP server on my laptop", "pdfcraft"),
    ("Optimalkan query SQL yang lambat di tabel orders", "pdfcraft"),
    ("Craft a vector search index for product embeddings", "vectorcraft"),
)


def playbooks(result: dict, craft: str) -> list[str]:
    return [path for path in result["recommended_playbooks"] if path.endswith(f"/{craft}-mcp.md")]


class CraftRoutingTest(unittest.TestCase):
    def test_craft_work_loads_its_playbook(self) -> None:
        for prompt, skill, craft in WORK:
            with self.subTest(prompt=prompt):
                result = route_prompt(prompt)
                self.assertIn(skill, result["companion_skills"])
                self.assertEqual(playbooks(result, craft), [f"{skill}/references/{craft}-mcp.md"])

    def test_other_work_does_not(self) -> None:
        for prompt, craft in OTHER:
            with self.subTest(prompt=prompt):
                self.assertEqual(playbooks(route_prompt(prompt), craft), [])


if __name__ == "__main__":
    unittest.main()

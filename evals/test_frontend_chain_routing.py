"""UI requests reach the frontend skill and its guides; lookalike requests do not."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

ENGINEERING_REFS = {"FRONTEND.md", "sub-FRONTEND-MOBILE-STACKS.md"}


def route(prompt: str) -> tuple[str, list[str], list[str], list[str]]:
    result = skill_router.route_prompt(prompt)
    decision = result["routing_decision"]
    return decision["primary_skill"], decision["supporting_skills"], decision["risk_review_skills"], result["reference_modules"]


class FrontendChainTests(unittest.TestCase):
    def test_a_ui_ux_fix_chains_design_into_frontend_with_engineering_guides(self):
        for prompt in ("fix ui ux halaman katalog", "fix UI/UX aplikasi toko buku", "redesign UX halaman detail anime"):
            with self.subTest(prompt=prompt):
                primary, supporting, _, refs = route(prompt)
                self.assertEqual(primary, "shadow-design")
                self.assertIn("shadow-frontend", supporting)
                self.assertLessEqual(ENGINEERING_REFS, set(refs))

    def test_component_work_is_owned_by_frontend(self):
        for prompt in (
            "implement halaman katalog React Inertia dengan filter dan poster card",
            "buat dropdown select custom di React",
            "buat date picker di form",
            "tambahkan combobox di components/ui",
        ):
            with self.subTest(prompt=prompt):
                primary, supporting, _, refs = route(prompt)
                self.assertEqual(primary, "shadow-frontend")
                self.assertIn("shadow-accessibility", supporting)
                self.assertLessEqual(ENGINEERING_REFS, set(refs))

    def test_web_framework_names_load_the_typescript_guide(self):
        for prompt in ("buat komponen modal React", "bikin form Vue untuk alamat", "buat halaman Inertia daftar pesanan"):
            with self.subTest(prompt=prompt):
                self.assertIn("lang-TYPESCRIPT-NODE.md", route(prompt)[3])

    def test_lookalikes_do_not_pull_in_the_frontend_skill(self):
        for prompt in (
            "buat Dockerfile untuk app React",
            "what is a React component?",
            "buat unit test Vitest untuk komponen React",
            "buat aplikasi React Native untuk absensi",
            "buat wireframe checkout",
            "buat endpoint order dengan pembayaran",
            "Audit asal-usul paket dan buat daftar komponen serta attestation build.",
            "perbaiki typo di README.md",
        ):
            with self.subTest(prompt=prompt):
                primary, supporting, risk, _ = route(prompt)
                self.assertNotIn("shadow-frontend", [primary, *supporting, *risk])

    def test_conditional_chains_follow_the_request(self):
        self.assertIn("shadow-observe", route("buat Dockerfile dan CI/CD untuk deploy ke VPS")[1])
        self.assertNotIn("shadow-observe", route("Pasang dan konfigurasi daemon reverse proxy di VPS agar hidup ulang saat boot.")[1])
        self.assertNotIn(
            "shadow-data",
            route("Inspect the plan for the production reporting query and propose a partial index.")[2],
        )

    def test_skill_files_carry_the_chain_so_an_agent_without_the_router_follows_it(self):
        design = (ROOT / "shadow-design" / "SKILL.md").read_text(encoding="utf-8")
        frontend = (ROOT / "shadow-frontend" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("../shadow-frontend/SKILL.md", design)
        self.assertIn("../shadow-monarch/reference/FRONTEND.md", frontend)
        self.assertIn("sub-FRONTEND-MOBILE-STACKS.md", frontend)


if __name__ == "__main__":
    unittest.main()

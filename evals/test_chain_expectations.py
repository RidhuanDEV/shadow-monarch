"""Routing is more than the primary owner: reviewers, guides and playbooks must follow the request."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402


def route(prompt: str) -> dict:
    result = skill_router.route_prompt(prompt)
    decision = result["routing_decision"]
    return {
        "primary": decision["primary_skill"], "supporting": set(decision["supporting_skills"]),
        "risk": set(decision["risk_review_skills"]), "refs": result["reference_modules"],
        "playbooks": [Path(item).as_posix() for item in result["recommended_playbooks"]],
    }


class ChainExpectationTests(unittest.TestCase):
    def test_shipping_to_production_plans_the_release(self):
        got = route("deploy aplikasi ini ke production")
        self.assertEqual(got["primary"], "shadow-release")
        self.assertLessEqual({"shadow-ops", "shadow-observe"}, got["supporting"])
        self.assertEqual(route("buat Dockerfile dan CI/CD untuk deploy ke VPS")["primary"], "shadow-ops")

    def test_money_and_uploads_add_reviewers_and_the_right_playbook(self):
        money = route("buat endpoint order dengan pembayaran")
        self.assertLessEqual({"shadow-auth", "shadow-concurrency", "shadow-sec"}, money["risk"])
        self.assertIn("shadow-api/references/04-idempotent-mutations-and-concurrency.md", money["playbooks"])
        upload = route("buat endpoint upload file besar")
        self.assertIn("shadow-sec", upload["risk"])
        self.assertIn("shadow-api/references/06-uploads-presigned-urls-and-lro.md", upload["playbooks"])
        self.assertNotIn("shadow-concurrency", route("buat endpoint daftar kategori")["risk"])

    def test_a_fullstack_request_names_storage_service_and_screen(self):
        got = route("fullstack: tambah fitur watchlist dari database sampai UI")
        self.assertLessEqual({"shadow-db", "shadow-api", "shadow-frontend"}, got["supporting"])

    def test_casual_ui_ux_phrasing_reaches_design_and_ux_writing_does_not(self):
        for prompt in ("benerin ui ux nya dong, jelek banget", "improve the UX of the settings screen"):
            with self.subTest(prompt=prompt):
                got = route(prompt)
                self.assertEqual(got["primary"], "shadow-design")
                self.assertIn("shadow-frontend", got["supporting"])
        self.assertNotEqual(route("improve the UX writing on the error page")["primary"], "shadow-design")


if __name__ == "__main__":
    unittest.main()

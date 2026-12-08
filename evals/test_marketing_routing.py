"""Marketing writing and planning requests reach shadow-marketing; product-UI text and engineering do not."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

MARKETING = (
    "tulis copywriting landing page buat jualan",
    "bikin caption instagram promosi",
    "buat strategi marketing produk baru",
    "tulis email campaign untuk promo akhir tahun",
    "susun content calendar sosial media bulan depan",
    "write sales copy for our pricing page",
    "plan the product launch campaign",
    "improve conversion rate of the signup landing page",
)
NOT_MARKETING = (
    "ganti label tombol submit jadi lebih jelas",
    "perbaiki pesan error di form login",
    "email OTP kita masuk folder spam, cek SPF dan DKIM",
    "audit technical SEO sitemap dan canonical URL",
    "buat endpoint kirim email notifikasi",
    "hitung proposal harga tender untuk RFP klien",
    "what is a launch configuration in VS Code?",
    "deploy aplikasi ini ke production",
)


def route(prompt: str) -> list[str]:
    decision = skill_router.route_prompt(prompt)["routing_decision"]
    return [decision["primary_skill"], *decision["supporting_skills"], *decision["risk_review_skills"]]


class MarketingRoutingTests(unittest.TestCase):
    def test_marketing_requests_are_owned_by_shadow_marketing(self):
        for prompt in MARKETING:
            with self.subTest(prompt=prompt):
                self.assertEqual(route(prompt)[0], "shadow-marketing")

    def test_lookalikes_do_not_activate_it(self):
        for prompt in NOT_MARKETING:
            with self.subTest(prompt=prompt):
                self.assertNotIn("shadow-marketing", route(prompt))


if __name__ == "__main__":
    unittest.main()

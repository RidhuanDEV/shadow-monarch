import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import appsec_control_verifier as verifier  # noqa: E402


class AppsecControlVerifierTests(unittest.TestCase):
    def test_evidence_and_policy(self):
        def check(ips, peer):
            return verifier.check_ssrf_url("https://partner.example/", {"partner.example"}, ips, peer)
        good = "93.184.216.34"
        self.assertTrue(check([good], good)["passed"])
        self.assertIn("INCOMPLETE_DNS_EVIDENCE", check([], good)["errors"])
        self.assertIn("BLOCK_PEER_MISMATCH", check([good], "8.8.8.8")["errors"])
        for ip in ("224.0.0.1", "fe90::1", "ff02::1", "::ffff:10.0.0.1"):
            self.assertFalse(check([ip], ip)["passed"])

    def test_csp(self):
        def check(policy):
            return verifier.check_security_headers({
                "Strict-Transport-Security": "max-age=31536000", "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "object-src 'none'; " + policy})["passed"]
        ok = "frame-ancestors 'none'; default-src 'self'"
        self.assertTrue(check(ok))
        self.assertTrue(check(ok + "; script-src 'unsafe-inline' 'nonce-MDEyMzQ1Njc4OWFiY2RlZg=='"))
        for bad in ("; script-src 'unsafe-inline'", "; script-src 'nonce-a'", "; script-src-attr 'unsafe-inline'",
                    "; script-src *; script-src 'none'", "; script-src 'sha256-AQ=='"):
            self.assertFalse(check(ok + bad))
        self.assertFalse(check("frame-ancestors *; default-src 'self'"))

    def test_self_test_probes(self) -> None:
        res = verifier.run_self_test()
        self.assertTrue(res["all_passed"], f"Self-test failures: {res}")
        self.assertEqual(res["total_probes"], 7)

    def test_ssrf_blocks_hex_and_cgnat_and_userinfo(self) -> None:
        for bad_url in [
            "https://0x7f000001/admin",
            "https://100.64.0.1/internal",
            "https://admin:pass@partner.example/hook",
            "https://metadata.google.internal/computeMetadata/v1/",
        ]:
            res = verifier.check_ssrf_url(bad_url)
            self.assertFalse(res["passed"], f"Expected SSRF block for {bad_url}")

    def test_cors_exact_origin_without_vary_emits_warning_not_error(self) -> None:
        res = verifier.check_security_headers(
            {
                "Strict-Transport-Security": "max-age=31536000",
                "Content-Security-Policy": "default-src 'self'; object-src 'none'; frame-ancestors 'none'",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Access-Control-Allow-Origin": "https://portal.example.com",
            }
        )
        self.assertTrue(res["passed"])
        self.assertTrue(any("Vary: Origin" in w for w in res["warnings"]))


if __name__ == "__main__":
    unittest.main()

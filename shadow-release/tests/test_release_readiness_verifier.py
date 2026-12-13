import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import release_readiness_verifier as rrv


class ReleaseReadinessVerifierTests(unittest.TestCase):
    def test_self_test_probes(self) -> None:
        report = rrv.run_self_test()
        self.assertTrue(report["all_passed"], report)
        self.assertEqual(report["total_probes"], 7)

    def test_major_bump_with_breaking_changes_passes(self) -> None:
        m = {
            "version": "2.0.0",
            "previous_version": "1.9.4",
            "has_breaking_changes": True,
            "artifact_ref": "app@sha256:" + "a"*64,
            "rollback_ref": "app@sha256:" + "b"*64,
            "gates": {
                "quality_and_tests_passed": True,
                "security_audit_passed": True,
                "staging_uat_passed": True,
                "backup_or_recovery_point_verified": True,
                "env_parity_verified": True,
                "rollback_command_tested": True,
                "sbom_and_provenance_verified": True,
            },
        }
        m["artifact_kind"] = "oci"
        m["release_sha"] = "c"*40
        m["receipts"] = {k: dict(status="PASS", evidence=k, release_sha=m["release_sha"],
                                artifact_ref=m["artifact_ref"], rollback_ref=m["rollback_ref"]) for k in m["gates"]}
        self.assertEqual(rrv.check_release_manifest(m), [])
        for changed in (dict(release_sha="f"*40), dict(artifact_ref="app:stable"), dict(receipts={})):
            self.assertTrue(rrv.check_release_manifest({**m, **changed}))
        canary = dict(enabled=True, bucketing="deterministic_hash", samples=0,
                      abort_thresholds=dict(min_samples=1, max_5xx_delta_pct=1, window_seconds=30))
        self.assertEqual(rrv.check_release_manifest(dict(m, canary=canary))[0]["code"], "HOLD_INCONCLUSIVE")

        canary.update(samples=3, control_samples=3, control="stable", cohort="new", elapsed_seconds=31,
                      observed_5xx_delta_pct=0.5)
        self.assertEqual(rrv.check_release_manifest(dict(m, canary=canary)), [])
        canary["observed_5xx_delta_pct"] = 2
        self.assertEqual(rrv.check_release_manifest(dict(m, canary=canary))[0]["code"], "CANARY_ABORT")
        canary["abort_thresholds"]["max_5xx_delta_pct"] = "1"
        self.assertTrue(rrv.check_release_manifest(dict(m, canary=canary)))
        m["receipts"]["staging_uat_passed"]["expires_at"] = "2000-01-01T00:00:00Z"
        self.assertEqual(rrv.check_release_manifest(m)[0]["code"], "STALE_OR_MISMATCHED_EVIDENCE")

    def test_semver(self):
        parse = rrv._parse_semver
        self.assertLess(parse("1.2.0-rc.1"), parse("1.2.0"))
        self.assertLess(parse("1.2.0-2"), parse("1.2.0-10"))
        self.assertEqual(parse("1.2.0+1"), parse("1.2.0+2"))
        for bad in ("01.0.0", "1.0.0-01", "1.0.0-a..b"):
            self.assertIsNone(parse(bad))


if __name__ == "__main__":
    unittest.main()

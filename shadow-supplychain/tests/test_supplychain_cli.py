import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

GATE = Path(__file__).resolve().parents[1] / "scripts/supplychain_sbom_gate.py"
sys.path.insert(0, str(GATE.parent))
import supplychain_sbom_gate as gate

TODAY = date(2026, 11, 19)


class SupplychainCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.artifact = self.root / "build"
        self.artifact.write_bytes(b"fixture")
        pkg = {"ecosystem": "npm", "name": "my-facade", "version": "2", "scope": "runtime"}
        self.manifest = {"lockfile_synced": True, "lockfile_packages": [pkg.copy()], "sbom_components": [pkg.copy()]}
        policy = {"issuer": "ci-issuer", "builder_id": "org/build", "build_type": "release", "verifier": "ci-wrapper"}
        self.policy = {"platform": "linux", "trusted_builds": [policy]}
        self.receipt = {**policy, "status": "VERIFIED", "subject_sha256": hashlib.sha256(b"fixture").hexdigest()}

        source = dict(source_repository="fixture", source_revision="f"*40, platform="linux",
                      external_parameters={}, lockfile_sha256="b"*64, sbom_sha256="c"*64)
        self.policy.update(source)
        self.receipt.update(source, normalized_sha256=gate.inventory_digest(self.manifest))

    def approve(self):
        item = self.manifest["waivers"][0]
        item.update(owner="fixture", scope="runtime", authority="team", reason="reviewed",
                    signed_approval_ref="ref", compensating_control="scope limited", subject_sha256=self.receipt["subject_sha256"], purl="pkg:npm/my-facade@2")
        self.receipt["waiver_approvals"] = [dict(item, revoked=False, status="AUTHORIZED")]

    def test_subject_binding(self):
        self.assertEqual(self.check("PASS")["eligibility"], "SUPPLYCHAIN_ELIGIBLE")
        for field, value in (("sbom_sha256", "a"*64), ("source_revision", "a"*40),
                             ("external_parameters", {"unapproved": True})):
            old = self.receipt[field]
            self.receipt[field] = value
            self.check("FAIL")
            self.receipt[field] = old
        self.manifest["waivers"] = [dict(cve_id="TEST-1", expires_on="2026-11-19")]
        self.check("INCOMPLETE")
        self.approve()
        self.check("PASS")
        self.receipt["waiver_approvals"][0]["revoked"] = True
        self.check("FAIL")

    def check(self, expected, *, receipt=True, as_of=None, today=TODAY):
        for name, data in (("manifest", self.manifest), ("policy", self.policy), ("receipt", self.receipt)):
            (self.root / name).write_text(json.dumps(data), encoding="utf8")
        args = ["--verify", str(self.root/"manifest"), "--artifact", str(self.artifact), "--policy", str(self.root/"policy")]
        if as_of:
            args += ["--as-of-date", as_of]
        if receipt:
            args += ["--receipt", str(self.root/"receipt")]
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = gate.main(args, today=today)
        output = json.loads(stream.getvalue())
        self.assertEqual(output["status"], expected, output)
        self.assertEqual(code, 0 if expected == "PASS" else 1)
        self.assertEqual(output["valid"], expected == "PASS")
        return output

    def test_exact_artifact_and_trusted_build(self):
        self.assertEqual(self.check("PASS")["provenance_status"], "VERIFIED_RECEIPT")
        self.artifact.write_bytes(b"same filename, different artifact")
        self.check("FAIL")

    def test_wrong_issuer_builder_combination(self):
        self.policy["trusted_builds"].append(dict(self.policy["trusted_builds"][0], issuer="other", builder_id="other"))
        self.receipt["issuer"] = "other"
        self.check("FAIL")

    def test_offline_and_untrusted_declarations(self):
        self.manifest["provenance"] = {"signer_verified": True}
        self.check("INCOMPLETE", receipt=False)
        self.receipt["status"] = "OFFLINE"
        self.check("INCOMPLETE")
        self.manifest["provenance"]["signer_verified"] = "false"
        self.check("FAIL")

    def test_platform_exclusion_and_ecosystem_identity(self):
        pkg = {"ecosystem": "npm", "name": "native", "version": "1", "scope": "optional", "platforms": ["darwin"]}
        self.manifest["lockfile_packages"].append(pkg)
        self.receipt["normalized_sha256"] = gate.inventory_digest(self.manifest)
        self.assertEqual(len(self.check("PASS")["platform_exclusions"]), 1)
        self.manifest["sbom_components"][0]["ecosystem"] = "pypi"
        self.check("FAIL")

    def test_waiver_uses_the_clock_not_the_manifest(self):
        self.manifest["waivers"] = [{"cve_id": "TEST-1", "expires_on": "2026-11-19"}]
        self.approve()
        self.manifest["as_of_date"] = "2000-01-01"
        output = self.check("PASS")
        self.assertEqual((output["assessment_date"], output["assessment_mode"]), ("2026-11-19", "CURRENT"))
        self.check("FAIL", today=date(2026, 11, 20))
        self.check("PASS", today=date(2026, 11, 18))

    def test_a_past_date_cannot_revive_an_expired_waiver(self):
        self.manifest["waivers"] = [{"cve_id": "TEST-1", "expires_on": "2026-11-18"}]
        self.approve()
        self.check("FAIL")
        output = self.check("ANALYSIS_ONLY", as_of="2026-11-18")
        self.assertEqual(output["assessment_mode"], "HISTORICAL_ANALYSIS")
        self.check("FAIL", as_of="2026-11-19")
        self.manifest["waivers"][0]["expires_on"] = "2026-11-25"
        self.approve()
        self.assertEqual(self.check("PASS", as_of="2026-11-25")["assessment_mode"], "CURRENT")
        self.check("FAIL", as_of="2026-11-26")
        self.manifest["lockfile_synced"] = False
        self.check("FAIL", as_of="2026-11-01")

    def test_default_clock_is_today_in_utc(self):
        self.manifest["waivers"] = [{"cve_id": "TEST-1", "expires_on": "2020-01-01"}]
        self.approve()
        self.check("FAIL", today=None)
        self.manifest["waivers"][0]["expires_on"] = "9999-12-31"
        self.approve()
        self.check("PASS", today=None)

    def test_waiver_dates_and_fields_fail_closed(self):
        for waiver in ({"cve_id": "T"}, {"cve_id": "", "expires_on": "2027-01-01"}, {"cve_id": "T", "expires_on": "2026-02-30"},
                       {"cve_id": "T", "expires_on": "20270101"}, {"cve_id": "T", "expires_on": None}, {"cve_id": "T", "expires_on": 1}, 1,
                       {"cve_id": "T", "expires_on": "2027-01-01", "expires_at": "2027-01-02"}):
            with self.subTest(waiver=waiver):
                self.manifest["waivers"] = [waiver]
                self.check("FAIL")
        self.manifest["waivers"] = [{"cve_id": "T", "expires_at": "2027-01-01"}]
        self.approve()
        self.check("PASS")
        self.manifest["waivers"] = {}
        self.check("FAIL")
        for bad in ("yesterday", "2026-13-01", ""):
            self.manifest["waivers"] = []
            if bad:
                self.check("INCOMPLETE", as_of=bad)
        self.assertEqual(gate.verify_supplychain_manifest({**self.manifest, "waivers": [{"cve_id": "T", "expires_on": "2027-01-01"}]})["status"], "INCOMPLETE")

    def test_pins_must_be_complete(self):
        good = "actions/checkout@" + "a" * 40
        for action, status in ((good, "PASS"), (good[:-1], "FAIL"), (good + "a", "FAIL"), ("actions/checkout@v4", "FAIL"), ("", "FAIL")):
            self.manifest["ci_actions"] = [action]
            self.check(status)
        self.manifest["ci_actions"] = good
        self.check("FAIL")
        del self.manifest["ci_actions"]
        for image, status in (("node@sha256:" + "a" * 64, "PASS"), ("node@sha256:" + "a" * 63, "FAIL"), ("node:22", "FAIL"), (None, "FAIL")):
            self.manifest["container_base"] = image
            self.check(status)

    def test_receipt_states_and_digest(self):
        for changes in ({"status": "FAILED"}, {"status": None}, {"subject_sha256": "0" * 64}, {"subject_sha256": None},
                        {"issuer": " ci-issuer"}, {"verifier": "other"}, {"build_type": "other"}, {"builder_id": ""}):
            with self.subTest(changes=changes):
                original = dict(self.receipt)
                self.receipt.update(changes)
                self.check("FAIL")
                self.receipt = original
        for status in ("OFFLINE", "NOT_RUN"):
            self.receipt["status"] = status
            self.assertEqual(self.check("INCOMPLETE")["provenance_status"], "UNVERIFIED")
        self.receipt = ["VERIFIED"]
        self.check("FAIL")

    def test_digest_argument_is_checked(self):
        rule = self.policy["trusted_builds"][0]
        for digest in ("A" * 64, "a" * 63, "g" * 64, 5):
            result = gate.verify_supplychain_manifest(self.manifest, policy=self.policy, artifact_digest=digest,
                                                      receipt={**rule, "status": "VERIFIED", "subject_sha256": digest}, as_of="2026-11-19")
            self.assertEqual(result["status"], "FAIL")
        for missing in ({"policy": None}, {"receipt": None}, {"artifact_digest": None}):
            arguments = {"policy": self.policy, "receipt": {**self.receipt}, "artifact_digest": self.receipt["subject_sha256"], **missing}
            self.assertEqual(gate.verify_supplychain_manifest(self.manifest, **arguments)["status"], "INCOMPLETE")

    def test_policy_shape(self):
        for trusted in (None, [], {}, ["x"], [{}]):
            self.policy["trusted_builds"] = trusted
            self.check("FAIL")
        for policy in ([], "x"):
            self.policy = policy
            self.check("FAIL")

    def test_inventory_rules(self):
        base = self.manifest["lockfile_packages"][0]
        for rows in ([], {}, [{**base, "name": ""}], [{**base, "version": None}], [{**base, "scope": "peer"}], [{**base, "platforms": "linux"}]):
            with self.subTest(rows=rows):
                self.manifest["lockfile_packages"] = rows
                self.check("FAIL")
        # Only an optional package whose declared platforms exclude this one may be left out.
        native = {"ecosystem": "npm", "name": "native", "version": "1", "scope": "optional", "platforms": ["darwin"]}
        for changes, status in (({}, "PASS"), ({"platforms": ["linux"]}, "FAIL"), ({"platforms": []}, "FAIL"), ({"scope": "runtime"}, "FAIL")):
            self.manifest["lockfile_packages"] = [base, {**native, **changes}]
            self.receipt["normalized_sha256"] = gate.inventory_digest(self.manifest)
            self.check(status)
        self.manifest["lockfile_packages"] = [base, native]
        del self.policy["platform"]
        self.check("FAIL")
        self.policy["platform"] = ""
        self.check("FAIL")

    def test_lookalike_names(self):
        for name, status in (("expres", "FAIL"), ("expresss", "FAIL"), ("exprass", "FAIL"), ("@scope/1odash", "FAIL"),
                             ("express", "PASS"), ("exprss-x", "PASS"), ("lo-dashy", "PASS"), ("xepress", "PASS")):
            with self.subTest(name=name):
                for key in ("lockfile_packages", "sbom_components"):
                    self.manifest[key] = [{"ecosystem": "npm", "name": name, "version": "1"}]
                self.receipt["normalized_sha256"] = gate.inventory_digest(self.manifest)
                self.check(status)

    def test_declared_provenance_and_manifest_shape(self):
        for provenance, status in (({"signer_verified": True}, "PASS"), ({}, "PASS"), ({"signer_verified": False}, "FAIL"), ([], "FAIL")):
            self.manifest["provenance"] = provenance
            self.check(status)
        for value in ([], "x", None):
            self.assertEqual(gate.verify_supplychain_manifest(value)["status"], "FAIL")

    def test_cli_edges(self):
        run = lambda *args: subprocess.run([sys.executable, "-B", str(GATE), *args], capture_output=True, text=True, check=False)
        report = json.loads(run("--self-test").stdout)
        self.assertEqual((report["total_probes"], report["failed"], report["all_passed"]), (7, 0, True))
        self.assertTrue(all(item["passed"] for item in report["results"]))
        self.assertEqual(run().returncode, 0)
        missing = run("--verify", str(self.root / "absent"))
        self.assertEqual((missing.returncode, json.loads(missing.stdout)["valid"]), (1, False))
        (self.root / "manifest").write_text(json.dumps(self.manifest), encoding="utf8")
        out = self.root / "out.json"
        run("--verify", str(self.root / "manifest"), "--out", str(out))
        self.assertEqual(json.loads(out.read_text())["status"], "INCOMPLETE")

    def test_malformed_rows_and_typed_flag(self):
        self.manifest["lockfile_packages"].append(None)
        self.check("FAIL")
        self.manifest["lockfile_packages"].pop()
        self.manifest["lockfile_synced"] = "true"
        self.check("FAIL")


if __name__ == "__main__":
    unittest.main()

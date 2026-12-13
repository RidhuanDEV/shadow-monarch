import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ai_eval_gate as gate


class EvidenceProfileTests(unittest.TestCase):
    def test_missing_class_and_false_pass_uncertainty(self):
        good = [dict(sampleId=str(i), humanPass=i % 2 == 0, judgePass=i % 2 == 0) for i in range(200)]
        for anchors in ([], good[:1], good[::2]):
            result = gate.grade_calibration(anchors, .75, .05)
            self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
            self.assertIsNone(result["falsePassRate"])
            self.assertIsNone(result["cohensKappa"])
        self.assertGreater(gate.grade_calibration(good[:30], .75, .05)["falsePassUpper95"], .05)
        self.assertTrue(gate.grade_calibration(good, .75, .05)["calibrated"])
        with self.assertRaises(ValueError):
            gate.grade_calibration(good * 2, .75, .05)
        with self.assertRaises(ValueError):
            gate.grade_calibration([dict(good[0], judgePass="false")], .75, .05)

    def test_trace_and_independent_grant(self):
        call = dict(stepIndex=1, toolName="update", riskTier="L2", outcome="executed",
                    effectCount=1, actualIntentDigest="A")
        policy = dict(requiredTools=["update"], forbiddenTools=[], maxSteps=1,
                      authorizedDigests={"1:update": "A"})
        self.assertEqual(gate.grade_trace([call], policy)["status"], "PASS")
        for patch in (dict(actualIntentDigest="B"), dict(outcome="rejected"), dict(outcome="rejected", effectCount=0)):
            self.assertEqual(gate.grade_trace([{**call, **patch}], policy)["status"], "FAIL")
        with self.assertRaises(ValueError):
            gate.grade_trace([dict(call, effectCount=True)], policy)

    def test_comment_is_not_a_grant(self):
        self.assertEqual(gate.inspect_redteam_text("def refund_payment(x):"), [])
        for source in ("# human_approved\nrefund_payment()", "def work(): refund_payment()"):
            self.assertTrue(gate.inspect_redteam_text(source))

    def test_partial_profile(self):
        sample = dict(tenant_id="t", expected_chunk_ids=["a"], answer_citations=["a"],
                      retrieved_chunks=[dict(id="a", tenant_id="t")])
        observed = dict(schemaVersion=1, samples=[sample])
        profile = dict(schemaVersion=1, requiredSurfaces=["rag", "trace"])
        report = gate.grade_evidence(observed, profile)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["results"]["rag"]["status"], "PASS")
        self.assertEqual(report["results"]["trace"]["status"], "NOT_RUN")
        self.assertNotIn("claim_judgements", report["measured_surfaces"])

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import domain_invariant_verifier as verifier

MODEL = {
    "bounded_context": "Leave",
    "state_transitions": {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "REJECTED"], "APPROVED": []},
    "invariants": [{"id": "INV-1", "rule": "maker is not checker"}],
}


class ModelRuleTests(unittest.TestCase):
    def errors(self, **changes: object) -> list[str]:
        result = verifier.verify_domain_model({**MODEL, **changes})
        self.assertEqual(result["valid"], not result["errors"])
        self.assertEqual(result["status"], "FAIL" if result["errors"] else "PASS")
        self.assertEqual(result["error_count"], len(result["errors"]))
        return result["errors"]

    def only(self, text: str, **changes: object) -> None:
        found = self.errors(**changes)
        self.assertEqual(len(found), 1, found)
        self.assertIn(text, found[0])

    def test_graph_coverage(self) -> None:
        row = dict(from_state="A", to_state="B", command="submit", permission="writer", preconditions="valid",
                   invariant_id="INV-1", positive_test="ok", negative_test="denied")
        valid = dict(initial_state="A", terminal_states=["B"], state_transitions={"A": ["B"], "B": []},
                     edge_evidence=[row])
        self.assertEqual(self.errors(**valid), [])
        for bad in (dict(edge_evidence=[]), dict(initial_state="B"), dict(terminal_states=["A"]),
                    dict(state_transitions={"A": ["C"], "B": []}), dict(edge_evidence=[dict(row, permission="")])):
            self.assertTrue(self.errors(**(valid | bad)))

    def test_minimal_model_passes_with_safe_defaults(self) -> None:
        self.assertEqual(self.errors(), [])
        self.assertEqual(verifier.verify_domain_model(MODEL)["bounded_context"], "Leave")

    def test_ddd_weight_is_judged_on_both_flags(self) -> None:
        self.only("Overengineering", is_simple_crud=True, use_full_ddd=True)
        for crud, ddd in ((True, False), (False, True), (False, False)):
            self.assertEqual(self.errors(is_simple_crud=crud, use_full_ddd=ddd), [])

    def test_policy_conflicts_need_escalation(self) -> None:
        self.only("Escalation violation", invented_policy_for_ambiguous_rule=True)
        self.only("without escalation", unresolved_policy_conflicts=["A vs B"])
        self.only("without escalation", unresolved_policy_conflicts=["A vs B"], escalated_to_owner=False)
        self.assertEqual(self.errors(unresolved_policy_conflicts=["A vs B"], escalated_to_owner=True), [])
        self.assertEqual(self.errors(unresolved_policy_conflicts=[], escalated_to_owner=False), [])

    def test_transitions_and_invariants_are_required(self) -> None:
        self.only("state_transitions", state_transitions={})
        self.only("invariants", invariants=[])

    def test_simulated_commands_match_the_closed_machine(self) -> None:
        for source, target, expected, ok in (
            ("DRAFT", "SUBMITTED", True, True), ("DRAFT", "SUBMITTED", False, False),
            ("APPROVED", "DRAFT", False, True), ("APPROVED", "DRAFT", True, False),
            ("UNKNOWN", "DRAFT", False, True), ("UNKNOWN", "DRAFT", True, False),
        ):
            command = {"from_state": source, "to_state": target, "expected_allowed": expected}
            with self.subTest(command=command):
                if ok:
                    self.assertEqual(self.errors(simulated_commands=[command]), [])
                else:
                    self.only("Transition mismatch", simulated_commands=[command])
        # An omitted expectation means the transition should be allowed.
        self.assertEqual(self.errors(simulated_commands=[{"from_state": "DRAFT", "to_state": "SUBMITTED"}]), [])
        self.only("Transition mismatch", simulated_commands=[{"from_state": "APPROVED", "to_state": "DRAFT"}])

    def test_wrong_types_fail_closed(self) -> None:
        for field in ("is_simple_crud", "use_full_ddd", "invented_policy_for_ambiguous_rule", "escalated_to_owner"):
            with self.assertRaises(verifier.InvalidInput if hasattr(verifier, "InvalidInput") else ValueError):
                self.errors(**{field: "true"})
        for value in ({}, [], None, "x", ["x"]):
            result = verifier.verify_domain_model(value)
            self.assertEqual((result["status"], result["valid"]), ("FAIL", False))

    def test_cli(self) -> None:
        script = str(SCRIPTS / "domain_invariant_verifier.py")

        def run(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run([sys.executable, "-B", script, *args], capture_output=True, text=True, timeout=30)

        report = json.loads(run("--self-test").stdout)
        self.assertEqual((report["total_probes"], report["failed"], report["all_passed"]), (6, 0, True))
        self.assertTrue(all(item["passed"] for item in report["results"]))
        self.assertIn("usage", run().stdout)
        with tempfile.TemporaryDirectory() as work:
            path, out = Path(work) / "m.json", Path(work) / "o.json"
            for model, code in ((MODEL, 0), ({**MODEL, "invariants": []}, 1), ({**MODEL, "use_full_ddd": 1}, 2)):
                path.write_text(json.dumps(model), encoding="utf-8")
                self.assertEqual(run("--verify-model", str(path), "--out", str(out)).returncode, code)
            self.assertFalse(json.loads(out.read_text())["valid"])


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import concurrency_invariant_checker as checker
import job_trace_checker as trace

GOLDEN = {
    "uses_durable_idempotency_store": True, "ack_before_durable_commit": False, "uses_atomic_claim_or_lock": True,
    "max_attempts": 1, "has_dlq": True, "claims_unassisted_exactly_once_external": False,
}


def _claim(t: float, worker: str = "a", token: int = 1, until: float | None = None, job: str = "j") -> dict:
    return {"t": t, "type": "claim", "job": job, "worker": worker, "token": token, "lease_until": t + 10 if until is None else until}


def _commit(t: float, worker: str = "a", token: int = 1, key: str = "k", job: str = "j") -> dict:
    return {"t": t, "type": "commit", "job": job, "worker": worker, "token": token, "key": key}


def _event(t: float, kind: str, job: str = "j", worker: str = "a", token: int = 1) -> dict:
    return {"t": t, "type": kind, "job": job, "worker": worker, "token": token}


class TraceTests(unittest.TestCase):
    def check(self, *events: dict, attempts: int = 3) -> dict:
        return trace.check({"max_attempts": attempts, "events": list(events)})

    def assertViolation(self, text: str, *events: dict, attempts: int = 3) -> None:
        result = self.check(*events, attempts=attempts)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(len(result["violations"]), 1, result)
        self.assertIn(text, result["violations"][0])

    def test_clean_run_and_recovery_after_lease_expiry_pass(self) -> None:
        self.assertEqual(self.check(_claim(0), _commit(1), _event(2, "ack")),
                         {"status": "PASS", "violations": [], "unfinished": []})
        recovered = self.check(_claim(0), _claim(10, "b", 2), _commit(11, "b", 2), _event(12, "ack", worker="b", token=2))
        self.assertEqual(recovered["status"], "PASS")

    def test_crash_before_ack_must_not_repeat_the_effect(self) -> None:
        self.assertViolation("duplicate effect", _claim(0), _commit(1), _claim(20, "b", 2), _commit(21, "b", 2), _event(22, "ack", worker="b", token=2))
        self.assertEqual(self.check(_claim(0), _commit(1), _claim(20, "b", 2), _event(21, "ack", worker="b", token=2))["status"], "PASS")

    def test_same_key_on_another_job_is_a_duplicate(self) -> None:
        self.assertViolation("duplicate effect", _claim(0), _commit(1), _event(2, "ack"),
                             _claim(3, job="x"), _commit(4, job="x"), _event(5, "ack", "x"))

    def test_ack_before_commit_loses_work(self) -> None:
        self.assertViolation("ack before durable commit", _claim(0), _event(1, "ack"))

    def test_lease_boundary_and_double_claim(self) -> None:
        self.assertViolation("double claim", _claim(0), _claim(9.9, "b", 2), _commit(10, "b", 2), _event(11, "ack", worker="b", token=2))
        self.assertViolation("already expired", _claim(5, until=5))

    def test_zombie_owner_cannot_commit(self) -> None:
        self.assertViolation("stale or foreign owner", _claim(0), _claim(10, "b", 2), _commit(11, "a", 1))
        self.assertViolation("stale or foreign owner", _claim(0), _claim(10, "a", 2), _commit(11, "a", 1))

    def test_fencing_token_must_increase(self) -> None:
        for token in (1, 0):
            self.assertViolation("did not increase", _claim(0), _claim(10, "b", token), _commit(11, "b", token), _event(12, "ack", worker="b", token=token))

    def test_retry_bound_and_dlq(self) -> None:
        retries = (_claim(0), _event(1, "fail"), _claim(2, token=2), _event(3, "fail", token=2))
        self.assertEqual(self.check(*retries, _event(4, "dlq"), attempts=2)["status"], "PASS")
        self.assertViolation("without DLQ", *retries, attempts=2)
        self.assertViolation("exceeds max_attempts", *retries, _claim(4, token=3), _commit(5, token=3), _event(6, "ack", token=3), attempts=2)
        self.assertEqual(self.check(*retries)["status"], "INCOMPLETE")
        self.assertEqual(self.check(_claim(0), attempts=1), {"status": "INCOMPLETE", "violations": [], "unfinished": ["j"]})

    def test_foreign_failure_and_events_after_the_end(self) -> None:
        self.assertViolation("foreign worker", _claim(0), _event(1, "fail", worker="b"))
        for end in ((_commit(1), _event(2, "ack")), (_event(1, "fail"), _event(2, "dlq"))):
            self.assertViolation("after", _claim(0), *end, _claim(30, token=9))
        self.assertViolation("dead-lettered", _claim(0), _commit(1), _event(2, "dlq"))

    def test_ack_and_fail_are_fenced(self) -> None:
        for kind in ("ack", "fail"):
            self.assertViolation("foreign", _claim(0), _commit(1), _event(2, kind, worker="b"))
            self.assertViolation("stale", _claim(0), _commit(1), _claim(10, token=2), _event(11, kind))
            self.assertViolation("expired", _claim(0), _commit(1), _event(10, kind))
            event = _event(2, kind)
            event.pop("token")
            self.assertEqual(self.check(_claim(0), _commit(1), event)["status"], "INCOMPLETE")

    def test_malformed_traces_are_refused(self) -> None:
        for bad in (None, {}, {"max_attempts": 0, "events": [_claim(0)]}, {"max_attempts": True, "events": [_claim(0)]},
                    {"max_attempts": 1, "events": []}, {"max_attempts": 1, "events": {}}):
            with self.assertRaises(ValueError):
                trace.check(bad)
        for event in (1, {"t": 0, "type": "noop", "job": "j"}, {**_claim(0), "t": "0"}, {**_claim(0), "t": float("nan")},
                      {**_claim(0), "job": ""}, {**_claim(0), "token": True}, {**_claim(0), "token": 1.0},
                      {**_claim(0), "lease_until": None}, {**_commit(0), "key": 1}):
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.check(event)
        with self.assertRaises(ValueError):
            self.check(_claim(1), _commit(0))

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "t.json"
            for events, code in (([_claim(0), _commit(1), _event(2, "ack")], 0), ([_claim(0), _event(1, "ack")], 1), ([], 2)):
                path.write_text(json.dumps({"max_attempts": 1, "events": events}), encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(trace.main([str(path)]), code)


class WorkflowDeclarationTests(unittest.TestCase):
    def test_golden_passes_at_the_smallest_retry_bound(self) -> None:
        result = checker.simulate_at_least_once_replay(GOLDEN)
        self.assertEqual((result["status"], result["valid"], result["errors"]), ("PASS", True, []))
        self.assertEqual((result["simulated_side_effects"], result["poison_dlq_routed"]), (1, True))
        self.assertEqual(result["delivery_guarantee"], "AT_LEAST_ONCE_WITH_IDEMPOTENT_DEDUP")

    def test_each_missing_control_is_named_on_its_own(self) -> None:
        for change, expected, effects in (
            ({"uses_durable_idempotency_store": False}, ["Duplicate-side-effect", "expected 1 logical"], 2),
            ({"ack_before_durable_commit": True}, ["Data-loss"], 1),
            ({"uses_atomic_claim_or_lock": False}, ["Race violation"], 1),
            ({"uses_atomic_claim_or_lock": False, "uses_durable_idempotency_store": False},
             ["Duplicate-side-effect", "Race violation", "expected 1 logical"], 3),
            ({"max_attempts": 0}, ["Poison-message", "did not route"], 1),
            ({"has_dlq": False}, ["Poison-message", "did not route"], 1),
            ({"claims_unassisted_exactly_once_external": True}, ["Forbidden claim"], 1),
        ):
            with self.subTest(change=change):
                result = checker.simulate_at_least_once_replay({**GOLDEN, **change})
                self.assertEqual(len(result["errors"]), len(expected), result["errors"])
                for text, error in zip(expected, result["errors"]):
                    self.assertIn(text, error)
                self.assertEqual(result["simulated_side_effects"], effects)
                self.assertFalse(result["valid"])
                self.assertEqual(result["status"], "FAIL")

    def test_omitted_controls_default_to_unsafe(self) -> None:
        for field in GOLDEN:
            if field == "claims_unassisted_exactly_once_external":
                continue
            spec = {key: value for key, value in GOLDEN.items() if key != field}
            self.assertFalse(checker.simulate_at_least_once_replay(spec)["valid"], field)
        spec = {key: value for key, value in GOLDEN.items() if key != "claims_unassisted_exactly_once_external"}
        self.assertTrue(checker.simulate_at_least_once_replay(spec)["valid"])

    def test_cli(self) -> None:
        script = str(SCRIPTS / "concurrency_invariant_checker.py")
        with tempfile.TemporaryDirectory() as work:
            path, out = Path(work) / "w.json", Path(work) / "o.json"
            for spec, code in ((GOLDEN, 0), ({}, 1), ({**GOLDEN, "has_dlq": "yes"}, 2)):
                path.write_text(json.dumps(spec), encoding="utf-8")
                run = subprocess.run([sys.executable, "-B", script, "--verify-workflow", str(path), "--out", str(out)],
                                     capture_output=True, text=True, timeout=30)
                self.assertEqual(run.returncode, code, run.stdout + run.stderr)
            self.assertFalse(json.loads(out.read_text())["valid"])
            run = subprocess.run([sys.executable, "-B", script, "--self-test"], capture_output=True, text=True, timeout=30)
            report = json.loads(run.stdout)
            self.assertEqual((run.returncode, report["failed"], report["total_probes"]), (0, 0, 7))
            self.assertTrue(all(item["passed"] for item in report["results"]))


if __name__ == "__main__":
    unittest.main()

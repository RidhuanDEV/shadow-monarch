from __future__ import annotations

import base64
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import reconcile_unknown as reconcile
import webhook_inbox as inbox

NOW = 1_800_000_000
IDENTITY = {k: k + "-1" for k in inbox.IDENTITY}
EVENT = {**IDENTITY, "event_id": "evt-1", "amount_minor": 1000, "currency": "IDR", "state": "SETTLED"}
BODY = json.dumps(EVENT, indent=2).encode()


def _delivery(secret: str = "current", timestamp: int = NOW, body: bytes | None = None, **changes: object) -> dict[str, object]:
    if body is None:
        body = json.dumps(EVENT | {k: changes.pop(k) for k in EVENT if k in changes}, indent=2).encode()
    return {"body_b64": base64.b64encode(body).decode(), "timestamp": timestamp,
            "signature": inbox.sign(secret, timestamp, body), **changes}


def _local(state: str = "PENDING", processed: list[str] | None = None, **order: object) -> dict[str, object]:
    return {"order": {**IDENTITY, "state": state, "amount_minor": 1000, "currency": "IDR", **order},
            "processed_event_ids": processed or []}


class WebhookTests(unittest.TestCase):
    def decide(self, delivery: object, local: object = None, secrets: list[str] | None = None, now: int = NOW) -> str:
        return inbox.decide(delivery, _local() if local is None else local,
                            ["current", "previous"] if secrets is None else secrets, now)

    def test_valid_delivery_is_stored_for_both_rotation_secrets(self) -> None:
        for secret in ("current", "previous"):
            self.assertEqual(self.decide(_delivery(secret)), "STORE_IN_INBOX_THEN_200")

    def test_signature_covers_exact_bytes_timestamp_and_secret(self) -> None:
        reserialized = json.dumps(json.loads(BODY)).encode()
        self.assertNotEqual(reserialized, BODY)
        for changed in (
            _delivery(body_b64=base64.b64encode(reserialized).decode()),
            _delivery(timestamp=NOW) | {"timestamp": NOW + 1},
            _delivery("retired"),
            _delivery(signature=""),
            _delivery(signature=_delivery()["signature"].upper()),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(self.decide(changed), "REJECT_401_SIGNATURE")

    def test_malformed_deliveries_are_rejected_before_use(self) -> None:
        for changes in ({"body_b64": "***"}, {"body_b64": None}, {"timestamp": True}, {"timestamp": str(NOW)},
                        {"signature": None}, {"signature": "é"}):
            with self.subTest(changes=changes):
                self.assertEqual(self.decide(_delivery(**changes)), "REJECT_401_MALFORMED")

    def test_replay_window_is_inclusive_on_both_sides(self) -> None:
        for offset, expected in ((300, "STORE_IN_INBOX_THEN_200"), (-300, "STORE_IN_INBOX_THEN_200"),
                                 (301, "REJECT_401_STALE"), (-301, "REJECT_401_STALE")):
            self.assertEqual(self.decide(_delivery(), now=NOW + offset), expected)

    def test_duplicates_are_acknowledged_without_a_second_effect(self) -> None:
        local = _local("PENDING", ["evt-1"])
        self.assertEqual(self.decide(_delivery(), local), "HOLD_MISSING_DIGEST")
        local["processed_sha256"] = {"evt-1": hashlib.sha256(BODY).hexdigest()}
        self.assertEqual(self.decide(_delivery(), local), "ACK_200_DUPLICATE")
        self.assertEqual(self.decide(_delivery(state="FAILED"), local), "HOLD_EVENT_ID_COLLISION")

    def test_amount_and_currency_must_match(self) -> None:
        for delivery, local in ((_delivery(amount_minor=999), _local()), (_delivery(currency="USD"), _local()),
                                (_delivery(amount_minor=1000.0), _local()), (_delivery(), _local(amount_minor=True)),
                                (_delivery(amount_minor="1000"), _local(amount_minor="1000"))):
            self.assertEqual(self.decide(delivery, local), "HOLD_AMOUNT_MISMATCH")

    def test_out_of_order_and_conflicting_states_never_regress(self) -> None:
        for current, incoming, expected in (
            ("SETTLED", "PENDING", "ACK_200_STALE_STATE"), ("SETTLED", "SETTLED", "ACK_200_NO_CHANGE"),
            ("SETTLED", "FAILED", "HOLD_CONFLICTING_TERMINAL_STATE"), ("FAILED", "SETTLED", "HOLD_CONFLICTING_TERMINAL_STATE"),
            ("SETTLED", "REFUNDED", "STORE_IN_INBOX_THEN_200"), ("REFUNDED", "SETTLED", "ACK_200_STALE_STATE"),
        ):
            with self.subTest(current=current, incoming=incoming):
                self.assertEqual(self.decide(_delivery(state=incoming), _local(current)), expected)

    def test_signed_identity_and_transition_guards(self) -> None:
        for key in EVENT:
            self.assertEqual(self.decide(_delivery() | {key: "other"}), "HOLD_SIDECAR_MISMATCH")
        for key in IDENTITY:
            self.assertEqual(self.decide(_delivery(**{key: "other"})), "HOLD_IDENTITY_MISMATCH")
        for current in ("FAILED", "PENDING"):
            self.assertEqual(self.decide(_delivery(state="REFUNDED"), _local(current)), "HOLD_CONFLICTING_TERMINAL_STATE")
        for malformed in (b"{}", b"{", b'{"state":"FAILED",' + BODY[1:]):
            self.assertEqual(self.decide(_delivery(body=malformed)), "HOLD_INVALID_PAYLOAD")

    def test_unknown_events_are_held(self) -> None:
        for changes in ({"event_id": ""}, {"event_id": 1}, {"state": "EXPIRED"}):
            self.assertEqual(self.decide(_delivery(**changes)), "HOLD_UNKNOWN_EVENT")

    def test_missing_secret_or_local_evidence_fails_closed(self) -> None:
        for secrets in ([], [""], ["current", ""]):
            with self.assertRaises(ValueError):
                self.decide(_delivery(), secrets=secrets)
        for delivery, local in (([], _local()), (_delivery(), []), (_delivery(), {"order": {"state": "PENDING"}}),
                                (_delivery(), _local("UNKNOWN")), (_delivery(), {"order": 1, "processed_event_ids": []})):
            with self.assertRaises(ValueError):
                self.decide(delivery, local)

    def test_cli_exit_codes_and_no_secret_in_output(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            paths = [Path(work) / name for name in ("delivery.json", "local.json")]
            for delivery, env, expected in ((_delivery(), "current", 0), (_delivery("x"), "current", 1), (_delivery(), "", 2)):
                for path, data in zip(paths, (delivery, _local())):
                    path.write_text(json.dumps(data), encoding="utf-8")
                output = io.StringIO()
                with mock.patch.dict(os.environ, {"HOOK_SECRET": env}), contextlib.redirect_stdout(output):
                    code = inbox.main(["--delivery", str(paths[0]), "--local", str(paths[1]),
                                       "--secret-env", "HOOK_SECRET"], now=NOW)
                self.assertEqual(code, expected, output.getvalue())
                self.assertNotIn('"current"', output.getvalue())
            # Without an injected clock the wall clock applies, so this old delivery is stale.
            with mock.patch.dict(os.environ, {"HOOK_SECRET": "current"}), contextlib.redirect_stdout(io.StringIO()) as out:
                old = _delivery(timestamp=1_000_000_000)
                paths[0].write_text(json.dumps(old), encoding="utf-8")
                inbox.main(["--delivery", str(paths[0]), "--local", str(paths[1]), "--secret-env", "HOOK_SECRET"])
            self.assertIn("REJECT_401_STALE", out.getvalue())


class ReconcileTests(unittest.TestCase):
    BASE = {"operation_id": "txn-1", "state": "UNKNOWN"}
    DETAILS = {"account": "m", "currency": "IDR", "provider_tx_id": "t", "amount_minor": 1000}
    GUARANTEE = dict.fromkeys(("provider_guarantee_verified", "same_account", "same_key", "same_payload",
                               "same_operation", "inside_window", "retry_budget_available"), True)

    def test_replay_needs_every_guarantee(self) -> None:
        self.assertEqual(reconcile.decide({**self.BASE, "deduplication": self.GUARANTEE}), "ELIGIBLE_FOR_SAME_KEY_REPLAY")
        for key in self.GUARANTEE:
            for value in (False, None, "true", 1):
                with self.subTest(key=key, value=value):
                    record = {**self.BASE, "deduplication": {**self.GUARANTEE, key: value}}
                    self.assertEqual(reconcile.decide(record), "MANUAL_RECONCILIATION")
        self.assertEqual(reconcile.decide({**self.BASE, "deduplication": []}), "MANUAL_RECONCILIATION")

    def test_timeout_alone_never_becomes_failed(self) -> None:
        self.assertEqual(reconcile.decide(self.BASE), "MANUAL_RECONCILIATION")
        self.assertEqual(reconcile.decide({**self.BASE, "inquiry_supported": "yes"}), "MANUAL_RECONCILIATION")
        self.assertEqual(reconcile.decide({**self.BASE, "inquiry_supported": False}), "MANUAL_RECONCILIATION")
        self.assertEqual(reconcile.decide({**self.BASE, "inquiry_supported": True}), "QUERY_STATUS")

    def test_inquiry_must_be_verified_and_for_the_same_operation(self) -> None:
        good = {**self.DETAILS, "verified": True, "operation_id": "txn-1", "state": "FAILED"}
        record = {**self.BASE, **self.DETAILS}
        self.assertEqual(reconcile.decide({**record, "inquiry": good}), "RECORD_FAILED")
        self.assertEqual(reconcile.decide({**record, "inquiry": {**good, "state": "PROCESSING"}}), "KEEP_PENDING")
        for bad in ({**good, "verified": "true"}, {**good, "verified": False}, {**good, "operation_id": "x"}, [], None):
            self.assertEqual(reconcile.decide({**record, "inquiry": bad}), "MANUAL_RECONCILIATION")
        for field in ("account", "currency", "provider_tx_id"):
            blank = {**record, field: " ", "inquiry": {**good, field: " "}}
            self.assertEqual(reconcile.decide(blank), "MANUAL_RECONCILIATION")

    def test_terminal_state_is_preserved_and_bad_records_raise(self) -> None:
        for state in ("CONFIRMED", "FAILED"):
            self.assertEqual(reconcile.decide({**self.BASE, "state": state}), "PRESERVE_TERMINAL_STATE")
        for record in ([], None, {}, {"operation_id": " ", "state": "UNKNOWN"}, {"operation_id": 1, "state": "UNKNOWN"},
                       {"operation_id": "x", "state": "PENDING"}):
            with self.assertRaises(ValueError):
                reconcile.decide(record)

    def test_self_test_and_cli(self) -> None:
        self.assertEqual(reconcile.self_test(), {"passed": 27})
        script = str(SCRIPTS / "reconcile_unknown.py")

        def run(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run([sys.executable, "-B", script, *args], capture_output=True, text=True, timeout=30)

        self.assertEqual(json.loads(run("--self-test").stdout), {"passed": 27})
        self.assertEqual(run().returncode, 2)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "r.json"
            path.write_text(json.dumps(self.BASE), encoding="utf-8")
            self.assertEqual(json.loads(run("--assess", str(path)).stdout), {"next_action": "MANUAL_RECONCILIATION"})
            path.write_text("[]", encoding="utf-8")
            self.assertEqual(run("--assess", str(path)).returncode, 2)


if __name__ == "__main__":
    unittest.main()

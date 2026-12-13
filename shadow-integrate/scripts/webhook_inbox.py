"""Decide what to do with one captured webhook delivery; offline, no provider calls, no writes.

The delivery JSON holds `body_b64` (exact raw bytes), `timestamp` (unix seconds), `signature` (hex HMAC-SHA256
over '<timestamp>.<raw body>'). The signed JSON holds event_id, state, amount_minor, currency and
the identity fields below. The local order holds the same identity and value fields. Supply processed_event_ids
and processed_sha256 (event ID to raw-body digest) scoped to that account and operation. This example supports full refunds only. Adapt the signed payload to the
provider's documented scheme. Secrets come from environment variables, never from files or arguments.
"""
import argparse
import base64
import binascii
import hashlib
import hmac
import json
import os
from pathlib import Path

MAX_SKEW_SECONDS = 300
IDENTITY = ("account", "tenant_id", "order_id", "operation_id", "provider_tx_id")
STATES = ("PENDING", "SETTLED", "FAILED", "REFUNDED")
TRANSITIONS = {("PENDING", "SETTLED"), ("PENDING", "FAILED"), ("SETTLED", "REFUNDED")}


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate JSON field")
    return result


def sign(secret: str, timestamp: int, body: bytes) -> str:
    return hmac.new(secret.encode(), str(timestamp).encode() + b"." + body, hashlib.sha256).hexdigest()


def decide(delivery: object, local: object, secrets: list[str], now: int) -> str:
    if not isinstance(delivery, dict) or not isinstance(local, dict):
        raise ValueError("Expected delivery and local objects")
    if not secrets or not all(isinstance(secret, str) and secret for secret in secrets):
        raise ValueError("At least one non-empty secret is required")
    order, processed = local.get("order"), local.get("processed_event_ids")
    if not isinstance(order, dict) or order.get("state") not in STATES or not isinstance(processed, list) or not all(isinstance(i, str) and i.strip() for i in processed):
        raise ValueError("Local evidence needs order.state and processed_event_ids")
    try:
        body = base64.b64decode(delivery.get("body_b64", ""), validate=True)
    except (binascii.Error, TypeError, ValueError):
        return "REJECT_401_MALFORMED"
    timestamp, signature = delivery.get("timestamp"), delivery.get("signature")
    if type(timestamp) is not int or not isinstance(signature, str) or not signature.isascii():
        return "REJECT_401_MALFORMED"
    # Check every secret so rotation does not change timing.
    if not any([hmac.compare_digest(sign(secret, timestamp, body), signature) for secret in secrets]):
        return "REJECT_401_SIGNATURE"
    if abs(now - timestamp) > MAX_SKEW_SECONDS:
        return "REJECT_401_STALE"
    try:
        event = json.loads(body.decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        return "HOLD_INVALID_PAYLOAD"
    if not isinstance(event, dict) or set(event) != {*IDENTITY, "event_id", "state", "amount_minor", "currency"}:
        return "HOLD_INVALID_PAYLOAD"
    for key, value in event.items():
        if key in delivery and (type(delivery[key]) is not type(value) or delivery[key] != value):
            return "HOLD_SIDECAR_MISMATCH"
    if any(not isinstance(event[k], str) or not event[k].strip() or event[k] != order.get(k) for k in IDENTITY):
        return "HOLD_IDENTITY_MISMATCH"
    event_id, state = event["event_id"], event["state"]
    if not isinstance(event_id, str) or not event_id.strip() or state not in STATES:
        return "HOLD_UNKNOWN_EVENT"
    if (any(type(side.get("amount_minor")) is not int for side in (event, order))
            or event["amount_minor"] <= 0 or event["amount_minor"] != order["amount_minor"]
            or not isinstance(event["currency"], str) or not event["currency"].strip()
            or event["currency"] != order.get("currency")):
        return "HOLD_AMOUNT_MISMATCH"
    digests = local.get("processed_sha256", {})
    if not isinstance(digests, dict) or digests.keys() - set(processed):
        raise ValueError("Invalid local inbox digests")
    if event_id in processed:
        if event_id not in digests:
            return "HOLD_MISSING_DIGEST"
        if digests[event_id] != hashlib.sha256(body).hexdigest():
            return "HOLD_EVENT_ID_COLLISION"
        return "ACK_200_DUPLICATE"
    current = order["state"]
    if state == current:
        return "ACK_200_NO_CHANGE"
    if state == "PENDING" or (current, state) == ("REFUNDED", "SETTLED"):
        return "ACK_200_STALE_STATE"
    if (current, state) not in TRANSITIONS:
        return "HOLD_CONFLICTING_TERMINAL_STATE"
    return "STORE_IN_INBOX_THEN_200"


def main(argv: list[str] | None = None, *, now: int | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--local", type=Path, required=True)
    parser.add_argument("--secret-env", action="append", required=True, help="Environment variable holding a secret")
    args = parser.parse_args(argv)
    try:
        if now is None:
            import time
            now = int(time.time())
        action = decide(*(json.loads(path.read_text(encoding="utf-8-sig")) for path in (args.delivery, args.local)),
                        [os.environ.get(name, "") for name in args.secret_env], now)
    except (OSError, ValueError) as exc:
        print(json.dumps({"action": "INVALID_INPUT", "error": str(exc)}))
        return 2
    print(json.dumps({"action": action}))
    return 0 if action.startswith(("STORE_", "ACK_")) else 1


if __name__ == "__main__":
    raise SystemExit(main())

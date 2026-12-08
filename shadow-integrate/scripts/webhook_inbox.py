"""Decide what to do with one captured webhook delivery; offline, no provider calls, no writes.

The delivery JSON holds `body_b64` (exact raw bytes), `timestamp` (unix seconds), `signature` (hex HMAC-SHA256
over `<timestamp>.<raw body>`), `event_id`, `amount_minor`, `currency` and `state`. The local JSON holds the
order (`state`, `amount_minor`, `currency`) and `processed_event_ids`. Adapt the signed payload to the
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
RANK = {"PENDING": 0, "SETTLED": 1, "FAILED": 1, "REFUNDED": 2}


def sign(secret: str, timestamp: int, body: bytes) -> str:
    return hmac.new(secret.encode(), str(timestamp).encode() + b"." + body, hashlib.sha256).hexdigest()


def decide(delivery: object, local: object, secrets: list[str], now: int) -> str:
    if not isinstance(delivery, dict) or not isinstance(local, dict):
        raise ValueError("Expected delivery and local objects")
    if not secrets or not all(isinstance(secret, str) and secret for secret in secrets):
        raise ValueError("At least one non-empty secret is required")
    order, processed = local.get("order"), local.get("processed_event_ids")
    if not isinstance(order, dict) or order.get("state") not in RANK or not isinstance(processed, list):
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
    event_id, state = delivery.get("event_id"), delivery.get("state")
    if not isinstance(event_id, str) or not event_id or state not in RANK:
        return "HOLD_UNKNOWN_EVENT"
    if event_id in processed:
        return "ACK_200_DUPLICATE"
    if any(type(side.get("amount_minor")) is not int for side in (delivery, order)) or (
            delivery["amount_minor"], delivery.get("currency")) != (order["amount_minor"], order.get("currency")):
        return "HOLD_AMOUNT_MISMATCH"
    if RANK[state] < RANK[order["state"]]:
        return "ACK_200_STALE_STATE"
    if RANK[state] == RANK[order["state"]]:
        return "ACK_200_NO_CHANGE" if state == order["state"] else "HOLD_CONFLICTING_TERMINAL_STATE"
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

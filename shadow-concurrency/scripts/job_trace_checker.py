"""Check an observed job trace for lost work, duplicate effects, stale owners and unbounded retries.

Trace JSON: {"max_attempts": 3, "events": [...]} in observed order. Every event has `t` (number, not decreasing),
`type` and `job`. Types: `claim` (worker, token, lease_until), `commit` (worker, token, key), `ack` (worker, token),
`fail` (worker, token), `dlq`. The result covers the supplied trace only.
"""
import argparse
import json
import math
from pathlib import Path

FIELDS = {"claim": ("worker", "token", "lease_until"), "commit": ("worker", "token", "key"),
          "ack": ("worker",), "fail": ("worker",), "dlq": ()}


def _number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _validate(trace: object) -> tuple[int, list[dict]]:
    if not isinstance(trace, dict) or type(trace.get("max_attempts")) is not int or trace["max_attempts"] < 1:
        raise ValueError("max_attempts must be a positive integer")
    events = trace.get("events")
    if not isinstance(events, list) or not events:
        raise ValueError("events must be a non-empty list")
    last = -math.inf
    for event in events:
        if not isinstance(event, dict) or event.get("type") not in FIELDS:
            raise ValueError("Unknown event type")
        if not _number(event.get("t")) or event["t"] < last:
            raise ValueError("t must be a finite, non-decreasing number")
        last = event["t"]
        for field in ("job", *FIELDS[event["type"]]):
            value = event.get(field)
            valid = (type(value) is int if field == "token" else _number(value) if field == "lease_until"
                     else isinstance(value, str) and bool(value))
            if not valid:
                raise ValueError(f"{event['type']} needs a valid {field}")
    return trace["max_attempts"], events


def check(trace: object) -> dict[str, object]:
    max_attempts, events = _validate(trace)
    violations: list[str] = []
    jobs: dict[str, dict] = {}
    incomplete: set[str] = set()
    committed_keys: dict[str, str] = {}
    for event in events:
        kind, name = event["type"], event["job"]
        job = jobs.setdefault(name, {"owner": None, "token": None, "lease": -math.inf, "attempts": 0,
                                     "committed": False, "state": "OPEN"})
        if job["state"] != "OPEN":
            violations.append(f"{name}: {kind} after {job['state']}")
            continue
        if kind in ("ack", "fail", "commit"):
            if event["worker"] != job["owner"] or event["t"] >= job["lease"]:
                violations.append(f"{name}: {kind} by a stale or foreign owner (foreign worker or expired lease)")
                continue
            if "token" not in event:
                incomplete.add(name)
                continue
            if type(event["token"]) is not int or event["token"] != job["token"]:
                violations.append(f"{name}: {kind} by a stale or foreign owner")
                continue
        if kind == "claim":
            if job["owner"] is not None and event["t"] < job["lease"]:
                violations.append(f"{name}: double claim while the lease is live")
            if job["token"] is not None and event["token"] <= job["token"]:
                violations.append(f"{name}: fencing token did not increase")
            if event["lease_until"] <= event["t"]:
                violations.append(f"{name}: lease is already expired when claimed")
            job["attempts"] += 1
            if job["attempts"] > max_attempts:
                violations.append(f"{name}: attempt {job['attempts']} exceeds max_attempts")
            job.update(owner=event["worker"], token=event["token"], lease=event["lease_until"])
        elif kind == "commit":
            if job["committed"] or event["key"] in committed_keys:
                violations.append(f"{name}: duplicate effect for key {event['key']}")
            committed_keys[event["key"]] = name
            job["committed"] = True
        elif kind == "ack":
            if not job["committed"]:
                violations.append(f"{name}: ack before durable commit")
            job["state"] = "ACKED"
        elif kind == "fail":
            job["owner"] = None
        else:
            if job["committed"]:
                violations.append(f"{name}: dead-lettered after its effect was committed")
            job["state"] = "DLQ"
    unfinished = sorted(incomplete | {name for name, job in jobs.items() if job["state"] == "OPEN"})
    exhausted = [name for name in unfinished if jobs[name]["attempts"] >= max_attempts and jobs[name]["owner"] is None]
    violations += [f"{name}: attempts exhausted without DLQ" for name in exhausted]
    status = "FAIL" if violations else "INCOMPLETE" if unfinished else "PASS"
    return {"status": status, "violations": violations, "unfinished": unfinished}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("trace", type=Path)
    args = parser.parse_args(argv)
    try:
        report = check(json.loads(args.trace.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        report = {"status": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(report, indent=2))
    return {"PASS": 0, "INVALID_INPUT": 2}.get(str(report["status"]), 1)


if __name__ == "__main__":
    raise SystemExit(main())

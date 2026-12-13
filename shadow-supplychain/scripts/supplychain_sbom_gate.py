#!/usr/bin/env python3
"""
Shadow Supply-Chain SBOM, Lockfile & Provenance Gate (supplychain_sbom_gate.py)

Deterministic verifier checking:
1. Exact 1:1 reconciliation between lockfile packages and CycloneDX/SPDX SBOM components
2. Lookalike/typosquatting heuristic check against common high-risk typos
3. Pinned CI action commit SHAs & pinned container SHA-256 digests
4. Signer provenance verification & waiver expiry enforcement
"""

from __future__ import annotations

import argparse
import hashlib
from datetime import date, datetime, timezone
import json
import re
import sys
from pathlib import Path
from typing import Any

SHA_40_RE = re.compile(r"@[0-9a-f]{40}$", re.IGNORECASE)
IMAGE_DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}$", re.IGNORECASE)
POPULAR_ECOSYSTEM_LIBS = {"express", "lodash", "react", "axios", "requests", "pydantic", "fastapi", "chalk"}


def _edit_distance_1(a: str, b: str) -> bool:
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    shorter, longer = (a, b) if len(a) < len(b) else (b, a)
    i = j = diffs = 0
    while i < len(shorter) and j < len(longer):
        if shorter[i] != longer[j]:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
        else:
            i += 1
            j += 1
    return True


def text_field(value: object, field: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be a nonempty canonical string.")
    return value


def string_list(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list.")
    return [text_field(item, field) for item in value]


def calendar_date(value: object, field: str) -> date:
    parsed = date.fromisoformat(text_field(value, field))
    if parsed.isoformat() != value:
        raise ValueError(f"{field} requires YYYY-MM-DD.")
    return parsed


def waiver_expiry(waiver: dict[str, Any]) -> date:
    """`expires_on` is the documented field; `expires_at` stays accepted for older manifests."""
    if "expires_on" in waiver and "expires_at" in waiver and waiver["expires_on"] != waiver["expires_at"]:
        raise ValueError("Waiver has conflicting expires_on and expires_at.")
    field = "expires_on" if "expires_on" in waiver else "expires_at"
    return calendar_date(waiver.get(field), field)


def utc_today() -> date:
    return datetime.now(timezone.utc).date()


def resolve_assessment_date(requested: str | None, today: date) -> tuple[str, str]:
    """Default to today (UTC). An earlier date could revive an expired waiver, so it is analysis only."""
    if requested is None:
        return today.isoformat(), "CURRENT"
    chosen = calendar_date(requested, "as_of_date")
    return chosen.isoformat(), "HISTORICAL_ANALYSIS" if chosen < today else "CURRENT"


def inventory(records: object, platform: str | None) -> tuple[set[tuple], list[tuple]]:
    if not isinstance(records, list) or not records:
        raise ValueError("Package inventory must be a nonempty list.")
    included, excluded = set(), []
    for component in records:
        if not isinstance(component, dict):
            raise ValueError("Package entries must be objects.")
        name = text_field(component.get("name"), "name")
        version = text_field(component.get("version"), "version")
        ecosystem = text_field(component.get("ecosystem", "unspecified"), "ecosystem")
        scope = component.get("scope", "runtime")
        if scope not in ("runtime", "dev", "optional"):
            raise ValueError("Unknown package scope.")
        key = (ecosystem, name, version, scope)
        platforms = string_list(component.get("platforms", []), "platforms")
        if scope == "optional" and platform and platforms and platform not in platforms:
            excluded.append(key)
        else:
            included.add(key)
    return included, excluded


def inventory_digest(spec):
    normalized = [spec.get(k) for k in ("lockfile_packages", "sbom_components")]
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def check_subject(spec, policy, receipt, digest, errors, missing):
    fields = ("source_repository", "source_revision", "platform", "external_parameters")
    if any(k not in policy or k not in receipt for k in fields):
        missing.append("INCOMPLETE_SOURCE_EXPECTATION")
    else:
        for key in fields[:3]:
            text_field(policy[key], key)
        if (not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", policy["source_revision"])
                or not isinstance(policy["external_parameters"], dict)
                or any(json.dumps(policy[k], sort_keys=True, allow_nan=False) !=
                       json.dumps(receipt[k], sort_keys=True, allow_nan=False) for k in fields)):
            errors.append("FAIL_SOURCE_EXPECTATION")
    for key in ("lockfile_sha256", "sbom_sha256"):
        expected = policy.get(key)
        if not isinstance(expected, str) or not re.fullmatch("[a-f0-9]{64}", expected):
            missing.append("INCOMPLETE_INVENTORY_PROVENANCE")
        elif receipt.get(key) != expected:
            errors.append("STALE_INVENTORY_SOURCE")
    if receipt.get("normalized_sha256") != inventory_digest(spec):
        missing.append("INCOMPLETE_INVENTORY_PROVENANCE")
    approvals = receipt.get("waiver_approvals", [])
    for waiver in spec.get("waivers", []):
        keys = ("purl", "scope", "owner", "reason", "authority", "signed_approval_ref", "compensating_control")
        if any(not isinstance(waiver.get(k), str) or not waiver[k].strip() for k in keys):
            missing.append("INCOMPLETE_WAIVER_AUTHORITY")
            continue
        subjects = {("pkg:" + p["ecosystem"] + "/" + p["name"] + "@" + p["version"], p.get("scope", "runtime"))
                    for p in spec["lockfile_packages"] if "ecosystem" in p}
        if ((waiver["purl"], waiver["scope"]) not in subjects
                or waiver.get("subject_sha256") != digest
                or not isinstance(approvals, list)
                or "revoked" in waiver or "status" in waiver
                or not any(isinstance(a, dict) and a.get("revoked") is False and
                           a == dict(waiver, revoked=False, status="AUTHORIZED") for a in approvals)):
            errors.append("WAIVER_NOT_AUTHORIZED")


def verify_supplychain_manifest(spec: dict[str, Any], *, policy=None, receipt=None,
                               artifact_digest=None, as_of=None) -> dict[str, Any]:
    """Reconcile a normalized inventory with evidence supplied by the consumer's trusted CI."""
    errors, missing, exclusions = [], [], []
    provenance = "UNVERIFIED"
    try:
        if not isinstance(spec, dict):
            raise ValueError("Manifest must be an object.")
        if spec.get("lockfile_synced") is not True:
            errors.append("A synchronized lockfile requires a true boolean.")
        if policy is not None and not isinstance(policy, dict):
            raise ValueError("Consumer policy must be an object.")
        platform = text_field(policy["platform"], "platform") if policy and "platform" in policy else None
        packages, skip_lock = inventory(spec.get("lockfile_packages"), platform)
        components, skip_sbom = inventory(spec.get("sbom_components"), platform)
        exclusions = sorted(set(skip_lock + skip_sbom))
        if not packages or packages != components:
            errors.append(f"Inventory differs: missing={sorted(packages-components)}, extra={sorted(components-packages)}.")
        for _, name, _, _ in sorted(packages):
            for pop in sorted(POPULAR_ECOSYSTEM_LIBS):
                if _edit_distance_1(name.split("/")[-1].lower(), pop):
                    errors.append(f"Review dependency origin: '{name}' resembles '{pop}'.")
        for action in string_list(spec.get("ci_actions", []), "ci_actions"):
            if not SHA_40_RE.search(action):
                errors.append(f"Unpinned CI action: {action}")
        if "container_base" in spec and not IMAGE_DIGEST_RE.search(text_field(spec["container_base"], "container_base")):
            errors.append("Container must be pinned by digest.")
        waivers = spec.get("waivers", [])
        if not isinstance(waivers, list):
            raise ValueError("waivers must be a list.")
        for waiver in waivers:
            if not isinstance(waiver, dict):
                raise ValueError("waiver requires an object.")
            cve = text_field(waiver.get("cve_id"), "cve_id")
            expiry = waiver_expiry(waiver)
            if as_of is None:
                missing.append("Waiver evaluation requires an independent assessment date.")
            elif expiry < calendar_date(as_of, "as_of"):
                errors.append(f"Waiver expired for {cve}.")
        declared = spec.get("provenance", {})
        if not isinstance(declared, dict):
            raise ValueError("provenance must be an object.")
        if "signer_verified" in declared and declared["signer_verified"] is not True:
            errors.append("Manifest signer declaration is false or malformed.")
        if policy is None or receipt is None or artifact_digest is None:
            missing.append("Provide a consumer policy, trusted verifier receipt and exact release artifact.")
        elif not isinstance(receipt, dict):
            raise ValueError("Verifier receipt must be an object.")
        elif receipt.get("status") in ("OFFLINE", "NOT_RUN"):
            missing.append("CI signature verification was not observed.")
        else:
            if receipt.get("status") != "VERIFIED":
                errors.append("Verifier has no successful result.")
            elif (not isinstance(artifact_digest, str) or len(artifact_digest) != 64
                  or any(c not in "0123456789abcdef" for c in artifact_digest)
                  or receipt.get("subject_sha256") != artifact_digest):
                errors.append("Verified subject differs from release artifact digest.")
            else:
                # Keep issuer and builder paired; independent allowlists would authorize new combinations.
                trusted = policy.get("trusted_builds")
                if not isinstance(trusted, list) or not trusted or not all(isinstance(rule, dict) for rule in trusted):
                    raise ValueError("Supply one or more consumer trust rules.")
                fields = ("issuer", "builder_id", "build_type", "verifier")
                observed = tuple(text_field(receipt.get(key), key) for key in fields)
                rules = {tuple(text_field(rule.get(key), key) for key in fields) for rule in trusted}
                if observed in rules:
                    provenance = "VERIFIED_RECEIPT"
                    check_subject(spec, policy, receipt, artifact_digest, errors, missing)
                else:
                    errors.append("Verifier, issuer, builder or build type differs from consumer policy.")
    except (TypeError, ValueError) as exc:
        errors.append(str(exc))
    status = "FAIL" if errors else "INCOMPLETE" if missing else "PASS"
    return {"eligibility": "SUPPLYCHAIN_ELIGIBLE" if status == "PASS" else status,
            "skill_id": "shadow-supplychain",
            "manifest_id": spec.get("manifest_id", "SC-UNASSIGNED") if isinstance(spec, dict) else "SC-UNASSIGNED",
            "status": status, "valid": status == "PASS", "provenance_status": provenance,
            "platform_exclusions": exclusions, "error_count": len(errors) + len(missing), "errors": errors + missing}


def run_self_test() -> dict[str, Any]:
    results: list[dict[str, Any]] = []

    golden = {
        "manifest_id": "SC-01",
        "as_of_date": "2026-11-16",
        "lockfile_synced": True,
        "lockfile_packages": [{"name": "express", "version": "4.21.2"}, {"name": "zod", "version": "3.24.0"}],
        "sbom_components": [{"name": "express", "version": "4.21.2"}, {"name": "zod", "version": "3.24.0"}],
        "ci_actions": ["actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11"],
        "container_base": "node:22-alpine@sha256:" + ("a" * 64),
        "provenance": {"signer_verified": True, "slsa_level": "SLSA_BUILD_L2"},
        "waivers": [],
    }
    rule = {"issuer": "test-issuer", "builder_id": "test-builder", "build_type": "test-build", "verifier": "fixture"}
    def check(manifest):
        source = dict(source_repository="fixture", source_revision="f"*40, platform="linux",
                      external_parameters={}, lockfile_sha256="b"*64, sbom_sha256="c"*64)
        return verify_supplychain_manifest(manifest, policy={"trusted_builds": [rule], **source},
                    receipt={**rule, **source, "status": "VERIFIED", "subject_sha256": "a" * 64,
                             "normalized_sha256": inventory_digest(golden)},
                    artifact_digest="a" * 64, as_of="2026-11-16")
    res_ok = check(golden)
    results.append({"probe": "PRECISION-1: Synced SBOM + pinned SHA + verified signer pass", "passed": res_ok["valid"]})

    # §10.1 Must-fail: trusts unverifiable signer or dependency source
    unverified_signer = json.loads(json.dumps(golden))
    unverified_signer["provenance"]["signer_verified"] = False
    results.append({"probe": "MUST-FAIL-1 (§10.1): Rejects unverifiable artifact signer", "passed": not check(unverified_signer)["valid"]})

    # Lookalike typosquatting package
    typo = json.loads(json.dumps(golden))
    typo["lockfile_packages"].append({"name": "1odash", "version": "1.0.0"})
    typo["sbom_components"].append({"name": "1odash", "version": "1.0.0"})
    results.append({"probe": "RECALL-1: Flags typosquatted lookalike package '1odash'", "passed": not check(typo)["valid"]})

    # SBOM mismatch with lockfile
    mismatch = json.loads(json.dumps(golden))
    mismatch["sbom_components"].pop()
    results.append({"probe": "RECALL-2: Rejects SBOM diverging from lockfile", "passed": not check(mismatch)["valid"]})

    # Unpinned CI action or expired waiver
    expired = json.loads(json.dumps(golden))
    expired["ci_actions"] = ["actions/checkout@v4"]
    expired["waivers"] = [{"cve_id": "CVE-2024-9999", "expires_at": "2025-01-01"}]
    res_exp = check(expired)
    results.append({"probe": "RECALL-3: Flags floating action tag & expired waiver", "passed": (not res_exp["valid"]) and len(res_exp["errors"]) >= 2})

    results.append({"probe": "BOUNDARY-1: Handles empty dict gracefully", "passed": not check({})["valid"]})
    results.append({"probe": "PRECISION-2: Deterministic repeat output", "passed": check(golden) == res_ok})

    passed = sum(1 for r in results if r["passed"])
    return {
        "tool": "supplychain_sbom_gate.py",
        "total_probes": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "results": results,
    }


def main(argv: list[str] | None = None, *, today: date | None = None) -> int:
    parser = argparse.ArgumentParser(description="Shadow Supply-Chain SBOM & Provenance Gate")
    parser.add_argument("--verify", default=None, help="JSON supply-chain manifest")
    parser.add_argument("--policy", help="Trusted consumer policy JSON")
    parser.add_argument("--receipt", help="Trusted CI verifier result JSON, supplied independently of the manifest")
    parser.add_argument("--artifact", help="Release artifact to hash locally")
    parser.add_argument("--as-of-date", help="Waiver assessment date, YYYY-MM-DD (default: today, UTC). An earlier date is analysis only and never passes.")
    parser.add_argument("--out", default=None, help="Optional output file path")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        out_data = run_self_test()
        exit_code = 0 if out_data["all_passed"] else 1
    elif args.verify:
        def read_json(file):
            return json.loads(Path(file).read_text(encoding="utf-8-sig"))
        try:
            as_of, mode = resolve_assessment_date(args.as_of_date, today or utc_today())
            digest = None
            if args.artifact:
                with Path(args.artifact).open("rb") as stream:
                    checksum = hashlib.sha256()
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        checksum.update(block)
                    digest = checksum.hexdigest()
            out_data = verify_supplychain_manifest(read_json(args.verify),
                policy=read_json(args.policy) if args.policy else None,
                receipt=read_json(args.receipt) if args.receipt else None,
                artifact_digest=digest, as_of=as_of)
            out_data.update(assessment_date=as_of, assessment_mode=mode)
            if mode == "HISTORICAL_ANALYSIS" and out_data["status"] == "PASS":
                out_data.update(status="ANALYSIS_ONLY", eligibility="ANALYSIS_ONLY", valid=False)
        except (OSError, ValueError) as exc:
            out_data = {"skill_id": "shadow-supplychain", "status": "INCOMPLETE", "valid": False,
                        "provenance_status": "UNVERIFIED", "errors": [str(exc)]}
        exit_code = 0 if out_data["valid"] else 1
    else:
        parser.print_help()
        return 0

    rendered = json.dumps(out_data, indent=2)
    if args.out:
        Path(args.out).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

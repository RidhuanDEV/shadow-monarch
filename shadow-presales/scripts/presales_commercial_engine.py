#!/usr/bin/env python3
"""
Shadow Pre-Sales Commercial & Capacity Engine (presales_commercial_engine.py)

Deterministic multi-workload capacity sizing (conservative/expected/stress),
3-5 year TCO/NPV/sensitivity commercial modeling, and Perpres 46/2025 boundary gates.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shadow-monarch" / "scripts"))
from shadow_input import InvalidInput, run_checked_cli, strict_bool


def _number(spec: dict[str, Any], field: str, default: float, low: float, high: float) -> float:
    """Read a finite JSON number inside [low, high]."""
    value = spec.get(field, default)
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise InvalidInput(f"{field} must be a finite JSON number in [{low}, {high}].")
    return float(value)


def compute_capacity_scenarios(spec: dict[str, Any]) -> dict[str, Any]:
    """Compute conservative, expected, and stress server sizing from workload classes."""
    workloads = spec.get("workload_classes", [])
    if not isinstance(workloads, list) or not workloads or not all(isinstance(w, dict) for w in workloads):
        raise ValueError("workload_classes must contain at least one workload definition.")
    for w in workloads:
        for field in ("rps_baseline", "cpu_service_demand_sec"):
            value = w.get(field)
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise InvalidInput(f"workload_classes.{field} must be a finite, positive JSON number.")

    target_util = _number(spec, "target_cpu_utilization", 0.60, 0.10, 0.85)
    requested = spec.get("ha_instances", 2)
    lost = spec.get("failure_domain_instances", 1)
    if type(requested) is not int or requested < 1 or type(lost) is not int or not 1 <= lost < max(2, requested):
        raise InvalidInput("Invalid instance count or failure domain")
    min_ha_instances = max(2, requested)
    surviving = min_ha_instances - lost
    os_base_mb = _number(spec, "ram_base_os_mb", 1024.0, 0, 1e9)
    app_base_mb = _number(spec, "ram_app_base_mb", 1024.0, 0, 1e9)
    cache_mb = _number(spec, "ram_cache_mb", 2048.0, 0, 1e9)

    # Configurable DB storage parameters (explicitly tracked, not hidden constants)
    db_row_bytes = _number(spec, "db_row_bytes", 1024.0, 0, 1e12)
    rows_per_year = _number(spec, "rows_per_year", 1_000_000.0, 0, 1e15)
    retention_years = _number(spec, "retention_years", 5.0, 0, 100)
    index_overhead = _number(spec, "db_index_overhead_pct", 0.35, 0, 10)
    wal_headroom = _number(spec, "db_wal_headroom_pct", 0.30, 0, 10)

    raw_db_gb = (db_row_bytes * rows_per_year * retention_years) / (1024.0 ** 3)
    db_storage_gb = round(raw_db_gb * (1.0 + index_overhead) * (1.0 + wal_headroom), 2)

    multipliers = spec.get("scenario_multipliers", {"conservative": 1.0, "expected": 1.5, "stress": 3.0})
    if not isinstance(multipliers, dict):
        raise InvalidInput("scenario_multipliers must be a JSON object.")
    ordered = [_number(multipliers, label, 0.0, 0.01, 1000) for label in ("conservative", "expected", "stress")]
    if ordered != sorted(ordered):
        raise InvalidInput("scenario_multipliers must not decrease from conservative to stress.")
    scenarios: dict[str, Any] = {}
    supplied = spec.get("assumptions", [])
    if not isinstance(supplied, list) or not all(isinstance(item, dict) for item in supplied):
        raise InvalidInput("Invalid assumptions")
    params = {"ha_instances": min_ha_instances, "target_cpu_utilization": target_util, "ram_base_os_mb": os_base_mb,
              "ram_app_base_mb": app_base_mb, "ram_cache_mb": cache_mb, "db_row_bytes": db_row_bytes,
              "rows_per_year": rows_per_year, "retention_years": retention_years, "db_index_overhead_pct": index_overhead,
              "db_wal_headroom_pct": wal_headroom, "failure_domain_instances": lost, "scenario_multipliers": multipliers}
    defaults = {key: value for key, value in params.items() if key not in spec or value != spec[key]}
    defaults.update({"vcpu_floor_per_instance": 2, "ram_floor_per_instance_gb": 4, "index_sensitivity_delta": 0.20})
    for i, work in enumerate(workloads):
        for key, value in (("avg_latency_sec", work["cpu_service_demand_sec"] * 2), ("mem_mb_per_concurrent", 4)):
            if key not in work:
                defaults[f"workload_classes[{i}].{key}"] = value

    for label in ("conservative", "expected", "stress"):
        mult = float(multipliers[label])
        total_rps = 0.0
        total_cpu_demand_sec = 0.0
        concurrent_mem_mb = 0.0
        for w in workloads:
            rps = float(w["rps_baseline"]) * mult
            cpu_d = float(w["cpu_service_demand_sec"])
            lat_s = _number(w, "avg_latency_sec", cpu_d * 2.0, 0, 1e9)
            mem_per_req = _number(w, "mem_mb_per_concurrent", 4.0, 0, 1e9)
            total_rps += rps
            total_cpu_demand_sec += rps * cpu_d
            concurrent_mem_mb += (rps * lat_s) * mem_per_req

        vcpu_needed = max(min_ha_instances * 2, math.ceil(total_cpu_demand_sec / target_util))
        ram_gb_needed = max(min_ha_instances * 4, math.ceil((os_base_mb + app_base_mb + cache_mb + concurrent_mem_mb) / 1024.0))
        scenarios[label] = {
            "multiplier": mult,
            "failover": {
                "lost_instances": lost, "surviving_instances": surviving,
                "normal_layout_cpu_sufficient": surviving * math.ceil(vcpu_needed / min_ha_instances) * target_util >= total_cpu_demand_sec,
                "minimum_vcpu_per_survivor": max(2, math.ceil(total_cpu_demand_sec / (target_util * surviving))),
                "minimum_ram_gb_per_survivor": max(4, math.ceil((os_base_mb + app_base_mb + cache_mb +
                                                                   concurrent_mem_mb / surviving) / 1024.0)),
                "runtime_availability": "NOT_MEASURED",
            },
            "total_rps": round(total_rps, 2),
            "total_vcpu": vcpu_needed,
            "total_ram_gb": ram_gb_needed,
            "ha_instances": min_ha_instances,
            "per_instance_vcpu": math.ceil(vcpu_needed / min_ha_instances),
            "per_instance_ram_gb": math.ceil(ram_gb_needed / min_ha_instances),
        }

    # Sensitivity check: +20% index overhead impact on DB storage
    db_storage_high_idx = round(raw_db_gb * (1.0 + index_overhead + 0.20) * (1.0 + wal_headroom), 2)

    return {
        "scenarios": scenarios,
        "database_storage": {
            "raw_data_gb": round(raw_db_gb, 2),
            "index_overhead_pct": index_overhead,
            "wal_headroom_pct": wal_headroom,
            "provisioned_db_gb": db_storage_gb,
            "sensitivity_plus_20pct_index_gb": db_storage_high_idx,
        },
        "assumption_flags": {
            "defaults": defaults, "source": "engine scenario defaults", "confidence": "UNVERIFIED",
            "unverified_assumptions_count": len(defaults) + sum(1 for a in supplied if a.get("status") != "MEASURED"),
        },
    }


def _cost_factor(item: dict[str, Any], field: str) -> float:
    value = item.get(field)
    if not isinstance(value, (int, float, str)) or isinstance(value, bool):
        raise InvalidInput(f"{field} requires a finite, nonnegative cost input.")
    try:
        numeric = float(value)
    except (ValueError, OverflowError) as exc:
        raise InvalidInput(f"{field} requires a finite, nonnegative cost input.") from exc
    if not math.isfinite(numeric) or numeric < 0:
        raise InvalidInput(f"{field} requires a finite, nonnegative cost input.")
    return numeric


def compute_tco_and_commercial(spec: dict[str, Any]) -> dict[str, Any]:
    """
    Compute 3-5 year CAPEX/OPEX TCO, NPV, provider commercial margin, and
    internal provider CAPEX shares without claiming official PPK HPS authority.
    """
    if strict_bool(spec.get("claim_official_hps_authority", False), "claim_official_hps_authority"):
        raise PermissionError("HG3_UNAUTHORIZED_PPK_HPS_DETERMINATION: Provider/AI cannot determine or approve official HPS on behalf of PPK.")

    years = spec.get("years", 3)
    if type(years) is not int:
        raise InvalidInput("years must be a whole JSON number.")
    if not (1 <= years <= 10):
        raise ValueError("years must be between 1 and 10.")

    discount_rate = _number(spec, "discount_rate", 0.08, 0, 1)
    fx_shock_pct = _number(spec, "fx_shock_pct", 0.10, 0, 10)
    ppn_rate = _number(spec, "ppn_rate", 0.11, 0, 1)

    personnel_items = spec.get("personnel_items", [])
    infra_capex_items = spec.get("infra_capex_items", [])
    support_capex_items = spec.get("support_capex_items", [])
    annual_opex_items = spec.get("annual_opex_items", [])

    for field, items in (
        ("personnel_items", personnel_items), ("infra_capex_items", infra_capex_items),
        ("support_capex_items", support_capex_items), ("annual_opex_items", annual_opex_items),
    ):
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise InvalidInput(f"{field} must be an array of cost objects.")

    personnel_cost = sum(_cost_factor(i, "qty") * _cost_factor(i, "months") * _cost_factor(i, "unit_rate") for i in personnel_items)
    infra_capex = sum(_cost_factor(i, "qty") * _cost_factor(i, "unit_price") for i in infra_capex_items)
    support_capex = sum(_cost_factor(i, "qty") * _cost_factor(i, "unit_price") for i in support_capex_items)

    capex_direct_cost = round(personnel_cost + infra_capex + support_capex, 2)
    margin_pct = _number(spec, "target_margin_pct", 0.20, 0, 0.95)
    capex_bid_pre_tax = round(capex_direct_cost / (1.0 - margin_pct), 2) if strict_bool(spec.get("apply_margin_to_capex", True), "apply_margin_to_capex") else capex_direct_cost
    capex_ppn = round(capex_bid_pre_tax * ppn_rate, 2)
    capex_bid_incl_tax = round(capex_bid_pre_tax + capex_ppn, 2)

    annual_opex_schedule: list[dict[str, Any]] = []
    npv_tco = capex_bid_pre_tax
    total_nominal_opex = 0.0
    for yr in range(1, years + 1):
        yr_cost = 0.0
        yr_fx_shocked = 0.0
        for item in annual_opex_items:
            base = _cost_factor(item, "annual_cost")
            growth = _number(item, "annual_uplift_pct", 0.05, -0.9, 10)
            escalated = base * ((1.0 + growth) ** (yr - 1))
            yr_cost += escalated
            if strict_bool(item.get("fx_exposed", False), "fx_exposed"):
                yr_fx_shocked += escalated * (1.0 + fx_shock_pct)
            else:
                yr_fx_shocked += escalated
        yr_cost = round(yr_cost, 2)
        total_nominal_opex += yr_cost
        npv_tco += yr_cost / ((1.0 + discount_rate) ** yr)
        annual_opex_schedule.append({
            "year": yr,
            "opex_pre_tax": yr_cost,
            "opex_fx_stress": round(yr_fx_shocked, 2),
        })

    # This legacy combined flag is only a provider CAPEX scenario input.
    items = personnel_items + infra_capex_items + support_capex_items
    shares = []
    for i, item in enumerate(items):
        pdn = strict_bool(item["is_pdn"], "is_pdn") if "is_pdn" in item else None
        umkk = strict_bool(item["is_umkk"], "is_umkk") if "is_umkk" in item else None
        legacy = strict_bool(item.get("is_umkk_pdn", False), "is_umkk_pdn")
        amount = (_cost_factor(item, "qty") * _cost_factor(item, "months") * _cost_factor(item, "unit_rate")
                  if i < len(personnel_items) else _cost_factor(item, "qty") * _cost_factor(item, "unit_price"))
        shares.append({"index": i, "amount": amount, "is_pdn": pdn, "is_umkk": umkk,
                       "included": legacy if pdn is None and umkk is None else pdn is True and umkk is True})
    total_cost_base = sum(x["amount"] for x in shares)
    umkk_amount = sum(x["amount"] for x in shares if x["included"])
    umkk_share = umkk_amount / total_cost_base if total_cost_base else 0.0
    parameters = {"years": years, "discount_rate": discount_rate, "fx_shock_pct": fx_shock_pct,
                  "ppn_rate": ppn_rate, "target_margin_pct": margin_pct, "apply_margin_to_capex": True}
    defaults = {k: v for k, v in parameters.items() if k not in spec}
    for i, item in enumerate(annual_opex_items):
        for key, value in (("annual_uplift_pct", 0.05), ("fx_exposed", False)):
            if key not in item:
                defaults[f"annual_opex_items[{i}].{key}"] = value

    direct_cost = capex_direct_cost + total_nominal_opex
    if not math.isfinite(direct_cost) or direct_cost <= 0:
        raise InvalidInput("Commercial estimate requires positive, finite CAPEX or OPEX cost evidence.")
    total_nominal_tco = round(capex_bid_pre_tax + total_nominal_opex, 2)
    reconciled = abs((capex_bid_pre_tax + sum(y["opex_pre_tax"] for y in annual_opex_schedule)) - total_nominal_tco) < 0.05

    return {
        "document_nature": "PROVIDER_COMMERCIAL_RAB_ESTIMATE_NOT_OFFICIAL_PPK_HPS",
        "ppk_hps_authority_note": "Provider estimate only. Refer official HPS determinations to the authorized procurement owner.",
        "capex_breakdown": {
            "personnel_cost": round(personnel_cost, 2),
            "infra_capex": round(infra_capex, 2),
            "support_capex": round(support_capex, 2),
            "direct_cost_subtotal": capex_direct_cost,
            "provider_bid_pre_tax": capex_bid_pre_tax,
            "ppn_amount": capex_ppn,
            "provider_bid_incl_ppn": capex_bid_incl_tax,
        },
        "tco_multi_year": {
            "years": years,
            "discount_rate": discount_rate,
            "annual_opex_schedule": annual_opex_schedule,
            "total_nominal_opex_pre_tax": round(total_nominal_opex, 2),
            "total_nominal_tco_pre_tax": total_nominal_tco,
            "npv_tco_pre_tax": round(npv_tco, 2),
            "numerical_reconciled": reconciled,
        },
        "scenario_assumptions": {"defaults": defaults, "source": "engine defaults", "confidence": "UNVERIFIED",
                                 "tax_basis": spec.get("tax_basis_ref") or "UNRESOLVED",
                                 "quotation_basis": spec.get("dated_quotation_ref") or "UNRESOLVED"},
        "statutory_assessment": "NOT_MEASURED",
        "qualification_inputs": shares,
        "internal_capex_target": {
            "umkk_pdn_share": round(umkk_share, 4),
            "meets_40pct_umkk_target": umkk_share >= 0.40,
        },
    }


def run_self_test() -> dict[str, Any]:
    """Execute precision, recall, monotonicity, reconciliation, and Perpres 46/2025 probes."""
    results: list[dict[str, Any]] = []

    base_cap = {
        "target_cpu_utilization": 0.60,
        "ha_instances": 2,
        "db_row_bytes": 1024,
        "rows_per_year": 5_000_000,
        "retention_years": 5,
        "db_index_overhead_pct": 0.35,
        "db_wal_headroom_pct": 0.30,
        "workload_classes": [
            {"name": "api_read", "rps_baseline": 80.0, "cpu_service_demand_sec": 0.015, "avg_latency_sec": 0.04, "mem_mb_per_concurrent": 4.0},
            {"name": "tx_write", "rps_baseline": 20.0, "cpu_service_demand_sec": 0.045, "avg_latency_sec": 0.08, "mem_mb_per_concurrent": 8.0},
        ],
    }
    cap_res = compute_capacity_scenarios(base_cap)
    sc = cap_res["scenarios"]
    monotonic_cap = (
        sc["stress"]["total_vcpu"] >= sc["expected"]["total_vcpu"] >= sc["conservative"]["total_vcpu"]
        and sc["stress"]["total_ram_gb"] >= sc["expected"]["total_ram_gb"] >= sc["conservative"]["total_ram_gb"]
        and cap_res["database_storage"]["sensitivity_plus_20pct_index_gb"] > cap_res["database_storage"]["provisioned_db_gb"]
    )
    results.append({"probe": "PRECISION-1: 3-scenario capacity monotonicity & parameterized DB sensitivity", "passed": monotonic_cap})

    # Higher load must never reduce vCPU
    double_cap = json.loads(json.dumps(base_cap))
    double_cap["workload_classes"][0]["rps_baseline"] = 240.0
    cap_double = compute_capacity_scenarios(double_cap)
    results.append({
        "probe": "PRECISION-2: Higher RPS monotonically increases or preserves vCPU",
        "passed": cap_double["scenarios"]["expected"]["total_vcpu"] >= sc["expected"]["total_vcpu"],
    })

    # TCO & internal provider CAPEX target
    comm_ok = {
        "years": 3,
        "discount_rate": 0.08,
        "target_margin_pct": 0.20,
        "ppn_rate": 0.11,
        "personnel_items": [
            {"role": "Lead Architect", "qty": 1, "months": 6, "unit_rate": 35_000_000, "is_umkk_pdn": True},
            {"role": "Engineers", "qty": 2, "months": 6, "unit_rate": 20_000_000, "is_umkk_pdn": True},
        ],
        "infra_capex_items": [
            {"item": "Enterprise DB License", "qty": 1, "unit_price": 150_000_000, "is_umkk_pdn": False},
        ],
        "support_capex_items": [
            {"item": "Local VAPT & Training", "qty": 1, "unit_price": 60_000_000, "is_umkk_pdn": True},
        ],
        "annual_opex_items": [
            {"item": "Cloud Hosting", "annual_cost": 180_000_000, "annual_uplift_pct": 0.05, "fx_exposed": True},
        ],
    }
    tco_res = compute_tco_and_commercial(comm_ok)
    results.append({
        "probe": "PRECISION-3: TCO reconciliation + NPV + internal CAPEX share + RAB/HPS separation",
        "passed": (
            tco_res["tco_multi_year"]["numerical_reconciled"]
            and tco_res["internal_capex_target"]["meets_40pct_umkk_target"]
            and tco_res["tco_multi_year"]["npv_tco_pre_tax"] < tco_res["tco_multi_year"]["total_nominal_tco_pre_tax"]
            and tco_res["document_nature"] == "PROVIDER_COMMERCIAL_RAB_ESTIMATE_NOT_OFFICIAL_PPK_HPS"
        ),
    })
    # Hand-computed: UMKK 510M of 660M; year-one cloud cost 180M plus the 10% FX shock.
    results.append({
        "probe": "PRECISION-3B: Exact UMKK share and FX-stressed first-year OPEX",
        "passed": tco_res["internal_capex_target"]["umkk_pdn_share"] == round(510 / 660, 4)
        and tco_res["tco_multi_year"]["annual_opex_schedule"][0]["opex_fx_stress"] == 198_000_000,
    })

    # Precision-4: Low UMKK share flagged accurately
    comm_low_umkk = json.loads(json.dumps(comm_ok))
    comm_low_umkk["personnel_items"][0]["is_umkk_pdn"] = False
    comm_low_umkk["personnel_items"][1]["is_umkk_pdn"] = False
    comm_low_umkk["support_capex_items"][0]["is_umkk_pdn"] = False
    tco_low = compute_tco_and_commercial(comm_low_umkk)
    results.append({
        "probe": "RECALL-1: Detects provider share below internal target",
        "passed": not tco_low["internal_capex_target"]["meets_40pct_umkk_target"],
    })

    # Adversarial Recall-2: Rejects claiming PPK official HPS determination authority
    hps_blocked = False
    try:
        compute_tco_and_commercial({**comm_ok, "claim_official_hps_authority": True})
    except PermissionError:
        hps_blocked = True
    results.append({"probe": "RECALL-2: Blocks unauthorized PPK HPS authority claim", "passed": hps_blocked})

    # Adversarial Recall-3: Rejects empty workload_classes or invalid utilization > 0.85
    bad_util_blocked = False
    try:
        compute_capacity_scenarios({**base_cap, "target_cpu_utilization": 0.99})
    except ValueError:
        bad_util_blocked = True
    results.append({"probe": "RECALL-3: Rejects unsafe >85% CPU utilization target", "passed": bad_util_blocked})

    # Precision-5: Explicit check that PPN calculation matches 11%
    expected_ppn = round(tco_res["capex_breakdown"]["provider_bid_pre_tax"] * 0.11, 2)
    results.append({
        "probe": "PRECISION-4: PPN and Grand Total arithmetic reconciliation exact",
        "passed": tco_res["capex_breakdown"]["ppn_amount"] == expected_ppn
        and round(tco_res["capex_breakdown"]["provider_bid_pre_tax"] + expected_ppn, 2) == tco_res["capex_breakdown"]["provider_bid_incl_ppn"],
    })

    # Precision-6: Deterministic repeat run yields identical result
    results.append({
        "probe": "PRECISION-5: Reproducible deterministic output on identical inputs",
        "passed": compute_tco_and_commercial(comm_ok) == tco_res and compute_capacity_scenarios(base_cap) == cap_res,
    })

    passed = sum(1 for r in results if r["passed"])
    return {
        "tool": "presales_commercial_engine.py",
        "total_probes": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Shadow Pre-Sales Capacity & Commercial Engine")
    parser.add_argument("--size-capacity", default=None, help="JSON file with workload_classes")
    parser.add_argument("--model-tco", default=None, help="JSON file with CAPEX/OPEX commercial model")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        res = run_self_test()
        print(json.dumps(res, indent=2))
        return 0 if res["all_passed"] else 1
    if args.size_capacity:
        spec = json.loads(Path(args.size_capacity).read_text(encoding="utf-8"))
        print(json.dumps(compute_capacity_scenarios(spec), indent=2))
        return 0
    if args.model_tco:
        spec = json.loads(Path(args.model_tco).read_text(encoding="utf-8"))
        print(json.dumps(compute_tco_and_commercial(spec), indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(run_checked_cli(main))

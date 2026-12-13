"""Hand-computed numbers and boundaries. All prices are synthetic."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import presales_commercial_engine as ps

CAPACITY = {"workload_classes": [{"rps_baseline": 100.0, "cpu_service_demand_sec": 0.3, "avg_latency_sec": 2.0, "mem_mb_per_concurrent": 40.0}]}
COST = {
    "years": 3, "discount_rate": 0.08, "target_margin_pct": 0.20, "ppn_rate": 0.11,
    "personnel_items": [{"qty": 1, "months": 6, "unit_rate": 35_000_000, "is_umkk_pdn": True}],
    "infra_capex_items": [{"qty": 2, "unit_price": 75_000_000}],
    "support_capex_items": [{"qty": 1, "unit_price": 40_000_000}],
    "annual_opex_items": [{"annual_cost": 180_000_000, "annual_uplift_pct": 0.05, "fx_exposed": True}, {"annual_cost": 10_000_000, "annual_uplift_pct": 0}],
}


class CapacityArithmetic(unittest.TestCase):
    def test_failure_domain_and_unverified_defaults(self) -> None:
        spec = {"workload_classes": [{"rps_baseline": 1000, "cpu_service_demand_sec": 0.01}]}
        result = ps.compute_capacity_scenarios(spec)
        row = result["scenarios"]["conservative"]
        self.assertEqual(row["per_instance_vcpu"], 9)
        self.assertFalse(row["failover"]["normal_layout_cpu_sufficient"])
        self.assertEqual(row["failover"]["minimum_vcpu_per_survivor"], 17)
        self.assertGreater(result["assumption_flags"]["unverified_assumptions_count"], 0)
        layout = ps.compute_capacity_scenarios(dict(spec, ha_instances=4, failure_domain_instances=2))
        self.assertEqual(layout["scenarios"]["conservative"]["failover"]["minimum_vcpu_per_survivor"], 9)
        with self.assertRaises(ps.InvalidInput):
            ps.compute_capacity_scenarios(dict(spec, failure_domain_instances=2))

    def test_supplier_and_domestic_evidence_are_distinct(self) -> None:
        item = {"qty": 1, "unit_price": 10, "is_pdn": True}
        result = ps.compute_tco_and_commercial({"infra_capex_items": [item]})
        self.assertIsNone(result["qualification_inputs"][0]["is_umkk"])
        self.assertEqual(result["statutory_assessment"], "NOT_MEASURED")
        self.assertEqual(result["scenario_assumptions"]["tax_basis"], "UNRESOLVED")

    def test_cpu_memory_and_instances(self) -> None:
        scenarios = ps.compute_capacity_scenarios(CAPACITY)["scenarios"]
        # CPU: 100*0.3/0.60 = 50. RAM: (4096 + 100*2*40)/1024 = 11.8 -> 12 GB; multipliers 1, 1.5, 3.
        for label, rps, vcpu, ram, per_cpu, per_ram in (
            ("conservative", 100, 50, 12, 25, 6), ("expected", 150, 75, 16, 38, 8), ("stress", 300, 150, 28, 75, 14)):
            with self.subTest(label=label):
                row = scenarios[label]
                self.assertEqual((row["total_rps"], row["total_vcpu"], row["total_ram_gb"], row["per_instance_vcpu"], row["per_instance_ram_gb"]),
                                 (rps, vcpu, ram, per_cpu, per_ram))

    def test_ha_floor_and_default_latency(self) -> None:
        tiny = {"workload_classes": [{"rps_baseline": 0.1, "cpu_service_demand_sec": 0.01}], "ha_instances": 1}
        row = ps.compute_capacity_scenarios(tiny)["scenarios"]["stress"]
        self.assertEqual((row["ha_instances"], row["total_vcpu"], row["total_ram_gb"]), (2, 4, 8))
        row = ps.compute_capacity_scenarios({**tiny, "ha_instances": 3})["scenarios"]["stress"]
        self.assertEqual((row["ha_instances"], row["total_vcpu"], row["total_ram_gb"]), (3, 6, 12))

    def test_database_storage(self) -> None:
        database = ps.compute_capacity_scenarios({**CAPACITY, "db_row_bytes": 1024, "rows_per_year": 1_048_576, "retention_years": 5})["database_storage"]
        self.assertEqual((database["raw_data_gb"], database["provisioned_db_gb"], database["sensitivity_plus_20pct_index_gb"]), (5.0, 8.78, 10.08))

    def test_unmeasured_assumptions_are_counted(self) -> None:
        spec = {**CAPACITY, "assumptions": [{"status": "MEASURED"}, {"status": "ASSUMED"}, {}]}
        flags = ps.compute_capacity_scenarios(spec)["assumption_flags"]
        self.assertEqual(flags["unverified_assumptions_count"], len(flags["defaults"]) + 2)

    def test_inputs_outside_bounds_are_refused(self) -> None:
        for changes in ({"target_cpu_utilization": 0.09}, {"target_cpu_utilization": 0.86}):
            with self.assertRaises(ValueError):
                ps.compute_capacity_scenarios({**CAPACITY, **changes})
        for util in (0.10, 0.85):
            ps.compute_capacity_scenarios({**CAPACITY, "target_cpu_utilization": util})
        for changes in ({"db_row_bytes": -1}, {"retention_years": 101}, {"db_index_overhead_pct": float("nan")}, {"rows_per_year": "1"},
                        {"ram_cache_mb": True}, {"scenario_multipliers": []}, {"scenario_multipliers": {"conservative": 1, "expected": 2}},
                        {"scenario_multipliers": {"conservative": 2, "expected": 1, "stress": 3}},
                        {"scenario_multipliers": {"conservative": 0, "expected": 1, "stress": 3}}):
            with self.subTest(changes=changes), self.assertRaises(ps.InvalidInput):
                ps.compute_capacity_scenarios({**CAPACITY, **changes})
        for workloads in ([], {}, [1], None):
            with self.assertRaises(ValueError):
                ps.compute_capacity_scenarios({"workload_classes": workloads})


class CommercialArithmetic(unittest.TestCase):
    def test_capex_margin_tax(self) -> None:
        capex = ps.compute_tco_and_commercial(COST)["capex_breakdown"]
        self.assertEqual(capex, {
            "personnel_cost": 210_000_000, "infra_capex": 150_000_000, "support_capex": 40_000_000, "direct_cost_subtotal": 400_000_000,
            "provider_bid_pre_tax": 500_000_000, "ppn_amount": 55_000_000, "provider_bid_incl_ppn": 555_000_000})
        flat = ps.compute_tco_and_commercial({**COST, "apply_margin_to_capex": False})["capex_breakdown"]
        self.assertEqual(flat["provider_bid_pre_tax"], 400_000_000)

    def test_opex_npv_and_nominal_total(self) -> None:
        tco = ps.compute_tco_and_commercial(COST)["tco_multi_year"]
        self.assertEqual([row["opex_pre_tax"] for row in tco["annual_opex_schedule"]], [190_000_000, 199_000_000, 208_450_000])
        # Only the FX-exposed line gets the default 10% shock.
        self.assertEqual([row["opex_fx_stress"] for row in tco["annual_opex_schedule"]], [208_000_000, 217_900_000, 228_295_000])
        self.assertEqual([row["year"] for row in tco["annual_opex_schedule"]], [1, 2, 3])
        self.assertEqual((tco["total_nominal_opex_pre_tax"], tco["total_nominal_tco_pre_tax"]), (597_450_000, 1_097_450_000))
        self.assertAlmostEqual(tco["npv_tco_pre_tax"], 500e6 + 190e6 / 1.08 + 199e6 / 1.1664 + 208.45e6 / 1.259712, places=1)
        self.assertIs(tco["numerical_reconciled"], True)
        undiscounted = ps.compute_tco_and_commercial({**COST, "discount_rate": 0})["tco_multi_year"]
        self.assertEqual(undiscounted["npv_tco_pre_tax"], undiscounted["total_nominal_tco_pre_tax"])

    def test_umkk_threshold_is_inclusive(self) -> None:
        for flagged, share, meets in ((40, 0.4, True), (39, 0.39, False)):
            spec = {"infra_capex_items": [{"qty": flagged, "unit_price": 1, "is_umkk_pdn": True}, {"qty": 100 - flagged, "unit_price": 1}]}
            check = ps.compute_tco_and_commercial(spec)["internal_capex_target"]
            self.assertEqual((check["umkk_pdn_share"], check["meets_40pct_umkk_target"]), (share, meets))
        for group, item in (("support_capex_items", {"qty": 1, "unit_price": 1, "is_umkk_pdn": True}),
                            ("personnel_items", {"qty": 1, "months": 1, "unit_rate": 1, "is_umkk_pdn": True})):
            self.assertEqual(ps.compute_tco_and_commercial({group: [item]})["internal_capex_target"]["umkk_pdn_share"], 1.0)

    def test_unflagged_items_never_count_as_domestic(self) -> None:
        for group, item in (("support_capex_items", {"qty": 1, "unit_price": 1}), ("infra_capex_items", {"qty": 1, "unit_price": 1}),
                            ("personnel_items", {"qty": 1, "months": 1, "unit_rate": 1})):
            self.assertEqual(ps.compute_tco_and_commercial({group: [item]})["internal_capex_target"]["umkk_pdn_share"], 0)

    def test_opex_only_estimate_has_no_umkk_claim(self) -> None:
        result = ps.compute_tco_and_commercial({"annual_opex_items": [{"annual_cost": 100}], "years": 1})
        self.assertEqual(result["internal_capex_target"], {"umkk_pdn_share": 0.0, "meets_40pct_umkk_target": False})
        self.assertEqual(result["capex_breakdown"]["provider_bid_pre_tax"], 0)

    def test_defaults_are_the_documented_ones(self) -> None:
        explicit = {"years": 3, "discount_rate": 0.08, "fx_shock_pct": 0.10, "ppn_rate": 0.11, "target_margin_pct": 0.20, "apply_margin_to_capex": True}
        items = {"infra_capex_items": [{"qty": 1, "unit_price": 100}], "annual_opex_items": [{"annual_cost": 10}]}
        implicit = ps.compute_tco_and_commercial(items)
        declared = ps.compute_tco_and_commercial({**items, **explicit})
        for key in ("capex_breakdown", "tco_multi_year"):
            self.assertEqual(implicit[key], declared[key])
        self.assertNotEqual(implicit["scenario_assumptions"], declared["scenario_assumptions"])

    def test_rate_bounds(self) -> None:
        for field, good, bad in (("discount_rate", (0, 1), (-0.01, 1.01)), ("fx_shock_pct", (0, 10), (-0.1, 10.1)), ("ppn_rate", (0, 1), (-0.1, 1.1)),
                                 ("target_margin_pct", (0, 0.95), (-0.1, 0.96, 1, "0.2", True, None, float("inf")))):
            for value in good:
                ps.compute_tco_and_commercial({**COST, field: value})
            for value in bad:
                with self.subTest(field=field, value=value), self.assertRaises(ps.InvalidInput):
                    ps.compute_tco_and_commercial({**COST, field: value})
        for years, error in ((0, ValueError), (11, ValueError), (2.9, ps.InvalidInput), ("3", ps.InvalidInput), (True, ps.InvalidInput)):
            with self.assertRaises(error):
                ps.compute_tco_and_commercial({**COST, "years": years})
        for years in (1, 10):
            self.assertEqual(len(ps.compute_tco_and_commercial({**COST, "years": years})["tco_multi_year"]["annual_opex_schedule"]), years)
        with self.assertRaises(ps.InvalidInput):
            ps.compute_tco_and_commercial({**COST, "annual_opex_items": [{"annual_cost": 1, "annual_uplift_pct": -0.95}]})

    def test_cost_fields(self) -> None:
        for value in (-1, float("nan"), float("inf"), "x", None, True, [1]):
            with self.subTest(value=value), self.assertRaises(ps.InvalidInput):
                ps.compute_tco_and_commercial({"infra_capex_items": [{"qty": 1, "unit_price": value}]})
        numeric_text = ps.compute_tco_and_commercial({"infra_capex_items": [{"qty": "2", "unit_price": "50"}]})
        self.assertEqual(numeric_text["capex_breakdown"]["infra_capex"], 100)
        for field in ("personnel_items", "infra_capex_items", "support_capex_items", "annual_opex_items"):
            for value in ({}, "x", [1]):
                with self.assertRaises(ps.InvalidInput):
                    ps.compute_tco_and_commercial({**COST, field: value})


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["engine", *args]), contextlib.redirect_stdout(output):
            return ps.main(), output.getvalue()

    def test_every_mode(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "x.json"
            path.write_text(json.dumps(CAPACITY), encoding="utf-8")
            self.assertEqual(json.loads(self.run_cli("--size-capacity", str(path))[1])["scenarios"]["stress"]["total_vcpu"], 150)
            path.write_text(json.dumps(COST), encoding="utf-8")
            code, output = self.run_cli("--model-tco", str(path))
            self.assertEqual((code, json.loads(output)["capex_breakdown"]["ppn_amount"]), (0, 55_000_000))
        code, output = self.run_cli("--self-test")
        report = json.loads(output)
        self.assertEqual((code, report["failed"]), (0, 0))
        self.assertTrue(report["all_passed"] and all(item["passed"] for item in report["results"]))
        self.assertIn("usage", self.run_cli()[1])


if __name__ == "__main__":
    unittest.main()

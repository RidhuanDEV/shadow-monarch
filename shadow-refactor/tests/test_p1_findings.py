"""P1 regression tests for the 12 December review: commit-before-publish ordering and dirty-baseline rollback."""
from __future__ import annotations

import copy
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import refactor_characterization_gate as rcg  # noqa: E402

NODE = shutil.which("node")
GOLDEN = {
    "precedents_inspected": ["src/orders/discount.ts:10-65"],
    "invariants_locked": ["Returns exact 422 envelope on negative qty"],
    "characterization_suite": {"cases_count": 3, "before_suite": "discount-v1", "after_suite": "discount-v1",
                               "before_fixture": "cents", "after_fixture": "cents",
                               "before_oracle": "422", "after_oracle": "422",
                               "before_snapshot": "initial", "after_snapshot": "initial",
                               "before_refactor_exit_code": 0, "after_refactor_exit_code": 0},
    "changed_files": ["src/orders/pricing.ts"],
    "allowed_scope_files": ["src/orders/pricing.ts"],
    "silent_contract_changes": [],
    "introduces_new_architecture_pattern": False,
    "rollback": "Reverse only owned hunks against the captured dirty baseline after approval.",
    "baseline_hash": "baseline-a",
    "rollback_base_hash": "baseline-a",
}


class CommitBeforePublishTests(unittest.TestCase):
    """Finding 1: side effects start only after the commit has completed, and never after a failed commit."""

    def test_reference_helper_waits_for_commit_completion(self) -> None:
        if NODE is None:
            self.skipTest("node is not installed")
        text = (ROOT / "references" / "04-side-effect-ordering-dead-code-and-scope-discipline.md").read_text(encoding="utf-8")
        block = next(body for body in re.findall(r"```(?:ts|typescript)\n(.*?)```", text, re.S)
                     if "completeOrderPreservingOrder" in body)
        checks = r"""
import assert from 'node:assert/strict'
await verifySideEffectOrderingInvariant()
const events: string[] = []
const ports = (commitFails: boolean): OrderCompletionPorts => ({
  saveAndCommit: async () => {
    events.push('commit.start')
    await new Promise<void>(resolve => setTimeout(resolve, 5))
    if (commitFails) throw new Error('commit failed')
    events.push('commit.done')
  },
  invalidateCache: async () => { events.push('cache') },
  enqueueWebhook: async () => { events.push('webhook') },
})
await completeOrderPreservingOrder(ports(false), 'o1')
assert.deepEqual(events, ['commit.start', 'commit.done', 'cache', 'webhook'])
events.length = 0
await assert.rejects(completeOrderPreservingOrder(ports(true), 'o2'), /commit failed/)
assert.deepEqual(events, ['commit.start'])
// The invariant must catch an implementation that publishes before the commit finishes.
completeOrderPreservingOrder = async (p: OrderCompletionPorts, id: string): Promise<void> => {
  void p.saveAndCommit(id)
  await p.invalidateCache(id)
  await p.enqueueWebhook(id)
}
await assert.rejects(verifySideEffectOrderingInvariant(), /SIDE_EFFECT_ORDER_BROKEN/)
"""
        proc = subprocess.run([NODE, "--input-type=module-typescript", "-"], input=block + checks,
                              capture_output=True, text=True, encoding="utf-8", timeout=30, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)


class DirtyBaselineRollbackTests(unittest.TestCase):
    """Finding 2: rollback must be bound to the captured baseline, never to whole-file checkout."""

    def test_golden_plan_passes(self) -> None:
        self.assertTrue(rcg.verify_refactor_plan(copy.deepcopy(GOLDEN))["valid"])

    def test_whole_file_checkout_or_unbound_baseline_is_rejected(self) -> None:
        cases = {
            "checkout": {"rollback": "git checkout -- src/orders/pricing.ts"},
            "moved baseline": {"rollback_base_hash": "baseline-b"},
            "missing baseline": {"baseline_hash": ""},
        }
        for name, change in cases.items():
            with self.subTest(case=name):
                plan = {**copy.deepcopy(GOLDEN), **change}
                result = rcg.verify_refactor_plan(plan)
                self.assertFalse(result["valid"])
                expected = "Missing explicit 'rollback'" if name == "checkout" else "BLOCKED_ROLLBACK_CONFLICT"
                self.assertTrue(any(expected in error for error in result["errors"]), result["errors"])

    def test_placeholder_or_changed_equivalence_evidence_is_rejected(self) -> None:
        for key, value in (("after_fixture", "dollars"), ("before_snapshot", "<fill in>")):
            with self.subTest(key=key):
                plan = copy.deepcopy(GOLDEN)
                plan["characterization_suite"][key] = value
                result = rcg.verify_refactor_plan(plan)
                self.assertFalse(result["valid"])
                self.assertTrue(any("INSUFFICIENT_EQUIVALENCE_EVIDENCE" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()

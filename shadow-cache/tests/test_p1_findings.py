"""P1 regression tests for the 12 December review: epoch invalidation and collision-free tenant keys."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "references" / "02-redis-l1-l2-and-tenant-partitioning.md"
NODE = shutil.which("node")


def ts_block(marker: str) -> str:
    """Key and epoch helpers only: the LRU class uses parameter properties that Node cannot strip."""
    for body in re.findall(r"```(?:ts|typescript)\n(.*?)```", REFERENCE.read_text(encoding="utf-8"), re.S):
        if marker in body:
            return body.split("export class BoundedL1Cache", 1)[0]
    raise AssertionError(f"{marker} code block missing from {REFERENCE.name}")


def run_ts(source: str) -> subprocess.CompletedProcess[str]:
    if NODE is None:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run([NODE, "--input-type=module-typescript", "-"], input=source, capture_output=True,
                          text=True, encoding="utf-8", timeout=30, check=False)


PARTS = """
const parts = (overrides: Partial<CacheKeyParts> = {}): CacheKeyParts => ({
  env: 'prod', tenantId: 't1', domain: 'orders', schemaVersion: 1, entityId: 'o1',
  principal: 'u1', permissionRevision: 'r1', epoch: 'e1', ...overrides,
})
"""


class EpochInvalidationTests(unittest.TestCase):
    """Finding 1: the first invalidation and lost metadata must both yield a new epoch."""

    def test_first_invalidation_and_lost_epoch_never_reuse_old_keys(self) -> None:
        checks = PARTS + r"""
import assert from 'node:assert/strict'
const data = new Map<string, string>()
const store: EpochStore = {
  readPrimary: async key => data.get(key) ?? null,
  setIfAbsent: async (key, value) => { if (!data.has(key)) data.set(key, value) },
  replace: async (key, value) => { data.set(key, value) },
}
const first = await captureEpoch(store, 'epoch:t1:orders')
assert.ok(first)
assert.equal(await captureEpoch(store, 'epoch:t1:orders'), first)
await invalidate(store, 'epoch:t1:orders')
const second = await captureEpoch(store, 'epoch:t1:orders')
assert.ok(second && second !== first)
data.clear()
const third = await captureEpoch(store, 'epoch:t1:orders')
assert.ok(third && third !== first && third !== second)
const keys = [first, second, third].map(epoch => buildVersionedCacheKey(parts({ epoch: epoch ?? '' })))
assert.equal(new Set(keys).size, 3)
"""
        proc = run_ts(ts_block("captureEpoch") + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)


class TenantKeyCollisionTests(unittest.TestCase):
    """Finding 2: distinct tenant and principal identifiers must never share a key."""

    def test_distinct_identifiers_map_to_distinct_keys(self) -> None:
        checks = PARTS + r"""
import assert from 'node:assert/strict'
const tenants = ['a:b', 'a_b', 'a b', 'a%3Ab', 'A:b', 'tenant', 'tenant:x', 'public', 'a/b', 'a%2Fb']
const keys = tenants.map(tenantId => buildVersionedCacheKey(parts({ tenantId })))
assert.equal(new Set(keys).size, tenants.length)
assert.notEqual(buildVersionedCacheKey(parts({ principal: 'u1:r1' , permissionRevision: 'x' })),
                buildVersionedCacheKey(parts({ principal: 'u1', permissionRevision: 'r1:x' })))
for (const bad of [parts({ tenantId: '' }), parts({ entityId: 'x'.repeat(257) }), parts({ schemaVersion: 0 }),
                   parts({ schemaVersion: 1.5 })]) {
  assert.throws(() => buildVersionedCacheKey(bad))
}
"""
        proc = run_ts(ts_block("buildVersionedCacheKey") + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()

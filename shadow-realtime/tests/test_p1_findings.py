"""P1 regression tests for the 12 December review: byte-bounded queues and revocation without pub/sub."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"
NODE = shutil.which("node")


def ts_block(reference: str, marker: str) -> str:
    text = (REFERENCES / reference).read_text(encoding="utf-8")
    for body in re.findall(r"```(?:ts|typescript)\n(.*?)```", text, re.S):
        if marker in body:
            return body
    raise AssertionError(f"{marker} code block missing from {reference}")


def run_ts(source: str) -> subprocess.CompletedProcess[str]:
    if NODE is None:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run([NODE, "--input-type=module-typescript", "-"], input=source, capture_output=True,
                          text=True, encoding="utf-8", timeout=30, check=False)


class BoundedQueueTests(unittest.TestCase):
    """Finding 1: eviction continues until both the frame and the byte limits hold."""

    def test_queue_never_exceeds_limits_after_eviction(self) -> None:
        checks = r"""
import assert from 'node:assert/strict'
const f = (seq: number, payloadBytes: number, droppable: boolean): QueuedRealtimeFrame => ({ seq, payloadBytes, droppable })
const limits = { maxFrames: 10, maxTotalBytes: 1000 }
const two = [f(1, 400, true), f(2, 400, true)]
assert.equal(enqueueBoundedRealtimeFrame(two, f(3, 700, false), limits), 'COALESCED_DROPPED')
assert.deepEqual(two.map(x => x.seq), [3])
const blocked = [f(1, 600, false)]
assert.equal(enqueueBoundedRealtimeFrame(blocked, f(2, 500, false), limits), 'DISCONNECT_SLOW_CONSUMER')
assert.deepEqual(blocked.map(x => x.seq), [1])
let state = 7
const next = (n: number): number => { state = (state * 1103515245 + 12345) % 2147483648; return 1 + (state % n) }
for (let round = 0; round < 500; round++) {
  const lim = { maxFrames: next(6), maxTotalBytes: 200 + next(800) }
  const queue: QueuedRealtimeFrame[] = []
  for (let i = 0; i < 12; i++) {
    const before = queue.slice()
    const incoming = f(i, next(lim.maxTotalBytes), next(2) === 1)
    const result = enqueueBoundedRealtimeFrame(queue, incoming, lim)
    assert.ok(queue.length <= lim.maxFrames, `frames ${round}/${i}`)
    assert.ok(queue.reduce((s, x) => s + x.payloadBytes, 0) <= lim.maxTotalBytes, `bytes ${round}/${i}`)
    if (result === 'DISCONNECT_SLOW_CONSUMER') assert.deepEqual(queue, before)
    if (!queue.includes(incoming)) assert.notEqual(result, 'ENQUEUED')
  }
}
"""
        block = ts_block("04-slow-consumer-backpressure-jitter-and-crdt-sync.md", "enqueueBoundedRealtimeFrame")
        proc = run_ts(block + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)


class RevocationWithoutControlChannelTests(unittest.TestCase):
    """Finding 2: when pub/sub is lost, the lease check on every send still blocks delivery."""

    def test_expired_or_unknown_authorization_blocks_each_send(self) -> None:
        checks = r"""
import assert from 'node:assert/strict'
const sent: string[] = []
const closed: string[] = []
const lease = { valid: true }
const sub = (connectionId: string, tenantId: string, authorizationCurrent: () => boolean): ActiveSubscription => ({
  connectionId, principalId: 'u9', tenantId, streamId: 's', isAlive: true, revoked: false, authorizationCurrent,
  closeWithReason: (code, reason) => { closed.push(`${connectionId}:${code}:${reason}`) },
  sendFrame: seq => { sent.push(`${connectionId}:${seq}`) },
})
const unreachable = new RealtimeAuthzDispatcher()
unreachable.register(sub('c2', 't1', () => { throw new Error('authority unreachable') }))
assert.throws(() => unreachable.dispatchToStream('t1', 's', 1, 'x'))
const hub = new RealtimeAuthzDispatcher()
hub.register(sub('c1', 't1', () => lease.valid))
hub.register(sub('c3', 't1', () => false))
assert.deepEqual(hub.dispatchToStream('t1', 's', 2, 'x'), { delivered: 1, blocked: 1 })
lease.valid = false
assert.deepEqual(hub.dispatchToStream('t1', 's', 3, 'x'), { delivered: 0, blocked: 2 })
assert.deepEqual(sent, ['c1:2'])
hub.register(sub('c4', 't2', () => true))
assert.equal(hub.revokePrincipal('u9', 't1'), 2)
assert.deepEqual(hub.dispatchToStream('t2', 's', 4, 'x'), { delivered: 1, blocked: 0 })
"""
        block = ts_block("03-mid-connection-auth-revocation-and-presence.md", "RealtimeAuthzDispatcher")
        proc = run_ts(block + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_reference_states_partition_contract(self) -> None:
        text = re.sub(r"\s+", " ", (REFERENCES / "03-mid-connection-auth-revocation-and-presence.md")
                      .read_text(encoding="utf-8"))
        for rule in ("On control-channel loss enforce the lease at every send",
                     "Fail closed on unknown authority",
                     "remaining lease plus clock skew during partition"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()

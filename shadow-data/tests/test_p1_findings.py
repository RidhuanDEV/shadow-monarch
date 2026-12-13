"""P1 regression tests for the 12 December review: commit-ordered CDC and fenced backfill cutover."""
from __future__ import annotations

import re
import shutil
import sqlite3
import subprocess
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"
NODE = shutil.which("node")


def flat(reference: str) -> str:
    return re.sub(r"\s+", " ", (REFERENCES / reference).read_text(encoding="utf-8"))


def run_ts(source: str) -> subprocess.CompletedProcess[str]:
    if NODE is None:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run([NODE, "--input-type=module-typescript", "-"], input=source, capture_output=True,
                          text=True, encoding="utf-8", timeout=30, check=False)


class CommitOrderedCdcTests(unittest.TestCase):
    """Finding 1: sequence IDs do not follow commit order, and projections must reject stale replays."""

    def test_reference_upsert_keeps_newer_version_on_out_of_order_replay(self) -> None:
        text = (REFERENCES / "05-cdc-outbox-and-event-time-pipelines.md").read_text(encoding="utf-8")
        statement = re.search(r"INSERT INTO search_documents_projection.*?;", text, re.S)
        self.assertIsNotNone(statement)
        sql = re.sub(r"\$\d+", "?", statement.group(0))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE search_documents_projection (doc_id TEXT PRIMARY KEY, tenant_id TEXT, title TEXT,"
                   " body TEXT, source_version INTEGER NOT NULL, updated_at TEXT)")
        for version, title in ((2, "PAID"), (1, "PENDING"), (3, "REFUNDED"), (3, "DUPLICATE")):
            db.execute(sql, ("o1", "t1", title, "", version, f"v{version}"))
        self.assertEqual(db.execute("SELECT title, source_version FROM search_documents_projection").fetchone(),
                         ("REFUNDED", 3))

    def test_reference_forbids_max_id_watermarks(self) -> None:
        text = flat("05-cdc-outbox-and-event-time-pipelines.md")
        for rule in ("A sequence can allocate 10 before 11 yet commit 10 last",
                     "Never advance past unseen commits on MAX(id) alone",
                     "persist offsets after durable effects"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


class FencedBackfillCutoverTests(unittest.TestCase):
    """Finding 2: checkpoints follow committed batches, and cutover waits for fenced legacy writers."""

    def test_checkpoint_never_advances_past_an_uncommitted_batch(self) -> None:
        text = (REFERENCES / "03-chunked-resumable-backfills-and-reconciliation.md").read_text(encoding="utf-8")
        block = next(body for body in re.findall(r"```(?:ts|typescript)\n(.*?)```", text, re.S)
                     if "runThrottledResumableBackfill" in body)
        checks = r"""
import assert from 'node:assert/strict'
const rows = ['1', '2', '3', '4'].map(id => ({ id }))
const events: string[] = []
const options = (failOn: string | null): BackfillRunnerOptions => ({
  startCursor: '0', batchSize: 2, basePauseMs: 0, maxReplicaLagMs: 1000,
  fetchBatchAfterId: async (lastId, limit) => rows.filter(row => Number(row.id) > Number(lastId)).slice(0, limit),
  updateBatchIdempotently: async ids => {
    await new Promise<void>(resolve => setTimeout(resolve, 2))
    if (failOn !== null && ids.includes(failOn)) throw new Error('commit failed')
    events.push('commit:' + ids.join(','))
    return ids.length
  },
  saveCheckpoint: async (cursor, total) => { events.push(`checkpoint:${cursor}:${total}`) },
  readDbHealth: async () => ({ replicaLagMs: 0, activeLockWaits: 0 }),
})
const done = await runThrottledResumableBackfill(options(null))
assert.deepEqual(done, { lastCursor: '4', totalUpdated: 4, throttlePauses: 0 })
assert.deepEqual(events, ['commit:1,2', 'checkpoint:2:2', 'commit:3,4', 'checkpoint:4:4'])
events.length = 0
await assert.rejects(runThrottledResumableBackfill(options('3')), /commit failed/)
assert.deepEqual(events, ['commit:1,2', 'checkpoint:2:2'])
"""
        proc = run_ts(block + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_reference_requires_fencing_before_cutover(self) -> None:
        text = flat("03-chunked-resumable-backfills-and-reconciliation.md")
        for rule in ("Fence legacy writers before final reconciliation",
                     "Hold cutover on any drift",
                     "A sweep alone cannot cover later commits"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()

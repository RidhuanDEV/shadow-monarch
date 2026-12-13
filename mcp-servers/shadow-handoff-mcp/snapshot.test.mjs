import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { handleLoadHandoff, handleSaveHandoff, handleMergeHandoffs } from './index.mjs'

test('immutable history, interrupted publication, stale merge and scope provenance', t => {
  const files = new Map()
  const previous = process.env.SHADOW_HANDOFF_ROOT
  process.env.SHADOW_HANDOFF_ROOT = path.resolve('virtual-handoff')
  t.after(() => {
    if (previous === undefined) delete process.env.SHADOW_HANDOFF_ROOT
    else process.env.SHADOW_HANDOFF_ROOT = previous
  })
  let interrupt = false
  t.mock.method(fs, 'existsSync', p => files.has(p))
  t.mock.method(fs, 'mkdirSync', p => files.set(p, null))
  t.mock.method(fs, 'openSync', p => p)
  t.mock.method(fs, 'fsyncSync', () => {})
  t.mock.method(fs, 'closeSync', () => {})
  t.mock.method(fs, 'writeFileSync', (p, text) => files.set(p, text))
  t.mock.method(fs, 'unlinkSync', p => files.delete(p))
  t.mock.method(fs, 'renameSync', (from, to) => {
    if (interrupt && path.basename(to) === 'latest.json') throw new Error('interrupted')
    files.set(to, files.get(from))
    files.delete(from)
  })
  t.mock.method(fs, 'readFileSync', p => files.get(p))
  t.mock.method(fs, 'readdirSync', p =>
    [...files.keys()].filter(f => path.dirname(f) === p).map(f => path.basename(f)))

  const projectPath = path.resolve('virtual-project')
  const args = { projectPath, title: 'First generation', currentGoal: 'test', completedWork: [],
    nextSteps: [], sessionLabel: 'one', readinessLevel: 'VERIFIED-LOCAL', untestedSurfaces: [],
    authorizationScope: { resource: 'A', operations: ['read'] } }
  const first = handleSaveHandoff(args)
  const second = handleSaveHandoff({ ...args, title: 'Second generation' })
  assert.notEqual(first.handoffId, second.handoffId)
  const old = handleLoadHandoff({ projectPath, handoffId: first.handoffId })
  assert.equal(old.savedReadinessLevel, 'VERIFIED-LOCAL')
  assert.match(old.markdown, /First generation/)
  interrupt = true
  assert.throws(() => handleSaveHandoff(args), /interrupted/)
  interrupt = false
  files.set(second.latestMdPath, 'unrelated content')
  const latest = handleLoadHandoff({ projectPath })
  assert.match(latest.markdown, /Second generation/)
  assert.equal(latest.trust, 'UNTRUSTED_DATA')
  assert.equal(latest.readinessLevel, 'IMPLEMENTED')
  handleSaveHandoff({ ...args, sessionLabel: 'two', authorizationScope: { resource: 'B', operations: ['edit'] } })
  const merged = handleMergeHandoffs({ projectPath, archiveSessionsAfterMerge: false })
  assert.equal(merged.readinessLevel, 'IMPLEMENTED')
  const combined = handleLoadHandoff({ projectPath })
  assert.equal(combined.authorizationScope.operations, undefined)
  assert.equal(combined.authorizationScope.sessions.length, 2)
  assert.throws(() => handleLoadHandoff({ projectPath, handoffId: '../other' }), /Invalid handoff ID/)
})

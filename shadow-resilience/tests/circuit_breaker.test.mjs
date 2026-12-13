import assert from 'node:assert/strict'
import test from 'node:test'
import { CircuitBreaker } from '../scripts/circuit_breaker.ts'

test('late completions cannot close an open circuit or release a probe', async () => {
  let now = 0
  const b = new CircuitBreaker(1, 10, e => e.message === 'timeout' ? 'dependency' : 'unknown', () => now)
  const late = Promise.withResolvers()
  const stale = Promise.withResolvers()
  const first = b.execute(() => late.promise)
  const second = b.execute(() => stale.promise)
  await assert.rejects(b.execute(async () => { throw Error('timeout') }))
  late.resolve()
  await first
  assert.equal(b.getState(), 'OPEN')
  now = 10
  const probe = Promise.withResolvers()
  const current = b.execute(() => probe.promise)
  stale.resolve()
  await second
  await assert.rejects(b.execute(async () => 1), /CIRCUIT_OPEN/)
  probe.reject(Error('timeout'))
  await assert.rejects(current)
  assert.equal(b.getState(), 'OPEN')
  now = 20
  await assert.rejects(b.execute(async () => { throw Error('abort') }))
  assert.equal(b.getState(), 'HALF_OPEN')
  await b.execute(async () => 1)
  assert.equal(b.getState(), 'CLOSED')
})

test('business failures do not trip the circuit', async () => {
  const b = new CircuitBreaker(1, 10, () => 'business')
  await assert.rejects(b.execute(async () => { throw Error('invalid') }))
  assert.equal(b.getState(), 'CLOSED')
})

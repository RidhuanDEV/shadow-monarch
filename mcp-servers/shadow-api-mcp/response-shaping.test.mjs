import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { REDACTED, isSensitiveName, parseMaxBodyBytes, redactUrl, shapeBody } from './response-shaping.mjs'

const server = fileURLToPath(new URL('./index.mjs', import.meta.url))

test('sensitive names: recall probes are masked', () => {
  for (const name of ['Authorization', 'set-cookie', 'Cookie', 'x-api-key', 'X-Auth-Token', 'access_token',
    'refreshToken', 'id_token', 'password', 'newPassword', 'client_secret', 'apiKey', 'otp', 'NIK', 'session_id']) {
    assert.equal(isSensitiveName(name), true, name)
  }
})

test('sensitive names: precision probes stay visible', () => {
  for (const name of ['token_type', 'tokenCount', 'expires_in', 'next_page_token', 'pageToken', 'content-type',
    'username', 'email', 'secretary', 'passwordPolicy', 'cookieConsent', 'opinion', 'pinned']) {
    assert.equal(isSensitiveName(name), false, name)
  }
})

test('JSON body is masked at any depth and cut at a UTF-8 boundary', () => {
  const raw = JSON.stringify({ data: [{ user: { name: 'é'.repeat(40), password: 'p1' } }], token_type: 'Bearer' })
  const whole = shapeBody(raw, { maxBodyBytes: 0, redact: true })
  assert.equal(whole.body.data[0].user.password, REDACTED)
  assert.equal(whole.body.token_type, 'Bearer')
  assert.equal(whole.bodyTruncated, false)

  const cut = shapeBody(raw, { maxBodyBytes: 21, redact: true })
  assert.equal(cut.bodyTruncated, true)
  assert.ok(Buffer.byteLength(cut.body) <= 21)
  assert.ok(!cut.body.includes('�'))
  assert.equal(cut.bodyBytes, Buffer.byteLength(JSON.stringify(whole.body)))
})

test('redact=false keeps the raw values; text bodies are only cut', () => {
  assert.equal(shapeBody('{"password":"p1"}', { maxBodyBytes: 0, redact: false }).body.password, 'p1')
  assert.deepEqual(shapeBody('plain text', { maxBodyBytes: 5, redact: true }),
    { body: 'plain', bodyBytes: 10, bodyTruncated: true, bodyRedacted: false })
})

test('query values and URL passwords are masked', () => {
  const url = redactUrl('http://u:pw@localhost/x?api_key=k1&page=2')
  assert.ok(!url.includes('k1') && !url.includes(':pw@'))
  assert.match(url, /page=2/)
})

test('maxBodyBytes rejects invalid values', () => {
  assert.equal(parseMaxBodyBytes(undefined), 16384)
  assert.equal(parseMaxBodyBytes(0), 0)
  for (const bad of [-1, 1.5, '100']) assert.throws(() => parseMaxBodyBytes(bad))
})

function callTool(args) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [server], { stdio: ['pipe', 'pipe', 'pipe'] })
    let out = ''
    child.stdout.on('data', (chunk) => { out += chunk })
    child.on('close', (code) => {
      try {
        assert.equal(code, 0)
        const lines = out.trim().split('\n')
        assert.equal(lines.length, 1, 'stdout must hold JSON-RPC only')
        resolve(JSON.parse(lines[0]).result)
      } catch (error) { reject(error) }
    })
    child.stdin.end(`${JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'test_api_endpoint', arguments: args } })}\n`)
  })
}

async function withFixture(t) {
  const body = JSON.stringify({ access_token: 'SECRET-T', items: Array.from({ length: 2000 }, (_, id) => ({ id })) })
  const httpServer = http.createServer((_req, res) => {
    res.writeHead(200, { 'content-type': 'application/json', 'set-cookie': 'sid=SECRET-C' })
    res.end(body)
  })
  await new Promise((resolve) => httpServer.listen(0, '127.0.0.1', resolve))
  t.after(() => httpServer.close())
  return { url: `http://127.0.0.1:${httpServer.address().port}/list?token=SECRET-Q`, body }
}

test('test_api_endpoint masks secrets and cuts the body by default', async (t) => {
  const { url, body } = await withFixture(t)
  const result = await callTool({ url, method: 'GET' })
  assert.equal(result.isError, false)
  const text = result.content[0].text
  for (const secret of ['SECRET-T', 'SECRET-C', 'SECRET-Q']) assert.ok(!text.includes(secret), secret)
  const out = JSON.parse(text)
  assert.equal(out.redaction, 'ON')
  assert.equal(out.response.headers['set-cookie'], REDACTED)
  assert.equal(out.response.bodyTruncated, true)
  assert.equal(out.response.bodyBytes, Buffer.byteLength(body.replace('SECRET-T', REDACTED)))
  assert.ok(Buffer.byteLength(out.response.body) <= 16384)
})

test('test_api_endpoint keeps the old full output only when asked', async (t) => {
  const { url } = await withFixture(t)
  const out = JSON.parse((await callTool({ url, method: 'GET', maxBodyBytes: 0, redact: false })).content[0].text)
  assert.equal(out.redaction, 'OFF')
  assert.equal(out.response.body.access_token, 'SECRET-T')
  assert.equal(out.response.body.items.length, 2000)
})

test('outputPath writes the masked body to a new file inside projectRoot', async (t) => {
  const { url } = await withFixture(t)
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-api-shaping-'))
  const file = path.join(root, 'body.json')
  t.after(() => { fs.rmSync(file, { force: true }); fs.rmdirSync(root) })

  const out = JSON.parse((await callTool({ url, method: 'GET', projectRoot: root, outputPath: 'body.json' })).content[0].text)
  assert.equal(out.response.bodySavedTo, fs.realpathSync(file))
  const saved = JSON.parse(fs.readFileSync(file, 'utf8'))
  assert.equal(saved.items.length, 2000)
  assert.equal(saved.access_token, REDACTED)

  for (const outputPath of ['body.json', '../escape.json']) {
    const again = await callTool({ url, method: 'GET', projectRoot: root, outputPath })
    assert.equal(again.isError, true, outputPath)
  }
})

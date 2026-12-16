import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { REDACTED, capLists, isSensitiveName, parseMaxBodyBytes, parseMaxItems, redactJsonKeepShape, redactUrl, shapeBody } from './response-shaping.mjs'
import { spawnSync } from 'node:child_process'

const server = fileURLToPath(new URL('./index.mjs', import.meta.url))

test('sensitive names: recall probes are masked', () => {
  for (const name of ['Authorization', 'set-cookie', 'Cookie', 'x-api-key', 'X-Auth-Token', 'access_token',
    'refreshToken', 'id_token', 'password', 'newPassword', 'client_secret', 'apiKey', 'otp', 'NIK', 'session_id',
    'secret_key', 'secretKey', 'aws_secret_access_key', 'accessKey', 'signingKey', 'credentials', 'jwt',
    'refresh_tokens', 'api_keys', 'cookies', 'X-Amz-Signature', 'sig', 'auth', 'passphrase']) {
    assert.equal(isSensitiveName(name), true, name)
  }
})

test('sensitive names: precision probes stay visible', () => {
  for (const name of ['token_type', 'tokenCount', 'expires_in', 'next_page_token', 'pageToken', 'content-type',
    'username', 'email', 'secretary', 'passwordPolicy', 'cookieConsent', 'opinion', 'pinned',
    'max_tokens', 'total_tokens', 'prompt_tokens', 'primaryKey', 'publicKey', 'accessKeyId', 'keys', 'author',
    'signatureAlgorithm', 'tokenizer', 'status', 'address', 'settings']) {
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

test('capLists cuts nested lists and reports their full length', () => {
  const result = { status: 'DRIFT_FOUND', operations: { missing: [1, 2, 3], changed: [1] }, systems: [{ paths: ['a', 'b', 'c'] }] }
  assert.deepEqual(capLists(result, 2), {
    status: 'DRIFT_FOUND',
    operations: { missing: [1, 2], changed: [1] },
    systems: [{ paths: ['a', 'b'] }],
    truncated: true,
    listTotals: { 'operations.missing': 3, 'systems[0].paths': 3 },
  })
  assert.deepEqual(capLists({ issues: [1] }, 2), { issues: [1], truncated: false })
  assert.equal(capLists(result, 0), result)
  assert.equal(parseMaxItems(undefined), 100)
  assert.throws(() => parseMaxItems(-1))
})

test('validate_openapi_spec reports total issues when the list is cut', (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-api-items-'))
  const file = path.join(root, 'openapi.json')
  t.after(() => { fs.rmSync(file, { force: true }); fs.rmdirSync(root) })
  const paths = Object.fromEntries(Array.from({ length: 150 }, (_, i) => [`/r${i}`, { get: { responses: { 200: { description: 'OK' } } } }]))
  fs.writeFileSync(file, JSON.stringify({ openapi: '3.1.0', info: { title: 'T', version: '1' }, paths }))
  const run = (extra) => {
    const result = spawnSync(process.execPath, [server], {
      input: `${JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'validate_openapi_spec', arguments: { projectRoot: root, specPath: file, ...extra } } })}\n`,
      encoding: 'utf8', timeout: 10_000,
    })
    const response = JSON.parse(result.stdout).result
    assert.equal(response.isError, false, response.content[0].text)
    return JSON.parse(response.content[0].text)
  }
  const cut = run({})
  assert.equal(cut.valid, false)
  assert.equal(cut.issues.length, 100)
  assert.equal(cut.truncated, true)
  assert.equal(cut.listTotals.issues, 150)
  assert.equal(cut.totalOperations, 150)
  assert.equal(run({ maxItems: 0 }).issues.length, 150)
})

test('form-encoded and NDJSON bodies are masked; other text reports bodyRedacted false', () => {
  const form = shapeBody('access_token=gho_abc&scope=repo&token_type=bearer', { maxBodyBytes: 0, redact: true })
  assert.equal(form.body, `access_token=${REDACTED}&scope=repo&token_type=bearer`)
  assert.equal(form.bodyRedacted, true)
  const ndjson = shapeBody('{"id":1,"token":"t1"}\n{"id":2,"token":"t2"}\n', { maxBodyBytes: 0, redact: true })
  assert.ok(!ndjson.body.includes('t1') && !ndjson.body.includes('t2'))
  assert.equal(ndjson.bodyRedacted, true)
  const html = shapeBody('<p>token: abc</p>', { maxBodyBytes: 0, redact: true })
  assert.equal(html.bodyRedacted, false)
  assert.equal(shapeBody('{"a":1}', { maxBodyBytes: 0, redact: false }).bodyRedacted, false)
})

test('redactUrl keeps the original encoding and repeated keys', () => {
  const plain = 'http://h/x?q=a%20b&tag=1&tag=2'
  assert.equal(redactUrl(plain), plain)
  assert.equal(redactUrl('http://h/x?q=a%20b&token=a&tag=1&token=b'), `http://h/x?q=a%20b&token=${REDACTED}&tag=1&token=${REDACTED}`)
})

test('OpenAPI examples keep their JSON types when masked', () => {
  assert.deepEqual(redactJsonKeepShape({ pin: 1234, apiKey: { id: 7, prefix: 'ab' }, tokens: ['a'], ok: true, name: 'n' }),
    { pin: 0, apiKey: { id: 0, prefix: REDACTED }, tokens: [REDACTED], ok: true, name: 'n' })
})

test('outputPath refuses dot-folders, short names and non-data files; saves non-JSON bytes as received', async (t) => {
  const png = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0xff, 0x00])
  const httpServer = http.createServer((_req, res) => { res.writeHead(200, { 'content-type': 'image/png' }); res.end(png) })
  await new Promise((resolve) => httpServer.listen(0, '127.0.0.1', resolve))
  t.after(() => httpServer.close())
  const url = `http://127.0.0.1:${httpServer.address().port}/img`
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-api-output-'))
  const file = path.join(root, 'img.png')
  t.after(() => { fs.rmSync(file, { force: true }); fs.rmdirSync(root) })

  for (const outputPath of ['.git/hooks/pre-commit', '.vscode/tasks.json', '.github/workflows/x.json', 'GIT~1/x.json', 'body', 'run.sh', 'a.json:stream']) {
    const out = await callTool({ url, method: 'GET', projectRoot: root, outputPath })
    assert.equal(out.isError, true, outputPath)
  }
  const out = JSON.parse((await callTool({ url, method: 'GET', projectRoot: root, outputPath: 'img.png' })).content[0].text)
  assert.equal(out.response.bodyRedacted, false)
  assert.ok(fs.readFileSync(file).equals(png))
})

test('outputPath in a missing folder is refused before the request', async (t) => {
  const { url } = await withFixture(t)
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-api-missing-'))
  t.after(() => fs.rmdirSync(root))
  const result = await callTool({ url, method: 'GET', projectRoot: root, outputPath: 'nope/body.json' })
  assert.equal(result.isError, true)
  assert.match(result.content[0].text, /folder for outputPath does not exist/)
})

test('recording to OpenAPI masks examples but keeps schema types', async (t) => {
  const httpServer = http.createServer((_req, res) => {
    res.writeHead(200, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ pin: 1234, apiKey: { id: 7, prefix: 'sk_live_SECRET' }, name: 'n' }))
  })
  await new Promise((resolve) => httpServer.listen(0, '127.0.0.1', resolve))
  t.after(() => httpServer.close())
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-api-record-'))
  const spec = path.join(root, 'openapi.json')
  t.after(() => { fs.rmSync(spec, { force: true }); fs.rmdirSync(root) })
  fs.writeFileSync(spec, JSON.stringify({ openapi: '3.1.0', info: { title: 'T', version: '1' }, paths: {} }))

  const url = `http://127.0.0.1:${httpServer.address().port}/login?api_key=QSECRET&page=2`
  const result = await callTool({ url, method: 'POST', body: { user: 'u', password: 'PSECRET' }, projectRoot: root, recordToOpenApiPath: spec, routePattern: '/login' })
  const out = JSON.parse(result.content[0].text)
  assert.equal(out.recordError, undefined, out.recordError)
  const written = fs.readFileSync(spec, 'utf8')
  for (const secret of ['QSECRET', 'PSECRET', 'sk_live_SECRET']) assert.ok(!written.includes(secret), secret)
  const op = JSON.parse(written).paths['/login'].post
  const schema = op.responses['200'].content['application/json'].schema
  assert.equal(schema.properties.pin.type, 'integer')
  assert.equal(schema.properties.apiKey.type, 'object')
  assert.deepEqual(Object.keys(schema.properties.apiKey.properties), ['id', 'prefix'])
})

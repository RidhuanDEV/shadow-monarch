// P0 of docs/adr/ADR-0001: measure what test_api_endpoint puts into the transcript.
// Local only (L1): a throwaway HTTP server on 127.0.0.1 with fake secrets; nothing is
// written to disk and the server and child process are closed in finally.
// Usage: node evals/mcp_output_size.mjs [path/to/shadow-api-mcp/index.mjs]
import { spawn } from 'node:child_process'
import http from 'node:http'
import { fileURLToPath } from 'node:url'

const serverPath = process.argv[2]
  || fileURLToPath(new URL('../mcp-servers/shadow-api-mcp/index.mjs', import.meta.url))
const FAKE_COOKIE = 'sid=FAKE-COOKIE-7f3a; HttpOnly'
const FAKE_TOKEN = 'FAKE-ACCESS-TOKEN-91bc'
const SIZES = { '1KiB': 1024, '100KiB': 100 * 1024, '2MiB': 2 * 1024 * 1024 }

function payload(bytes) {
  const items = []
  let size = 0
  for (let i = 0; size < bytes; i += 1) {
    const item = { id: i, name: `user-${i}`, email: `user${i}@example.test`, note: 'x'.repeat(40) }
    items.push(item)
    size += JSON.stringify(item).length + 1
  }
  return JSON.stringify({ access_token: FAKE_TOKEN, items })
}

function startFixture() {
  const bodies = Object.fromEntries(Object.entries(SIZES).map(([k, v]) => [k, payload(v)]))
  const server = http.createServer((req, res) => {
    const body = bodies[req.url.slice(1)] ?? '{}'
    res.writeHead(200, { 'content-type': 'application/json', 'set-cookie': FAKE_COOKIE })
    res.end(body)
  })
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)))
}

function callTool(name, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [serverPath], { stdio: ['pipe', 'pipe', 'pipe'] })
    let out = ''
    const timer = setTimeout(() => { child.kill(); reject(new Error('timeout')) }, 30_000)
    child.stdout.on('data', (chunk) => { out += chunk })
    child.on('close', () => {
      clearTimeout(timer)
      try { resolve(JSON.parse(out).result.content[0].text) } catch (e) { reject(e) }
    })
    child.stdin.end(`${JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args } })}\n`)
  })
}

const server = await startFixture()
try {
  const { port } = server.address()
  const rows = []
  for (const label of Object.keys(SIZES)) {
    const text = await callTool('test_api_endpoint', { url: `http://127.0.0.1:${port}/${label}`, method: 'GET' })
    const bytes = Buffer.byteLength(text)
    let compact = bytes
    try { compact = Buffer.byteLength(JSON.stringify(JSON.parse(text))) } catch { /* plain-text result */ }
    rows.push({
      tool: 'test_api_endpoint',
      response: label,
      bytes,
      tokensApprox: Math.round(bytes / 4),
      compactBytes: compact,
      cookieLeaked: text.includes('FAKE-COOKIE'),
      tokenLeaked: text.includes(FAKE_TOKEN),
    })
  }
  console.log('| Tool | Respons | Byte | Token (perkiraan, byte/4) | Byte tanpa indentasi | set-cookie bocor | token bocor |')
  console.log('|---|---|---:|---:|---:|---|---|')
  for (const r of rows) {
    console.log(`| ${r.tool} | ${r.response} | ${r.bytes} | ${r.tokensApprox} | ${r.compactBytes} | ${r.cookieLeaked ? 'ya' : 'tidak'} | ${r.tokenLeaked ? 'ya' : 'tidak'} |`)
  }
} finally {
  server.close()
}

// P0 of docs/adr/ADR-0001: measure what MCP tools put into the transcript.
// Local only (L1): a throwaway HTTP server on 127.0.0.1 with fake secrets and SQLite
// files in a new temp folder. The server, child processes and files are closed or
// removed one by one in finally (no recursive delete).
// Usage: node evals/mcp_output_size.mjs
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { fileURLToPath } from 'node:url'

const apiServer = fileURLToPath(new URL('../mcp-servers/shadow-api-mcp/index.mjs', import.meta.url))
const dbServer = fileURLToPath(new URL('../mcp-servers/shadow-db-mcp/index.mjs', import.meta.url))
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

function callTool(serverPath, name, args) {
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

function measure(tool, label, text) {
  const bytes = Buffer.byteLength(text)
  let pretty = bytes
  try { pretty = Buffer.byteLength(JSON.stringify(JSON.parse(text), null, 2)) } catch { /* plain-text result */ }
  return {
    tool, label, bytes, pretty,
    leaked: ['FAKE-COOKIE', FAKE_TOKEN].some((secret) => text.includes(secret)),
  }
}

// The path is recorded before the file exists, so cleanup still finds it if filling fails.
function sqliteFixture(dir, tableCount, created) {
  const file = path.join(dir, `t${tableCount}.sqlite`)
  created.push(file)
  const db = new DatabaseSync(file)
  try {
    const cols = Array.from({ length: 10 }, (_, i) => `c${i} TEXT`).join(', ')
    for (let t = 0; t < tableCount; t += 1) db.exec(`CREATE TABLE table_${t} (id INTEGER PRIMARY KEY, ${cols})`)
    db.exec('INSERT INTO table_0 (c0, c1) VALUES (' + `'${'y'.repeat(100 * 1024)}', '{"k":"${'z'.repeat(50 * 1024)}"}')`)
  } finally {
    db.close()
  }
  return file
}

const rows = []
const server = await startFixture()
try {
  const { port } = server.address()
  for (const label of Object.keys(SIZES)) {
    const text = await callTool(apiServer, 'test_api_endpoint', { url: `http://127.0.0.1:${port}/${label}`, method: 'GET' })
    rows.push(measure('test_api_endpoint', label, text))
  }
} finally {
  server.close()
}

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-mcp-size-'))
const files = []
try {
  for (const count of [20, 100, 300]) {
    const file = sqliteFixture(dir, count, files)
    const connectionString = `sqlite://${file}`
    rows.push(measure('inspect_database_schema', `${count} tabel`, await callTool(dbServer, 'inspect_database_schema', { connectionString })))
  }
  const sql = 'SELECT * FROM table_0'
  rows.push(measure('run_readonly_query', '1 baris, sel 100 KiB + JSON 50 KiB', await callTool(dbServer, 'run_readonly_query', { connectionString: `sqlite://${files[0]}`, sql })))
} finally {
  for (const file of files) fs.rmSync(file, { force: true })
  try {
    fs.rmdirSync(dir)
  } catch (error) {
    console.error(`Temp folder left behind: ${dir} (${error.code})`)
  }
}

console.log('| Tool | Kasus | Byte output | Token (perkiraan, byte/4) | Byte bila diindentasi | Rahasia bocor |')
console.log('|---|---|---:|---:|---:|---|')
for (const r of rows) {
  console.log(`| ${r.tool} | ${r.label} | ${r.bytes} | ${Math.round(r.bytes / 4)} | ${r.pretty} | ${r.leaked ? 'ya' : 'tidak'} |`)
}

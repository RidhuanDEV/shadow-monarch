import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { parseQueryArgs, parseSchemaArgs, shapeQueryResult, shapeSchema } from './output-shaping.mjs'

const server = fileURLToPath(new URL('./index.mjs', import.meta.url))

function sqlite(t, ddl) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'shadow-db-shaping-'))
  const file = path.join(dir, 'fixture.sqlite')
  t.after(() => { fs.rmSync(file, { force: true }); fs.rmdirSync(dir) })
  const db = new DatabaseSync(file)
  try { db.exec(ddl) } finally { db.close() }
  return `sqlite://${file}`
}

function call(name, args) {
  const result = spawnSync(process.execPath, [server], {
    input: `${JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args } })}\n`,
    encoding: 'utf8',
    timeout: 25_000,
  })
  assert.equal(result.status, 0, result.stderr)
  const response = JSON.parse(result.stdout.trim()).result
  return { response, text: response.content[0].text }
}

const manyTables = Array.from({ length: 200 }, (_, i) =>
  `CREATE TABLE t${i} (id INTEGER PRIMARY KEY, name TEXT, note TEXT${i ? `, parent_id INTEGER REFERENCES t${i - 1}(id)` : ''});`).join('\n')

test('inspect_database_schema summarizes 200 tables and returns detail on request', (t) => {
  const connectionString = sqlite(t, manyTables)
  const summary = call('inspect_database_schema', { connectionString })
  assert.equal(summary.response.isError, false, summary.text)
  const out = JSON.parse(summary.text)
  assert.equal(out.detail, 'summary')
  assert.equal(out.totalTables, 200)
  assert.equal(out.foreignKeyCount, 199)
  assert.deepEqual(out.tables.find((table) => table.name === 't5'), { name: 't5', columns: 4 })
  assert.ok(Buffer.byteLength(summary.text) < 12 * 1024, `${Buffer.byteLength(summary.text)} bytes`)

  const detail = JSON.parse(call('inspect_database_schema', { connectionString, tables: ['T5', 'missing'] }).text)
  assert.equal(detail.tables.length, 1)
  assert.equal(detail.tables[0].columns.length, 4)
  assert.deepEqual(detail.foreignKeys.map((fk) => `${fk.fromTable}->${fk.toTable}`).sort(), ['t5->t4', 't6->t5'])
  assert.deepEqual(detail.missingTables, ['missing'])

  const full = JSON.parse(call('inspect_database_schema', { connectionString, detail: 'full' }).text)
  assert.equal(full.tables.length, 200)
  assert.equal(full.tables[0].columns.length > 0, true)
})

test('small schemas stay full by default', () => {
  const schema = { engine: 'sqlite', totalTables: 1, tables: [{ name: 'a', columns: [{ name: 'id' }] }], foreignKeys: [] }
  assert.deepEqual(shapeSchema(schema), { ...schema, detail: 'full' })
  assert.equal(shapeSchema(schema, parseSchemaArgs({ detail: 'summary' })).detail, 'summary')
  assert.throws(() => parseSchemaArgs({ detail: 'all' }))
  assert.throws(() => parseSchemaArgs({ tables: 'a' }))
})

test('run_readonly_query cuts long cells and keeps chosen columns', (t) => {
  const connectionString = sqlite(t, `CREATE TABLE doc (id INTEGER, body TEXT, meta TEXT, blob BLOB);
    INSERT INTO doc VALUES (1, '${'y'.repeat(5000)}', '{"k":1}', x'00ff00ff');`)
  const out = JSON.parse(call('run_readonly_query', { connectionString, sql: 'SELECT * FROM doc' }).text)
  const [row] = out.returnedRows
  assert.equal(out.cellsTruncated, 2)
  assert.equal(row.body, `${'y'.repeat(1000)}…[+4000 chars]`)
  assert.equal(row.meta, '{"k":1}')
  assert.equal(row.blob, '[binary 4 bytes]')

  const picked = JSON.parse(call('run_readonly_query', { connectionString, sql: 'SELECT * FROM doc', columns: ['id', 'nope'], maxCellChars: 0 }).text)
  assert.deepEqual(picked.returnedRows, [{ id: 1 }])
  assert.deepEqual(picked.missingColumns, ['nope'])

  const raw = call('run_readonly_query', { connectionString, sql: 'SELECT * FROM doc', maxCellChars: 0 })
  assert.equal(JSON.parse(raw.text).returnedRows[0].body.length, 5000)
  assert.equal(call('run_readonly_query', { connectionString, sql: 'SELECT 1', maxCellChars: -1 }).response.isError, true)
})

test('JSON values in cells are measured in their serialized form', () => {
  const result = { returnedRows: [{ data: { list: Array.from({ length: 50 }, (_, i) => i) }, n: 7, d: null }] }
  const out = shapeQueryResult(result, parseQueryArgs({ maxCellChars: 10 }))
  assert.match(out.returnedRows[0].data, /^\{"list":\[0…\[\+140 chars\]$/)
  assert.equal(out.returnedRows[0].n, 7)
  assert.equal(out.returnedRows[0].d, null)
})

test('bad shaping arguments fail before any connection is opened', () => {
  // The DSN points at a closed local port: a connection attempt would fail with ECONNREFUSED instead.
  const connectionString = 'postgres://u:p@127.0.0.1:1/db'
  const query = call('run_readonly_query', { connectionString, sql: 'SELECT 1', maxCellChars: -1 })
  assert.equal(query.response.isError, true)
  assert.match(query.text, /maxCellChars/)
  const schema = call('inspect_database_schema', { connectionString, detail: 'everything' })
  assert.equal(schema.response.isError, true)
  assert.match(schema.text, /detail must be/)
})

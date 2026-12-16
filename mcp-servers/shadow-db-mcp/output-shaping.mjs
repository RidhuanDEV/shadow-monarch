// Keeps inspect_database_schema and run_readonly_query results inside a transcript
// budget (docs/adr/ADR-0001-mcp-dan-code-execution.md, P2 and P3). introspectSchema
// itself stays complete because the DBML, compare and ETL tools need every table.

export const SUMMARY_TABLE_THRESHOLD = 50
export const SUMMARY_NAME_LIMIT = 500
export const DEFAULT_MAX_CELL_CHARS = 1000

function stringList(value, name) {
  if (value === undefined) return null
  if (!Array.isArray(value) || value.some((item) => typeof item !== 'string' || !item)) {
    throw new Error(`${name} must be an array of names.`)
  }
  return value
}

// Parse before connecting, so a bad argument fails without touching the database.
export function parseSchemaArgs(args = {}) {
  const detail = args.detail ?? 'auto'
  if (!['auto', 'summary', 'full'].includes(detail)) throw new Error('detail must be auto, summary or full.')
  return { detail, wanted: stringList(args.tables, 'tables') }
}

export function shapeSchema(schema, { detail, wanted } = parseSchemaArgs()) {
  if (wanted) {
    const keys = new Set(wanted.map((name) => name.toLowerCase()))
    const tables = schema.tables.filter((table) => keys.has(table.name.toLowerCase()))
    const found = new Set(tables.map((table) => table.name.toLowerCase()))
    const touches = (name) => found.has(String(name).toLowerCase())
    return {
      engine: schema.engine,
      totalTables: schema.totalTables,
      detail: 'full',
      tables,
      foreignKeys: schema.foreignKeys.filter((fk) => touches(fk.fromTable) || touches(fk.toTable)),
      missingTables: wanted.filter((name) => !found.has(name.toLowerCase())),
    }
  }

  const summarize = detail === 'summary' || (detail === 'auto' && schema.totalTables > SUMMARY_TABLE_THRESHOLD)
  if (!summarize) return { ...schema, detail: 'full' }

  const listed = schema.tables.slice(0, SUMMARY_NAME_LIMIT)
  return {
    engine: schema.engine,
    totalTables: schema.totalTables,
    detail: 'summary',
    tables: listed.map((table) => ({ name: table.name, columns: table.columns.length })),
    tablesTruncated: schema.tables.length > listed.length,
    foreignKeyCount: schema.foreignKeys.length,
    hint: 'Pass tables: [...] for columns and foreign keys, tableFilter to narrow names, or generate_dbml_and_erd for the whole model in a file.',
  }
}

export function parseMaxCellChars(raw) {
  if (raw === undefined) return DEFAULT_MAX_CELL_CHARS
  if (!Number.isInteger(raw) || raw < 0) {
    throw new Error('maxCellChars must be a non-negative integer (0 means no limit).')
  }
  return raw
}

function shapeCell(value, maxCellChars, counter) {
  if (value instanceof Uint8Array) {
    counter.cells += 1
    return `[binary ${value.byteLength} bytes]`
  }
  if (maxCellChars === 0 || value === null || typeof value !== 'object' && typeof value !== 'string') return value
  const text = typeof value === 'string' ? value : JSON.stringify(value)
  if (text === undefined || text.length <= maxCellChars) return value
  counter.cells += 1
  return `${text.slice(0, maxCellChars)}…[+${text.length - maxCellChars} chars]`
}

export function parseQueryArgs(args = {}) {
  return { maxCellChars: parseMaxCellChars(args.maxCellChars), columns: stringList(args.columns, 'columns') }
}

export function shapeQueryResult(result, { maxCellChars, columns } = parseQueryArgs()) {
  const counter = { cells: 0 }
  const seen = new Set()
  const returnedRows = result.returnedRows.map((row) => {
    const out = {}
    for (const [key, value] of Object.entries(row)) {
      seen.add(key)
      if (!columns || columns.includes(key)) out[key] = shapeCell(value, maxCellChars, counter)
    }
    return out
  })
  return {
    ...result,
    returnedRows,
    cellsTruncated: counter.cells,
    ...(columns ? { missingColumns: returnedRows.length ? columns.filter((name) => !seen.has(name)) : [] } : {}),
  }
}

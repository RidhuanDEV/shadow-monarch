// Shapes an HTTP response before it reaches the agent transcript: sensitive headers,
// query values and fields are masked, and the body is cut to a byte budget.
// Everything returned by an MCP tool is copied into the transcript, so this is both a
// security boundary and a token budget (docs/adr/ADR-0001-mcp-dan-code-execution.md).

export const REDACTED = '[REDACTED]'
export const DEFAULT_MAX_BODY_BYTES = 16 * 1024

const SENSITIVE_EXACT = new Set([
  'authorization', 'proxyauthorization', 'auth', 'cookie', 'setcookie', 'password', 'passwd',
  'passphrase', 'apikey', 'xapikey', 'otp', 'nik', 'pin', 'privatekey', 'sessionid', 'jwt',
  'credential', 'signature', 'sig',
])
const SENSITIVE_SUFFIX = ['token', 'password', 'secret', 'apikey', 'privatekey', 'sessionid', 'credential', 'signature']
// "<qualifier>key" names that hold key material, e.g. secret_key, aws_secret_access_key, signingKey.
const KEY_QUALIFIERS = ['secret', 'access', 'private', 'signing', 'encryption', 'master', 'api']
// Pagination cursors end in "token" but carry no credential.
const NOT_SENSITIVE = new Set(['pagetoken', 'nextpagetoken', 'prevpagetoken', 'continuationtoken'])

function matches(key) {
  if (NOT_SENSITIVE.has(key)) return false
  if (SENSITIVE_EXACT.has(key) || SENSITIVE_SUFFIX.some((suffix) => key.endsWith(suffix))) return true
  return key.endsWith('key') && KEY_QUALIFIERS.some((word) => key.slice(0, -3).includes(word))
}

// Usage counters from LLM and quota APIs (max_tokens, total_tokens, prompt_tokens) are numbers.
const TOKEN_COUNT = /^(?:max|min|total|prompt|completion|input|output|cached|reasoning|remaining|used)[a-z0-9]*tokens$/

export function isSensitiveName(name) {
  const key = String(name).toLowerCase().replace(/[^a-z0-9]/g, '')
  if (TOKEN_COUNT.test(key)) return false
  return matches(key) || (key.endsWith('s') && matches(key.slice(0, -1)))
}

export function redactHeaders(headers) {
  const out = {}
  for (const [key, value] of Object.entries(headers)) {
    out[key] = isSensitiveName(key) ? REDACTED : value
  }
  return out
}

function decodeName(raw) {
  try {
    return decodeURIComponent(raw.replace(/\+/g, ' '))
  } catch {
    return raw
  }
}

// Masks sensitive values in an a=1&b=2 string and leaves every other byte as it was.
function redactPairs(text) {
  let changed = false
  const out = text.split('&').map((pair) => {
    const eq = pair.indexOf('=')
    if (eq <= 0 || !isSensitiveName(decodeName(pair.slice(0, eq)))) return pair
    changed = true
    return `${pair.slice(0, eq)}=${REDACTED}`
  }).join('&')
  return { text: out, changed }
}

export function redactUrl(url) {
  const copy = new URL(url)
  let changed = false
  if (copy.search.length > 1) {
    const pairs = redactPairs(copy.search.slice(1))
    if (pairs.changed) {
      copy.search = pairs.text
      changed = true
    }
  }
  if (copy.password) {
    copy.password = 'REDACTED'
    changed = true
  }
  return changed ? copy.toString() : url
}

export function redactJson(value) {
  if (Array.isArray(value)) return value.map(redactJson)
  if (value && typeof value === 'object') {
    const out = {}
    for (const [key, child] of Object.entries(value)) {
      out[key] = isSensitiveName(key) && child !== null ? REDACTED : redactJson(child)
    }
    return out
  }
  return value
}

// Same masking for OpenAPI examples, but the value keeps its JSON type and structure so
// a schema inferred from the example stays correct (strings become [REDACTED],
// numbers 0, booleans false; objects and arrays keep their keys and length).
function blank(value) {
  if (Array.isArray(value)) return value.map(blank)
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, blank(v)]))
  if (typeof value === 'number') return 0
  if (typeof value === 'boolean') return false
  return typeof value === 'string' ? REDACTED : value
}

export function redactJsonKeepShape(value) {
  if (Array.isArray(value)) return value.map(redactJsonKeepShape)
  if (value && typeof value === 'object') {
    const out = {}
    for (const [key, child] of Object.entries(value)) {
      out[key] = isSensitiveName(key) ? blank(child) : redactJsonKeepShape(child)
    }
    return out
  }
  return value
}

export function parseMaxBodyBytes(raw) {
  if (raw === undefined) return DEFAULT_MAX_BODY_BYTES
  if (!Number.isInteger(raw) || raw < 0) {
    throw new Error('maxBodyBytes must be a non-negative integer (0 means no limit).')
  }
  return raw
}

function cutUtf8(text, maxBytes) {
  const cut = Buffer.from(text, 'utf8').subarray(0, maxBytes).toString('utf8')
  return cut.endsWith('�') ? cut.slice(0, -1) : cut
}

const FORM_BODY = /^[^\s=&]+=[^\s&]*(?:&[^\s=&]+=[^\s&]*)*$/

// Decides how a body can be masked. JSON is masked by key at any depth, NDJSON per line,
// and form-encoded bodies (OAuth token responses) per pair. Any other text cannot be
// masked by name, so it is reported with bodyRedacted: false.
export function maskBody(rawText, redact) {
  try {
    const parsed = JSON.parse(rawText)
    return { kind: 'json', value: redact ? redactJson(parsed) : parsed, redacted: redact }
  } catch {
    // not a single JSON document
  }
  const trimmed = rawText.trim()
  if (!redact || !trimmed) return { kind: 'text', value: rawText, redacted: false }
  const lines = trimmed.split(/\r?\n/).filter((line) => line.trim())
  if (lines.length > 1 && lines.every((line) => { try { JSON.parse(line); return true } catch { return false } })) {
    return { kind: 'ndjson', value: lines.map((line) => JSON.stringify(redactJson(JSON.parse(line)))).join('\n'), redacted: true }
  }
  if (FORM_BODY.test(trimmed)) return { kind: 'form', value: redactPairs(trimmed).text, redacted: true }
  return { kind: 'text', value: rawText, redacted: false }
}

// Returns { body, bodyBytes, bodyTruncated, bodyRedacted }. A JSON body under the budget
// stays an object; anything over it becomes a string preview of the compact form.
export function shapeBody(rawText, { maxBodyBytes, redact }) {
  const masked = maskBody(rawText, redact)
  const serialized = masked.kind === 'json' ? JSON.stringify(masked.value) : masked.value
  const bodyBytes = Buffer.byteLength(serialized, 'utf8')
  const bodyTruncated = maxBodyBytes > 0 && bodyBytes > maxBodyBytes
  return {
    body: bodyTruncated ? cutUtf8(serialized, maxBodyBytes) : masked.value,
    bodyBytes,
    bodyTruncated,
    bodyRedacted: masked.redacted,
  }
}

export const DEFAULT_MAX_ITEMS = 100

export function parseMaxItems(raw) {
  if (raw === undefined) return DEFAULT_MAX_ITEMS
  if (!Number.isInteger(raw) || raw < 0) throw new Error('maxItems must be a non-negative integer (0 means no limit).')
  return raw
}

// Cuts every array in a tool result to maxItems and reports the full length of each cut
// list under listTotals, keyed by its path (e.g. "operations.missing", "systems[2].paths").
export function capLists(result, maxItems) {
  if (maxItems === 0 || !result || typeof result !== 'object') return result
  const listTotals = {}
  const walk = (value, where) => {
    if (Array.isArray(value)) {
      if (value.length > maxItems) listTotals[where] = value.length
      return value.slice(0, maxItems).map((item, i) => walk(item, `${where}[${i}]`))
    }
    if (value && typeof value === 'object') {
      return Object.fromEntries(Object.entries(value).map(([key, child]) => [key, walk(child, where ? `${where}.${key}` : key)]))
    }
    return value
  }
  const capped = walk(result, '')
  return { ...capped, truncated: Object.keys(listTotals).length > 0, ...(Object.keys(listTotals).length ? { listTotals } : {}) }
}

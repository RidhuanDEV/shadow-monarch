// Shapes an HTTP response before it reaches the agent transcript: sensitive headers,
// query values and JSON fields are masked, and the body is cut to a byte budget.
// Everything returned by an MCP tool is copied into the transcript, so this is both a
// security boundary and a token budget (docs/adr/ADR-0001-mcp-dan-code-execution.md).

export const REDACTED = '[REDACTED]'
export const DEFAULT_MAX_BODY_BYTES = 16 * 1024

const SENSITIVE_EXACT = new Set([
  'authorization', 'proxyauthorization', 'cookie', 'setcookie', 'password', 'passwd',
  'apikey', 'xapikey', 'otp', 'nik', 'privatekey', 'sessionid', 'pin',
])
const SENSITIVE_SUFFIX = ['token', 'password', 'secret', 'apikey', 'privatekey', 'sessionid']
// Pagination cursors end in "token" but carry no credential.
const NOT_SENSITIVE = new Set(['pagetoken', 'nextpagetoken', 'prevpagetoken', 'continuationtoken'])

export function isSensitiveName(name) {
  const key = String(name).toLowerCase().replace(/[^a-z0-9]/g, '')
  if (NOT_SENSITIVE.has(key)) return false
  return SENSITIVE_EXACT.has(key) || SENSITIVE_SUFFIX.some((suffix) => key.endsWith(suffix))
}

export function redactHeaders(headers) {
  const out = {}
  for (const [key, value] of Object.entries(headers)) {
    out[key] = isSensitiveName(key) ? REDACTED : value
  }
  return out
}

export function redactUrl(url) {
  const copy = new URL(url)
  for (const key of [...copy.searchParams.keys()]) {
    if (isSensitiveName(key)) copy.searchParams.set(key, REDACTED)
  }
  if (copy.password) copy.password = 'REDACTED'
  return copy.toString()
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

// Returns { body, bodyBytes, bodyTruncated, bodyRedacted }. A JSON body under the budget
// stays an object; anything over it becomes a string preview of the compact form.
export function shapeBody(rawText, { maxBodyBytes, redact }) {
  let parsed
  let isJson = false
  try {
    parsed = JSON.parse(rawText)
    isJson = true
  } catch {
    parsed = rawText
  }
  const shaped = isJson && redact ? redactJson(parsed) : parsed
  const serialized = isJson ? JSON.stringify(shaped) : rawText
  const bodyBytes = Buffer.byteLength(serialized, 'utf8')
  const bodyTruncated = maxBodyBytes > 0 && bodyBytes > maxBodyBytes
  return {
    body: bodyTruncated ? cutUtf8(serialized, maxBodyBytes) : shaped,
    bodyBytes,
    bodyTruncated,
    bodyRedacted: Boolean(isJson && redact),
  }
}

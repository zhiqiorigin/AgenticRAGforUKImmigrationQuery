import type { SafeDimension, SafeDimensions } from './contract'

const ALLOWED_DIMENSIONS = new Set([
  'route', 'operation', 'method', 'status', 'statusCode', 'errorType', 'mode',
  'source', 'proposalAction', 'metricName', 'rating', 'durationMs', 'score',
  'quality', 'unit', 'retryCount', 'attachmentCount', 'citationCount',
  'phase', 'navigationType', 'firstByteMs',
])

export function normalizeRoute(path: string) {
  return path
    .replace(/[0-9a-f]{8}-[0-9a-f-]{27,}/gi, ':id')
    .replace(/\/\d+(?=\/|$)/g, '/:id')
    .slice(0, 120)
}

export function sanitizeDimensions(dimensions?: SafeDimensions): SafeDimensions | undefined {
  if (!dimensions) return undefined
  const safe: SafeDimensions = {}
  for (const [key, value] of Object.entries(dimensions)) {
    if (!ALLOWED_DIMENSIONS.has(key)) continue
    const sanitized = sanitizeValue(value)
    if (sanitized !== undefined) safe[key] = sanitized
  }
  return Object.keys(safe).length ? safe : undefined
}

function sanitizeValue(value: SafeDimension): SafeDimension {
  if (typeof value === 'string') return value.slice(0, 120)
  if (typeof value === 'number' && Number.isFinite(value)) return value
  if (typeof value === 'boolean') return value
  return undefined
}

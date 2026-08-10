const API_BASE = import.meta.env.VITE_BFF_URL ?? '/api'
import { emitTelemetry, normalizeRoute } from '../features/telemetry'

const SLOW_API_THRESHOLD_MS = 1000

export async function apiRequest<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const requestId = crypto.randomUUID()
  const startedAt = performance.now()
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: options.method ?? 'GET',
      headers: { ...(options.body ? { 'content-type': 'application/json' } : {}), 'x-request-id': requestId },
      body: options.body ? JSON.stringify(options.body) : undefined,
    })
  } catch (error) {
    emitTelemetry('api.request.failed', { route: normalizeRoute(path), method: options.method ?? 'GET', errorType: 'network', operation: 'fetch' }, { requestId })
    throw error
  }
  let payload: unknown
  try {
    payload = await response.json()
  } catch (error) {
    if (response.ok) emitTelemetry('api.request.failed', { route: normalizeRoute(path), method: options.method ?? 'GET', statusCode: response.status, errorType: 'client_parse', operation: 'fetch' }, { requestId })
    throw error
  }

  if (!response.ok) {
    const message = typeof payload === 'object' && payload && 'message' in payload ? String(payload.message) : 'Request failed'
    throw new Error(message)
  }

  const durationMs = Math.round(performance.now() - startedAt)
  if (durationMs >= SLOW_API_THRESHOLD_MS) {
    emitTelemetry('api.request.slow', { route: normalizeRoute(path), method: options.method ?? 'GET', statusCode: response.status, operation: 'fetch', durationMs }, { requestId })
  }

  const data = typeof payload === 'object' && payload && 'data' in payload ? payload.data : payload
  return data as T
}

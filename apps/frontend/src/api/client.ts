const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'
import { emitTelemetry, normalizeRoute } from '../features/telemetry'

export async function apiRequest<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const requestId = crypto.randomUUID()
  const startedAt = performance.now()
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? 'GET',
    headers: { ...(options.body ? { 'content-type': 'application/json' } : {}), 'x-request-id': requestId },
    body: options.body ? JSON.stringify(options.body) : undefined,
  })
  const payload = await response.json()

  if (!response.ok) {
    emitTelemetry('api.request.failed', { route: normalizeRoute(path), method: options.method ?? 'GET', statusCode: response.status, operation: 'fetch' }, { requestId })
    throw new Error(payload?.message ?? 'Request failed')
  }

  emitTelemetry('api.request.completed', { route: normalizeRoute(path), method: options.method ?? 'GET', statusCode: response.status, operation: 'fetch', durationMs: Math.round(performance.now() - startedAt) }, { requestId })

  return (payload?.data ?? payload) as T
}

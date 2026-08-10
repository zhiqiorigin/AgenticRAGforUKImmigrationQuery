import axios, { AxiosError } from 'axios'
import { emitTelemetry, normalizeRoute } from '../features/telemetry'

const API_BASE = import.meta.env.VITE_BFF_URL ?? '/api'
const SLOW_API_THRESHOLD_MS = 1000

export type ApiError = {
  type: 'network' | 'timeout' | 'server' | 'business' | 'unauthorized'
  message: string
  status?: number
  code?: string
  traceId?: string
  detail?: unknown
}

export const axiosClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: {
    'content-type': 'application/json',
  },
})

axiosClient.interceptors.request.use((config) => {
  if (config.url?.includes('/telemetry/events')) return config
  const requestId = crypto.randomUUID()
  config.headers.set('x-request-id', requestId)
  ;(config as typeof config & { telemetryStartedAt?: number }).telemetryStartedAt = performance.now()
  return config
})

axiosClient.interceptors.response.use(
  (response) => {
    if (!response.config.url?.includes('/telemetry/events')) {
      const started = (response.config as typeof response.config & { telemetryStartedAt?: number }).telemetryStartedAt
      const requestHeader = response.config.headers.get('x-request-id')
      const durationMs = started ? Math.round(performance.now() - started) : undefined
      if (durationMs !== undefined && durationMs >= SLOW_API_THRESHOLD_MS) emitTelemetry('api.request.slow', {
        route: normalizeRoute(response.config.url ?? ''), method: response.config.method?.toUpperCase(),
        statusCode: response.status, operation: 'axios', durationMs,
      }, { requestId: typeof requestHeader === 'string' ? requestHeader : undefined })
    }
    return response.data?.data ?? response.data
  },
  (error: AxiosError<{ message?: string; code?: string; traceId?: string }>) => {
    const status = error.response?.status
    const payload = error.response?.data
    const apiError: ApiError = {
      type: error.code === 'ECONNABORTED'
        ? 'timeout'
        : status === 401
          ? 'unauthorized'
          : status && status >= 500
            ? 'server'
            : status
              ? 'business'
              : 'network',
      message: payload?.message ?? error.message ?? 'Request failed',
      status,
      code: payload?.code ?? error.code,
      traceId: payload?.traceId ?? error.response?.headers?.['x-trace-id'],
      detail: payload,
    }

    // HTTP responses are measured by the BFF. The browser only reports
    // delivery failures that never reached (or never received from) the BFF.
    if (!error.response && !error.config?.url?.includes('/telemetry/events')) {
      const requestHeader = error.config?.headers.get('x-request-id')
      emitTelemetry('api.request.failed', {
        route: normalizeRoute(error.config?.url ?? ''), method: error.config?.method?.toUpperCase(),
        statusCode: status ?? 0, errorType: apiError.type, operation: 'axios',
      }, { requestId: typeof requestHeader === 'string' ? requestHeader : undefined })
    }

    return Promise.reject(apiError)
  },
)

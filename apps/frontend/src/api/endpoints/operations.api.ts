import { axiosClient } from '../axiosClient'

export type OperationsRangeHours = 24 | 168 | 720

export type OperationsOverview = {
  schemaVersion: 'operations-overview.v1'
  generatedAt: string
  range: { from: string; to: string; hours: number; timezone: 'UTC' }
  freshness: { status: 'fresh' | 'stale' | 'partial'; latestAt: string | null }
  requests: { total: number; errors: number; errorRate: number; p95LatencyMs: number }
  agents: { totalRuns: number; completed: number; failed: number; successRate: number; p95LatencyMs: number }
  usage: { totalTokens: number; estimatedCostMicros: number; currency: 'USD'; verifiedRuns: number }
  lifecycle: Array<{ status: string; count: number; lastSeenAt: string | null }>
  upstream: Array<{ service: string; operation: string; count: number; errorCount: number; timeoutCount: number; cancelledCount: number; avgDurationMs: number; maxDurationMs: number; errorRate: number }>
}

export type OperationsRun = {
  runId: string; requestId: string | null; status: string; handler: string | null; route: string | null
  durationMs: number | null; inputTokens: number; outputTokens: number; totalTokens: number
  estimatedCostMicros: number; usageVerified: boolean; errorCode: string | null
  startedAt: string; completedAt: string | null
}

export type ProductFunnel = { generatedAt: string; rangeHours: number; sessions: number; events: Array<{ name: string; count: number }> }
export type OperationsTimeseries = {
  generatedAt: string
  interval: 'hour' | 'day'
  items: Array<{
    timestamp: string
    runs: number
    failed: number
    tokens: number
    agentP95LatencyMs: number
    requests: number
    requestErrors: number
    avgLatencyMs: number
  }>
}
export type TokenUsageBreakdown = {
  generatedAt: string
  priceCatalogVersion: string
  items: Array<{ handler: string; runs: number; totalTokens: number; estimatedCostMicros: number }>
}
export type OperationsErrors = {
  generatedAt: string
  items: Array<{ code: string; source: 'agent' | 'telemetry'; operation: string; count: number; firstAt: string; lastAt: string }>
}

export type FrontendTelemetrySummary = {
  schemaVersion: 'frontend-telemetry.v1' | 'frontend-telemetry.v2' | 'frontend-telemetry.v3'
  generatedAt: string
  range: { from: string; to: string; hours: number; timezone: 'UTC' }
  totals: { events: number; sessions: number }
  api: { completed: number; failed: number; successRate: number; p95DurationMs: number }
  sse: { started: number; completed: number; failed: number; cancelled: number; completionRate: number; p95DurationMs: number }
  actions: Array<{ name: string; count: number }>
  apiRoutes: Array<{ route: string; method: string; total: number; completed: number; failed: number; successRate: number; p95DurationMs: number }>
  webVitals: Array<{ metricName: string; unit: 'ms' | 'score'; count: number; p75Value: number }>
  webVitalRoutes: Array<{ route: string; metricName: string; unit: 'ms' | 'score'; count: number; p75Value: number }>
  timeseries: {
    interval: 'hour' | 'day'
    items: Array<{
      timestamp: string; events: number; apiCompleted: number; apiFailed: number
      sseCompleted: number; sseFailed: number; sseCancelled: number; userActions: number
    }>
  }
  recentEvents: Array<{
    eventId: string; name: string; occurredAt: string; sessionId: string
    requestId: string | null; runId: string | null
    dimensions: Record<string, string | number | boolean>
  }>
}

export function getOperationsOverview(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<OperationsOverview, OperationsOverview>('/bff/operations/overview', { params: { rangeHours }, signal })
}
export function getOperationsRuns(rangeHours: OperationsRangeHours, signal?: AbortSignal, cursor?: string) {
  return axiosClient.get<{ items: OperationsRun[]; nextCursor: string | null }, { items: OperationsRun[]; nextCursor: string | null }>('/bff/operations/agent-runs', { params: { rangeHours, limit: 50, cursor }, signal })
}
export function getOperationsRun(runId: string, signal?: AbortSignal) {
  return axiosClient.get<OperationsRun & { calls: Array<Record<string, unknown>> }, OperationsRun & { calls: Array<Record<string, unknown>> }>(`/bff/operations/agent-runs/${encodeURIComponent(runId)}`, { signal })
}
export function getProductFunnel(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<ProductFunnel, ProductFunnel>('/bff/operations/product-funnel', { params: { rangeHours }, signal })
}
export function getOperationsTimeseries(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<OperationsTimeseries, OperationsTimeseries>('/bff/operations/timeseries', { params: { rangeHours }, signal })
}
export function getTokenUsageBreakdown(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<TokenUsageBreakdown, TokenUsageBreakdown>('/bff/operations/token-usage', { params: { rangeHours }, signal })
}
export function getOperationsErrors(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<OperationsErrors, OperationsErrors>('/bff/operations/errors', { params: { rangeHours }, signal })
}
export function getFrontendTelemetry(rangeHours: OperationsRangeHours, signal?: AbortSignal) {
  return axiosClient.get<FrontendTelemetrySummary, FrontendTelemetrySummary>('/bff/operations/frontend-telemetry', { params: { rangeHours }, signal })
}

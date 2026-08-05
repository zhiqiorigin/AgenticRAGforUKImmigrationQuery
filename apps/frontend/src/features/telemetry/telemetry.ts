const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'
const ENDPOINT = `${API_BASE}/bff/telemetry/events`
const MAX_QUEUE = 100
const BATCH_SIZE = 25
const FLUSH_MS = 5000

export type TelemetryEventName =
  | 'api.request.completed' | 'api.request.failed'
  | 'sse.started' | 'sse.completed' | 'sse.failed' | 'sse.cancelled'
  | 'chat.message.sent' | 'conversation.created' | 'conversation.selected'
  | 'application.saved' | 'application.step.completed' | 'application.proposal.reviewed'
  | 'attachment.added' | 'citation.opened' | 'route.error' | 'web_vital'

type SafeDimensions = Record<string, string | number | boolean | undefined>
type QueuedEvent = {
  eventId: string
  schemaVersion: 'telemetry.v1'
  name: TelemetryEventName
  occurredAt: string
  sessionId: string
  requestId?: string
  runId?: string
  dimensions?: SafeDimensions
}

let queue: QueuedEvent[] = []
let timer: number | undefined
let flushing = false

function sessionId() {
  const key = 'ukvc.telemetry.session'
  const existing = sessionStorage.getItem(key)
  if (existing) return existing
  const value = crypto.randomUUID()
  sessionStorage.setItem(key, value)
  return value
}

export function normalizeRoute(path: string) {
  return path
    .replace(/[0-9a-f]{8}-[0-9a-f-]{27,}/gi, ':id')
    .replace(/\/\d+(?=\/|$)/g, '/:id')
    .slice(0, 120)
}

export function emitTelemetry(
  name: TelemetryEventName,
  dimensions?: SafeDimensions,
  correlation?: { requestId?: string; runId?: string },
) {
  try {
    queue.push({
      eventId: crypto.randomUUID(),
      schemaVersion: 'telemetry.v1',
      name,
      occurredAt: new Date().toISOString(),
      sessionId: sessionId(),
      requestId: correlation?.requestId,
      runId: correlation?.runId,
      dimensions,
    })
    if (queue.length > MAX_QUEUE) queue = queue.slice(-MAX_QUEUE)
    if (queue.length >= BATCH_SIZE) void flushTelemetry()
    else scheduleFlush()
  } catch {
    // Telemetry is deliberately fail-open and never affects product actions.
  }
}

function scheduleFlush() {
  if (timer !== undefined) return
  timer = window.setTimeout(() => {
    timer = undefined
    void flushTelemetry()
  }, FLUSH_MS)
}

export async function flushTelemetry() {
  if (flushing || !queue.length) return
  flushing = true
  const batch = queue.splice(0, BATCH_SIZE)
  try {
    const response = await fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ events: batch }),
      keepalive: true,
    })
    if (!response.ok) throw new Error('telemetry rejected')
  } catch {
    queue = [...batch, ...queue].slice(0, MAX_QUEUE)
  } finally {
    flushing = false
    if (queue.length) scheduleFlush()
  }
}

function flushTelemetryOnPageExit() {
  if (!queue.length) return
  const batch = queue.splice(0, BATCH_SIZE)
  if (navigator.sendBeacon) {
    const accepted = navigator.sendBeacon(
      ENDPOINT,
      new Blob([JSON.stringify({ events: batch })], { type: 'application/json' }),
    )
    if (accepted) return
  }
  // `keepalive` is the best available fallback on browsers without sendBeacon.
  // Put events back first so the normal queue semantics remain intact if it fails.
  queue = [...batch, ...queue].slice(0, MAX_QUEUE)
  void flushTelemetry()
}

if (typeof window !== 'undefined') {
  window.addEventListener('pagehide', () => {
    flushTelemetryOnPageExit()
  })
}

export function startWebVitalsTelemetry() {
  if (typeof PerformanceObserver === 'undefined') return
  // Vite HMR can re-evaluate this module without creating a new document.
  // `buffered: true` would then replay the old navigation's paint entries,
  // producing invalid values such as an FCP tens of seconds after load.
  // A normal browser refresh creates a new window and therefore still starts
  // a new measurement session.
  const documentKey = performance.timeOrigin
  const telemetryWindow = window as Window & { __ukvcWebVitalsDocumentKey?: number }
  if (telemetryWindow.__ukvcWebVitalsDocumentKey === documentKey) return
  telemetryWindow.__ukvcWebVitalsDocumentKey = documentKey
  type VitalUnit = 'ms' | 'score'
  const pending = new Map<string, { value: number; unit: VitalUnit }>()
  const timers = new Map<string, number>()

  const quality = (metric: string, value: number) => {
    const thresholds: Record<string, [number, number]> = {
      LCP: [2500, 4000], INP: [200, 500], CLS: [.1, .25], FCP: [1800, 3000], TTFB: [800, 1800], LongTask: [50, 200],
    }
    const [good, poor] = thresholds[metric] ?? [1000, 2500]
    return value <= good ? 'good' : value > poor ? 'poor' : 'needs_improvement'
  }
  const flush = (metricName: string) => {
    const sample = pending.get(metricName)
    if (!sample) return
    pending.delete(metricName)
    const timer = timers.get(metricName)
    if (timer !== undefined) window.clearTimeout(timer)
    timers.delete(metricName)
    emitTelemetry('web_vital', {
      metricName, unit: sample.unit, quality: quality(metricName, sample.value),
      ...(sample.unit === 'ms' ? { durationMs: Math.round(sample.value) } : { score: Math.round(sample.value * 1000) / 1000 }),
      route: normalizeRoute(window.location.pathname),
    })
  }
  const record = (metricName: string, value: number, unit: VitalUnit = 'ms') => {
    if (!Number.isFinite(value) || value < 0) return
    pending.set(metricName, { value, unit })
    const current = timers.get(metricName)
    if (current !== undefined) window.clearTimeout(current)
    timers.set(metricName, window.setTimeout(() => flush(metricName), 1500))
  }
  const observe = (type: string, onEntries: (entries: PerformanceEntry[]) => void, extra?: Record<string, unknown>) => {
    try {
      const observer = new PerformanceObserver((list) => onEntries(list.getEntries()))
      observer.observe({ type, buffered: true, ...extra } as PerformanceObserverInit)
    } catch { /* unsupported performance entry type */ }
  }

  let latestLcp: PerformanceEntry | undefined
  let lcpReported = false
  let lcpObserver: PerformanceObserver | undefined
  const reportFinalLcp = () => {
    if (lcpReported || !latestLcp) return
    const value = latestLcp.startTime || latestLcp.duration
    if (!Number.isFinite(value) || value < 0) return
    lcpReported = true
    lcpObserver?.disconnect()
    emitTelemetry('web_vital', {
      // A client-side redirect can change the visible page before final LCP is
      // reported. Attribute the final value to that visible route instead of
      // the URL that happened to exist when this module first evaluated.
      metricName: 'LCP', unit: 'ms', durationMs: Math.round(value), route: normalizeRoute(window.location.pathname),
    })
  }
  try {
    lcpObserver = new PerformanceObserver((list) => {
      latestLcp = list.getEntries().at(-1)
    })
    lcpObserver.observe({ type: 'largest-contentful-paint', buffered: true })
  } catch { /* unsupported performance entry type */ }
  observe('paint', (entries) => {
    const fcp = entries.find((entry) => entry.name === 'first-contentful-paint')
    if (fcp) record('FCP', fcp.startTime)
  })
  let cumulativeLayoutShift = 0
  observe('layout-shift', (entries) => {
    for (const entry of entries as Array<PerformanceEntry & { value?: number; hadRecentInput?: boolean }>) {
      if (!entry.hadRecentInput) cumulativeLayoutShift += entry.value ?? 0
    }
    record('CLS', cumulativeLayoutShift, 'score')
  })
  let interactionLatency = 0
  observe('event', (entries) => {
    for (const entry of entries) interactionLatency = Math.max(interactionLatency, entry.duration)
    if (interactionLatency) record('INP', interactionLatency)
  }, { durationThreshold: 40 })
  observe('longtask', (entries) => {
    const longest = Math.max(0, ...entries.map((entry) => entry.duration))
    if (longest) record('LongTask', longest)
  })

  const navigation = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined
  if (navigation) record('TTFB', Math.max(0, navigation.responseStart - navigation.requestStart))
  const finalizeVitalsForPageExit = () => {
    reportFinalLcp()
    for (const metric of [...pending.keys()]) flush(metric)
    // The module-level listener above may already have sent the earlier queue.
    // Send this second batch after final LCP/FCP values have been enqueued.
    flushTelemetryOnPageExit()
  }
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') finalizeVitalsForPageExit()
  })
  window.addEventListener('pagehide', finalizeVitalsForPageExit, { once: true })
  window.addEventListener('pointerdown', reportFinalLcp, { once: true, capture: true })
  window.addEventListener('keydown', reportFinalLcp, { once: true, capture: true })
}

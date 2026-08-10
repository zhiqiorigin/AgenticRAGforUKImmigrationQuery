import type { TelemetryClient } from '../core'
import { normalizeRoute } from '../privacy'

// FCP, LCP and TTFB describe the initial document load, not later AI/chat
// interactions. Ignore stale document-relative values reported after a long
// lived SPA session.
const MAX_INITIAL_LOAD_VITAL_MS = 15_000

export function startPerformanceCollector(telemetry: TelemetryClient) {
  if (typeof PerformanceObserver === 'undefined') return
  const documentKey = performance.timeOrigin
  const telemetryWindow = window as Window & { __ukvcWebVitalsDocumentKey?: number }
  if (telemetryWindow.__ukvcWebVitalsDocumentKey === documentKey) return
  telemetryWindow.__ukvcWebVitalsDocumentKey = documentKey

  type VitalUnit = 'ms' | 'score'
  const pending = new Map<string, { value: number; unit: VitalUnit }>()
  const timers = new Map<string, number>()
  const quality = (metric: string, value: number) => {
    const thresholds: Record<string, [number, number]> = {
      LCP: [2500, 4000], INP: [200, 500], CLS: [.1, .25],
      FCP: [1800, 3000], TTFB: [800, 1800], LongTask: [50, 200],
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
    telemetry.track('web_vital', {
      metricName, unit: sample.unit, quality: quality(metricName, sample.value),
      ...(sample.unit === 'ms' ? { durationMs: Math.round(sample.value) } : { score: Math.round(sample.value * 1000) / 1000 }),
      route: normalizeRoute(window.location.pathname),
    })
  }
  const record = (metricName: string, value: number, unit: VitalUnit = 'ms') => {
    if (!Number.isFinite(value) || value < 0) return
    if (unit === 'ms' && ['FCP', 'LCP', 'TTFB'].includes(metricName) && value > MAX_INITIAL_LOAD_VITAL_MS) return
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
    if (!Number.isFinite(value) || value < 0 || value > MAX_INITIAL_LOAD_VITAL_MS) return
    lcpReported = true
    lcpObserver?.disconnect()
    telemetry.track('web_vital', {
      metricName: 'LCP', unit: 'ms', durationMs: Math.round(value),
      route: normalizeRoute(window.location.pathname),
    })
  }
  try {
    lcpObserver = new PerformanceObserver((list) => { latestLcp = list.getEntries().at(-1) })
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
  const finalize = () => {
    reportFinalLcp()
    for (const metric of [...pending.keys()]) flush(metric)
    telemetry.flushOnPageExit()
  }
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') finalize()
  })
  window.addEventListener('pagehide', finalize, { once: true })
  window.addEventListener('pointerdown', reportFinalLcp, { once: true, capture: true })
  window.addEventListener('keydown', reportFinalLcp, { once: true, capture: true })
}

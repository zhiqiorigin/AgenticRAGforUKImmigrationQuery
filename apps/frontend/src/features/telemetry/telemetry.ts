import type { SafeDimensions, TelemetryCorrelation, TelemetryEventName } from './contract'
import { TelemetryClient } from './core'
import { startPerformanceCollector } from './collectors/performance'
import { startNavigationCollector } from './collectors/navigation'
import { trackErrorEvent } from './collectors/errors'
import { trackUserEvent } from './collectors/user-events'

const API_BASE = import.meta.env.VITE_BFF_URL ?? '/api'
const telemetryEnabled = import.meta.env.VITE_TELEMETRY_ENABLED === 'true'
  || (import.meta.env.VITE_TELEMETRY_ENABLED !== 'false' && import.meta.env.PROD)

/** The only frontend telemetry runtime instance for this browser document. */
export const telemetry = new TelemetryClient({
  enabled: telemetryEnabled,
  endpoint: `${API_BASE}/bff/telemetry/events`,
  maxQueueEvents: 1_000,
  maxBatchEvents: 50,
  maxBatchBytes: 10_000,
})

export const userEvents = {
  track: (name: Parameters<typeof trackUserEvent>[1], dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) =>
    trackUserEvent(telemetry, name, dimensions, correlation),
}

export const errorEvents = {
  track: (name: Parameters<typeof trackErrorEvent>[1], dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) =>
    trackErrorEvent(telemetry, name, dimensions, correlation),
}

if (typeof window !== 'undefined') {
  window.addEventListener('pagehide', () => telemetry.flushOnPageExit())
}

/** Compatibility facade while callers migrate to `telemetry.track`. */
export function emitTelemetry(name: TelemetryEventName, dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) {
  telemetry.track(name, dimensions, correlation)
}

export function startWebVitalsTelemetry() {
  if (!telemetryEnabled) return
  startPerformanceCollector(telemetry)
}

export function startNavigationTelemetry(router: Parameters<typeof startNavigationCollector>[1]) {
  if (!telemetryEnabled) return
  startNavigationCollector(telemetry, router)
}

export { normalizeRoute } from './privacy'
export type { SafeDimensions, TelemetryCorrelation, TelemetryEventName } from './contract'

import type { TelemetryEvent } from './contract'

export const SESSION_STORAGE_KEY = 'ukvc.telemetry.queue.v1'

export function restoreQueue(maxEvents: number, enabled: boolean): TelemetryEvent[] {
  if (!enabled || typeof window === 'undefined') return []
  try {
    const stored: unknown = JSON.parse(sessionStorage.getItem(SESSION_STORAGE_KEY) ?? '[]')
    return Array.isArray(stored) ? stored.filter(isTelemetryEvent).slice(-maxEvents) : []
  } catch {
    return []
  }
}

export function persistQueue(queue: TelemetryEvent[], enabled: boolean) {
  if (!enabled || typeof window === 'undefined') return
  try {
    if (queue.length) sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(queue))
    else sessionStorage.removeItem(SESSION_STORAGE_KEY)
  } catch {
    // Persistence is a delivery safeguard and must not affect product actions.
  }
}

function isTelemetryEvent(value: unknown): value is TelemetryEvent {
  if (!value || typeof value !== 'object') return false
  const event = value as Partial<TelemetryEvent>
  return event.schemaVersion === 'telemetry.v1'
    && typeof event.eventId === 'string'
    && typeof event.name === 'string'
    && typeof event.occurredAt === 'string'
    && typeof event.sessionId === 'string'
}

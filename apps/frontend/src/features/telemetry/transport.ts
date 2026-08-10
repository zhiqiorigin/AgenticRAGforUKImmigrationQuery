import type { TelemetryEvent } from './contract'

export function batchSizeBytes(events: TelemetryEvent[]) {
  return new Blob([JSON.stringify({ events })]).size
}

export async function postBatch(endpoint: string, events: TelemetryEvent[]) {
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ events }),
    keepalive: true,
  })
  if (!response.ok) throw new Error('telemetry rejected')
}

export function beaconBatch(endpoint: string, events: TelemetryEvent[]) {
  return navigator.sendBeacon?.(
    endpoint,
    new Blob([JSON.stringify({ events })], { type: 'application/json' }),
  ) ?? false
}

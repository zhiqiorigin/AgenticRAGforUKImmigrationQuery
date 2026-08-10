import type { SafeDimensions, TelemetryCorrelation, TelemetryEventName } from '../contract'
import type { TelemetryClient } from '../core'

type ErrorEventName = Extract<TelemetryEventName, 'api.request.failed' | 'sse.failed' | 'sse.cancelled' | 'route.error'>

export function trackErrorEvent(client: TelemetryClient, name: ErrorEventName, dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) {
  client.track(name, dimensions, correlation)
}

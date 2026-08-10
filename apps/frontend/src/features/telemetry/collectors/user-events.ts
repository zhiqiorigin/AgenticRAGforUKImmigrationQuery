import type { SafeDimensions, TelemetryCorrelation, TelemetryEventName } from '../contract'
import type { TelemetryClient } from '../core'

type UserEventName = Extract<TelemetryEventName,
  'chat.message.sent' | 'conversation.created' | 'conversation.selected' |
  'application.saved' | 'application.step.completed' | 'application.proposal.reviewed' |
  'attachment.added' | 'citation.opened'>

export function trackUserEvent(client: TelemetryClient, name: UserEventName, dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) {
  client.track(name, dimensions, correlation)
}

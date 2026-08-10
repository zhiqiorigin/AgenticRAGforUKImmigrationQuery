export type TelemetryEventName =
  | 'api.request.slow' | 'api.request.failed'
  | 'sse.started' | 'sse.completed' | 'sse.failed' | 'sse.cancelled'
  | 'chat.message.sent' | 'conversation.created' | 'conversation.selected'
  | 'application.saved' | 'application.step.completed' | 'application.proposal.reviewed'
  | 'attachment.added' | 'citation.opened' | 'route.error' | 'web_vital'
  | 'sse.performance' | 'navigation.changed'

export type SafeDimension = string | number | boolean | undefined
export type SafeDimensions = Record<string, SafeDimension>

export type TelemetryEvent = {
  eventId: string
  schemaVersion: 'telemetry.v1'
  name: TelemetryEventName
  occurredAt: string
  sessionId: string
  requestId?: string
  runId?: string
  dimensions?: SafeDimensions
}

export type TelemetryCorrelation = { requestId?: string; runId?: string }

export type TelemetryFlushReason = 'threshold' | 'pagehide'

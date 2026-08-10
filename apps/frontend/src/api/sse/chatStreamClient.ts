import { startManagedStream, NonRetryableStreamError } from './sseConnectionManager'
import type { ChatStreamEvent } from './streamParser'
import type { ChatImageAttachment, ChatMode, ConnectionStatus, ConversationContext } from '../../types/api'
import { emitTelemetry } from '../../features/telemetry'

const API_BASE = import.meta.env.VITE_BFF_URL ?? '/api'

export { NonRetryableStreamError }

function toAgenticChatPayload(input: {
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
  attachmentIds?: string[]
}) {
  return {
    question: input.question,
    conversationId: input.context.conversationId,
    caseId: input.caseId,
    runId: input.runId,
    attachments: input.attachments,
    attachmentIds: input.attachmentIds,
  }
}

/**
 * Stream a visa assistant response via SSE with automatic reconnection.
 *
 * If the connection drops mid-stream, the client reconnects with the same
 * `run_id`. The backend replays previously stored events, and the client
 * deduplicates them before forwarding to `onEvent`.
 *
 * @param onStatusChange — receives connection lifecycle updates for UI feedback
 */
export function streamVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
  attachmentIds?: string[]
  signal: AbortSignal
  onEvent: (event: ChatStreamEvent) => void
  onStatusChange?: (status: ConnectionStatus, attempt?: number) => void
}) {
  const requestId = crypto.randomUUID()
  const startedAt = performance.now()
  const runId = input.runId ?? crypto.randomUUID()
  let hasReceivedAgentEvent = false
  let firstByteMs: number | undefined

  const payload = toAgenticChatPayload({
    question: input.question,
    context: input.context,
    caseId: input.caseId,
    runId,
    attachments: input.attachments,
    attachmentIds: input.attachmentIds,
  })

  return startManagedStream(
    {
      url: `${API_BASE}/chat/agentic/stream`,
      bodyForAttempt: (afterSequence) =>
        JSON.stringify({
          ...payload,
          // -1 is the initial subscription; later attempts resume after the
          // highest public event already applied by this client.
          afterSequence,
        }),
      headers: {
        'content-type': 'application/json',
        accept: 'text/event-stream',
        'x-request-id': requestId,
      },
      runId,
      signal: input.signal,
      onEvent: (event) => {
        // Forward the event, enriching with telemetry
        if ('schemaVersion' in event && event.schemaVersion === 'agent-event.v1') {
          if (!hasReceivedAgentEvent) {
            hasReceivedAgentEvent = true
            firstByteMs = Math.round(performance.now() - startedAt)
          }
        }

        if (event.type === 'final') {
          emitTelemetry(
            'sse.performance',
            {
              operation: 'chat.agentic', phase: 'completed',
              durationMs: Math.round(performance.now() - startedAt),
              ...(firstByteMs === undefined ? {} : { firstByteMs }), mode: input.mode,
            },
            { requestId, runId },
          )
        }

        if (event.type === 'error') {
          emitTelemetry(
            'sse.failed',
            {
              operation: 'chat.agentic',
              errorType: event.error.code ?? 'unknown',
              mode: input.mode,
            },
            { requestId, runId },
          )
        }

        input.onEvent(event)
      },
      onStatusChange: (status, attempt) => {
        if (status === 'failed') {
          emitTelemetry(
            'sse.failed',
            {
              operation: 'chat.agentic',
              errorType: 'max_reconnects_exceeded',
              mode: input.mode,
            },
            { requestId, runId },
          )
        }

        input.onStatusChange?.(status, attempt)
      },
    },
    {
      idleTimeoutMs: 25_000,
      retry: {
        maxReconnectAttempts: 8,
        baseDelayMs: 500,
        maxDelayMs: 30_000,
        backoffMultiplier: 2,
        jitterFactor: 0.3,
      },
    },
  )
}

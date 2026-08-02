import { fetchEventSource } from '@microsoft/fetch-event-source'
import { parseChatStreamEvent, type ChatStreamEvent } from './streamParser'
import type { ChatImageAttachment, ChatMode, ConversationContext } from '../../types/api'
import { emitTelemetry } from '../../features/telemetry'

const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'
const MAX_INITIAL_RETRIES = 2
const INITIAL_RETRY_DELAY_MS = 750
const STREAM_INTERRUPTED_MESSAGE = 'The live response connection was interrupted. Please try again.'

class NonRetryableStreamError extends Error {}

function toAgenticChatPayload(input: {
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
}) {
  return {
    question: input.question,
    conversationId: input.context.conversationId,
    caseId: input.caseId,
    runId: input.runId,
    attachments: input.attachments,
  }
}

export function streamVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
  signal: AbortSignal
  onEvent: (event: ChatStreamEvent) => void
}) {
  const requestId = crypto.randomUUID()
  const startedAt = performance.now()
  let hasReceivedAgentEvent = false
  let terminalEventReceived = false
  let initialRetryCount = 0

  return fetchEventSource(`${API_BASE}/chat/agentic/stream`, {
    method: 'POST',
    signal: input.signal,
    openWhenHidden: true,
    headers: {
      'content-type': 'application/json',
      accept: 'text/event-stream',
      'x-request-id': requestId,
    },
    body: JSON.stringify(toAgenticChatPayload(input)),
    async onopen(response) {
      if (!response.ok) {
        throw new NonRetryableStreamError(
          response.status >= 500
            ? 'The assistant service is temporarily unavailable.'
            : `The assistant request was rejected (${response.status}).`,
        )
      }
      emitTelemetry('sse.started', { operation: 'chat.agentic', statusCode: response.status, mode: input.mode }, { requestId, runId: input.runId })
      const contentType = response.headers.get('content-type')
      if (!contentType?.startsWith('text/event-stream')) {
        throw new NonRetryableStreamError('The assistant returned an invalid streaming response.')
      }
    },
    onmessage(message) {
      const parsed = parseChatStreamEvent(message.event, message.data)
      if (!parsed) return

      hasReceivedAgentEvent = true
      terminalEventReceived = parsed.type === 'final' || parsed.type === 'error'
      if (parsed.type === 'final') emitTelemetry('sse.completed', { operation: 'chat.agentic', durationMs: Math.round(performance.now() - startedAt), mode: input.mode }, { requestId, runId: input.runId })
      if (parsed.type === 'error') emitTelemetry('sse.failed', { operation: 'chat.agentic', errorType: parsed.error.code, mode: input.mode }, { requestId, runId: input.runId })
      input.onEvent(parsed)
    },
    onclose() {
      if (!terminalEventReceived) {
        throw new Error(STREAM_INTERRUPTED_MESSAGE)
      }
      input.onEvent({ type: 'done' })
    },
    onerror(error) {
      if (
        !input.signal.aborted
        && !hasReceivedAgentEvent
        && !(error instanceof NonRetryableStreamError)
        && initialRetryCount < MAX_INITIAL_RETRIES
      ) {
        initialRetryCount += 1
        return INITIAL_RETRY_DELAY_MS * initialRetryCount
      }

      const message = error instanceof NonRetryableStreamError
        ? error.message
        : STREAM_INTERRUPTED_MESSAGE
      input.onEvent({
        type: 'error',
        error: {
          type: 'network',
          message,
          detail: error,
        },
      })
      emitTelemetry(input.signal.aborted ? 'sse.cancelled' : 'sse.failed', { operation: 'chat.agentic', errorType: message, retryCount: initialRetryCount, mode: input.mode }, { requestId, runId: input.runId })
      throw new Error(message)
    },
  })
}

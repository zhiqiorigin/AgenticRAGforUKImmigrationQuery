import { fetchEventSource } from '@microsoft/fetch-event-source'
import { parseChatStreamEvent, type ChatStreamEvent } from './streamParser'
import type { ChatMode, ConversationContext } from '../../types/api'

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
}) {
  return {
    question: input.question,
    conversationId: input.context.conversationId,
    caseId: input.caseId,
    runId: input.runId,
  }
}

export function streamVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  signal: AbortSignal
  onEvent: (event: ChatStreamEvent) => void
}) {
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
      throw new Error(message)
    },
  })
}

import { fetchEventSource } from '@microsoft/fetch-event-source'
import { parseChatStreamEvent, type ChatStreamEvent } from './streamParser'
import type { ChatMode, ConversationContext } from '../../types/api'

const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'

export function streamVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  signal: AbortSignal
  onEvent: (event: ChatStreamEvent) => void
}) {
  return fetchEventSource(`${API_BASE}/chat/${input.mode}/stream`, {
    method: 'POST',
    signal: input.signal,
    headers: {
      'content-type': 'application/json',
      accept: 'text/event-stream',
    },
    body: JSON.stringify({
      question: input.question,
      top_k: 5,
      category: input.context.category,
      known_facts: input.context.known_facts,
      prior_intent: input.context.prior_intent,
    }),
    onmessage(message) {
      const parsed = parseChatStreamEvent(message.event, message.data)
      if (parsed) input.onEvent(parsed)
    },
    onclose() {
      input.onEvent({ type: 'done' })
    },
    onerror(error) {
      input.onEvent({
        type: 'error',
        error: {
          type: 'network',
          message: error instanceof Error ? error.message : 'Stream connection failed',
          detail: error,
        },
      })
      throw error
    },
  })
}

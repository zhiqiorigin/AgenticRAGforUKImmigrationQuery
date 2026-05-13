import type { ApiError } from '../axiosClient'
import type { Citation, QueryResponse } from '../../types/api'

export type ChatStreamEvent =
  | { type: 'message_start'; messageId: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'citation_delta'; citation: Citation }
  | { type: 'final'; response: QueryResponse }
  | { type: 'error'; error: ApiError }
  | { type: 'done' }

export function parseChatStreamEvent(eventName: string, rawData: string): ChatStreamEvent | null {
  if (!rawData || rawData === '[DONE]') return { type: 'done' }

  try {
    const payload = JSON.parse(rawData) as Record<string, unknown>
    const type = String(payload.type ?? eventName)

    if (type === 'message_delta' || type === 'delta') {
      return { type: 'message_delta', delta: String(payload.delta ?? payload.content ?? '') }
    }

    if (type === 'citation_delta') {
      return { type: 'citation_delta', citation: payload.citation as Citation }
    }

    if (type === 'final') {
      return { type: 'final', response: payload.response as QueryResponse }
    }

    if (type === 'error') {
      return {
        type: 'error',
        error: {
          type: 'server',
          message: String(payload.message ?? 'Stream failed'),
          code: typeof payload.code === 'string' ? payload.code : undefined,
          traceId: typeof payload.traceId === 'string' ? payload.traceId : undefined,
          detail: payload,
        },
      }
    }
  } catch {
    return { type: 'message_delta', delta: rawData }
  }

  return null
}

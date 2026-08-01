import type { ApiError } from '../axiosClient'
import type { AgentProgressStage, PublicAgentEvent, QueryResponse } from '../../types/api'

export type ChatStreamEvent =
  | PublicAgentEvent
  | { type: 'progress'; stage: AgentProgressStage; label: string; detail?: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'final'; response: QueryResponse }
  | { type: 'error'; error: ApiError }
  | { type: 'done' }

export function parseChatStreamEvent(eventName: string, rawData: string): ChatStreamEvent | null {
  if (!rawData || rawData === '[DONE]') return { type: 'done' }

  try {
    const payload = JSON.parse(rawData) as Record<string, unknown>
    const type = String(payload.type ?? eventName)
    const isPublicAgentEvent = payload.schemaVersion === 'agent-event.v1'

    if (
      isPublicAgentEvent
      && [
        'run_started',
        'activity',
        'agent.status',
        'thinking.started',
        'thinking.delta',
        'thinking.completed',
        'retrieval.stage',
        'evidence.updated',
        'verification.started',
        'verification.retrying',
        'verification.completed',
        'answer.started',
        'answer_delta',
        'answer.completed',
        'citations.updated',
        'final',
        'error',
      ].includes(type)
    ) {
      return payload as PublicAgentEvent
    }

    if (type === 'progress') {
      return {
        type: 'progress',
        stage: String(payload.stage ?? 'queued') as AgentProgressStage,
        label: String(payload.label ?? 'Working'),
        detail: typeof payload.detail === 'string' ? payload.detail : undefined,
      }
    }

    if (type === 'message_delta' || type === 'delta') {
      return { type: 'message_delta', delta: String(payload.delta ?? payload.content ?? '') }
    }

    if (type === 'final') {
      return { type: 'final', response: payload.response as QueryResponse }
    }

    if (type === 'error') {
      const errorPayload =
        payload.error && typeof payload.error === 'object'
          ? (payload.error as Record<string, unknown>)
          : payload

      return {
        type: 'error',
        error: {
          type: 'server',
          message: String(errorPayload.message ?? 'Stream failed'),
          status: typeof errorPayload.statusCode === 'number' ? errorPayload.statusCode : undefined,
          code: typeof errorPayload.code === 'string' ? errorPayload.code : undefined,
          traceId: typeof errorPayload.traceId === 'string' ? errorPayload.traceId : undefined,
          detail: payload,
        },
      }
    }
  } catch {
    return { type: 'message_delta', delta: rawData }
  }

  return null
}

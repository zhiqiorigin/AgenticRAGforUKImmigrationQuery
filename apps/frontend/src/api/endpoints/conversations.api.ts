import { axiosClient } from '../axiosClient'
import type {
  ChatMode,
  ConversationListResponse,
  ConversationMessage,
  ConversationStatus,
  ConversationSummary,
} from '../../types/api'

export function createConversation(input: { title?: string; mode?: ChatMode; caseId?: string } = {}) {
  return axiosClient.post<ConversationSummary, ConversationSummary>('/conversations', input)
}

export function listConversations(
  input: { status?: ConversationStatus; limit?: number; offset?: number; signal?: AbortSignal } = {},
) {
  return axiosClient.get<ConversationListResponse, ConversationListResponse>('/conversations', {
    params: {
      status: input.status,
      limit: input.limit,
      offset: input.offset,
    },
    signal: input.signal,
  })
}

export function getConversation(id: string, signal?: AbortSignal) {
  return axiosClient.get<ConversationSummary, ConversationSummary>(`/conversations/${id}`, { signal })
}

export function getConversationMessages(id: string, signal?: AbortSignal) {
  return axiosClient.get<ConversationMessage[], ConversationMessage[]>(`/conversations/${id}/messages`, { signal })
}

export function updateConversation(
  id: string,
  input: { title?: string; status?: ConversationStatus },
) {
  return axiosClient.patch<ConversationSummary, ConversationSummary>(`/conversations/${id}`, input)
}

export function reorderConversations(orderedIds: string[]) {
  return axiosClient.patch<{ orderedIds: string[] }, { orderedIds: string[] }>(
    '/conversations/order',
    { orderedIds },
  )
}

export function deleteConversation(id: string) {
  return axiosClient.delete<{ deleted: true; id: string }, { deleted: true; id: string }>(
    `/conversations/${id}`,
  )
}

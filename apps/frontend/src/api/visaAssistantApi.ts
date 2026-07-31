import { apiRequest } from './client'
import type { ChatMode, ConversationContext, MetricsSnapshot, QueryResponse } from '../types/api'

export function queryVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
}) {
  return apiRequest<QueryResponse>('/chat/agentic', {
    method: 'POST',
    body: {
      question: input.question,
      conversationId: input.context.conversationId,
    },
  })
}

export function getBffMetrics() {
  return apiRequest<MetricsSnapshot>('/bff/monitoring')
}

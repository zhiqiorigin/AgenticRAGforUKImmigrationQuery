import { apiRequest } from './client'
import type { ChatMode, ConversationContext, MetricsSnapshot, QueryResponse } from '../types/api'

export function queryVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
}) {
  return apiRequest<QueryResponse>(`/chat/${input.mode}`, {
    method: 'POST',
    body: {
      question: input.question,
      top_k: 5,
      category: input.context.category,
      known_facts: input.context.known_facts,
      prior_intent: input.context.prior_intent,
    },
  })
}

export function getBffMetrics() {
  return apiRequest<MetricsSnapshot>('/bff/metrics')
}

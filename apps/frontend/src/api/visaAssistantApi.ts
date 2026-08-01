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
      top_k: 5,
      conversationId: input.context.conversationId,
      category: input.context.category,
      known_facts: input.context.knownFacts,
      prior_intent: input.context.priorIntent,
    },
  })
}

export function getBffMetrics() {
  return apiRequest<MetricsSnapshot>('/bff/monitoring')
}

import { axiosClient } from '../axiosClient'
import type { ChatMode, ConversationContext, QueryResponse } from '../../types/api'

function toAgenticChatPayload(input: {
  question: string
  context: ConversationContext
  caseId?: string
}) {
  return {
    question: input.question,
    top_k: 5,
    conversationId: input.context.conversationId,
    caseId: input.caseId,
    category: input.context.category,
    known_facts: input.context.knownFacts,
    prior_intent: input.context.priorIntent,
  }
}

export function queryVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  caseId?: string
  signal?: AbortSignal
}) {
  return axiosClient.post<QueryResponse, QueryResponse>(
    '/chat/agentic',
    toAgenticChatPayload(input),
    { signal: input.signal },
  )
}

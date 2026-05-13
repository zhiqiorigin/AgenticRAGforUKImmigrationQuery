import { axiosClient } from '../axiosClient'
import type { ChatMode, ConversationContext, QueryResponse } from '../../types/api'

export function queryVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  signal?: AbortSignal
}) {
  return axiosClient.post<QueryResponse, QueryResponse>(
    `/chat/${input.mode}`,
    {
      question: input.question,
      top_k: 5,
      category: input.context.category,
      known_facts: input.context.known_facts,
      prior_intent: input.context.prior_intent,
    },
    { signal: input.signal },
  )
}

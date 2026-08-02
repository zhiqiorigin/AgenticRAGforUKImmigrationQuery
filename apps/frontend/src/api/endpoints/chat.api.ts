import { axiosClient } from '../axiosClient'
import type { ChatImageAttachment, ChatMode, ConversationContext, QueryResponse } from '../../types/api'

function toAgenticChatPayload(input: {
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
}) {
  return {
    question: input.question,
    conversationId: input.context.conversationId,
    caseId: input.caseId,
    runId: input.runId,
    attachments: input.attachments,
  }
}

export function queryVisaAssistant(input: {
  mode: ChatMode
  question: string
  context: ConversationContext
  caseId?: string
  runId?: string
  attachments?: ChatImageAttachment[]
  signal?: AbortSignal
}) {
  return axiosClient.post<QueryResponse, QueryResponse>(
    '/chat/agentic',
    toAgenticChatPayload(input),
    { signal: input.signal },
  )
}

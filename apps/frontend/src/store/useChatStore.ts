import { create } from 'zustand'
import { getBffMetrics, queryVisaAssistant, streamVisaAssistant, type ApiError } from '../api'
import type { ChatMode, ConversationContext, Message, MetricsSnapshot, QueryResponse } from '../types/api'
import { useConversationStore } from './useConversationStore'
import { useApplicationStore } from './useApplicationStore'

type ChatState = {
  mode: ChatMode
  input: string
  isStreaming: boolean
  error: string | null
  metrics: MetricsSnapshot | null
  abortController?: AbortController
  setMode: (mode: ChatMode) => void
  setInput: (input: string) => void
  refreshMetrics: () => Promise<void>
  submitQuestion: (input: { conversationId: string; caseId?: string; question: string; context: ConversationContext }) => Promise<void>
  stopStreaming: () => void
  clearError: () => void
}

function getAgentContext(response: QueryResponse): ConversationContext {
  return {
    category: response.agentState.selectedCategories[0],
    priorIntent: response.agentState.intent ?? undefined,
    knownFacts: response.agentState.extractedFacts ?? {},
    conversationId: response.conversationId ?? undefined,
  }
}

function proposeApplicationChanges(response: QueryResponse, conversationId: string, messageId: string) {
  useApplicationStore.getState().proposeAssistantFacts({
    sourceConversationId: conversationId,
    sourceMessageId: messageId,
    facts: response.agentState.extractedFacts ?? {},
    citations: response.citations,
  })
}

export const useChatStore = create<ChatState>((set, get) => ({
  mode: 'agentic',
  input: '',
  isStreaming: false,
  error: null,
  metrics: null,
  abortController: undefined,
  setMode: (mode) => set({ mode }),
  setInput: (input) => set({ input }),
  clearError: () => set({ error: null }),
  refreshMetrics: async () => {
    try {
      set({ metrics: await getBffMetrics() })
    } catch {
      set({ metrics: null })
    }
  },
  stopStreaming: () => {
    get().abortController?.abort()
    set({ isStreaming: false, abortController: undefined })
  },
  submitQuestion: async ({ conversationId, caseId, question, context }) => {
    const trimmed = question.trim()
    if (!trimmed || get().isStreaming) return

    const mode = get().mode
    const controller = new AbortController()
    const assistantMessageId = crypto.randomUUID()
    const conversationStore = useConversationStore.getState()

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      text: trimmed,
      status: 'completed',
    }
    const assistantMessage: Message = {
      id: assistantMessageId,
      role: 'assistant',
      text: '',
      status: 'streaming',
    }

    conversationStore.appendMessage(conversationId, userMessage)
    conversationStore.appendMessage(conversationId, assistantMessage)
    set({ input: '', isStreaming: true, error: null, abortController: controller })

    let streamedText = ''
    let finalResponseReceived = false
    let streamError: ApiError | null = null

    try {
      await streamVisaAssistant({
        mode,
        question: trimmed,
        context,
        caseId,
        signal: controller.signal,
        onEvent: (event) => {
          if (controller.signal.aborted) return

          if (event.type === 'progress') {
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              progress: {
                stage: event.stage,
                label: event.label,
                detail: event.detail,
              },
            })
          }

          if (event.type === 'message_delta') {
            streamedText += event.delta
            conversationStore.updateMessage(conversationId, assistantMessageId, { text: streamedText })
          }

          if (event.type === 'final') {
            finalResponseReceived = true
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              text: event.response.answer,
              response: event.response,
              status: 'completed',
              progress: {
                stage: 'completed',
                label: 'Completed',
              },
            })
            conversationStore.updateContext(conversationId, getAgentContext(event.response))
            proposeApplicationChanges(event.response, conversationId, assistantMessageId)
          }

          if (event.type === 'error') {
            streamError = event.error
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              status: 'failed',
              error: event.error.message,
            })
            set({ error: event.error.message })
          }
        },
      })

      if (streamError) {
        throw streamError
      }

      if (!finalResponseReceived && !streamedText) {
        const response = await queryVisaAssistant({
          mode,
          question: trimmed,
          context,
          caseId,
          signal: controller.signal,
        })
        conversationStore.updateMessage(conversationId, assistantMessageId, {
          text: response.answer,
          response,
          status: 'completed',
          progress: {
            stage: 'completed',
            label: 'Completed',
          },
        })
        conversationStore.updateContext(conversationId, getAgentContext(response))
        proposeApplicationChanges(response, conversationId, assistantMessageId)
      } else if (!finalResponseReceived) {
        conversationStore.updateMessage(conversationId, assistantMessageId, { status: 'completed' })
      }
    } catch (cause) {
      if (!controller.signal.aborted && !streamedText && !streamError) {
        try {
          const response = await queryVisaAssistant({
            mode,
            question: trimmed,
            context,
            caseId,
            signal: controller.signal,
          })
          conversationStore.updateMessage(conversationId, assistantMessageId, {
            text: response.answer,
            response,
            status: 'completed',
            progress: {
              stage: 'completed',
              label: 'Completed',
            },
          })
          conversationStore.updateContext(conversationId, getAgentContext(response))
          proposeApplicationChanges(response, conversationId, assistantMessageId)
          return
        } catch (fallbackCause) {
          const message = (fallbackCause as ApiError).message ?? 'Request failed'
          conversationStore.updateMessage(conversationId, assistantMessageId, {
            status: 'failed',
            error: message,
          })
          set({ error: message })
          return
        }
      }

      const message = controller.signal.aborted ? 'Generation stopped' : (cause as ApiError).message ?? 'Request failed'
      conversationStore.updateMessage(conversationId, assistantMessageId, {
        status: controller.signal.aborted ? 'cancelled' : 'failed',
        error: message,
      })
      set({ error: message })
    } finally {
      set({ isStreaming: false, abortController: undefined })
      void get().refreshMetrics()
    }
  },
}))

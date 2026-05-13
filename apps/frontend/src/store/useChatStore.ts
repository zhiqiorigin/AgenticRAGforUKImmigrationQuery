import { create } from 'zustand'
import { getBffMetrics, queryVisaAssistant, streamVisaAssistant, type ApiError } from '../api'
import type { ChatMode, ConversationContext, Message, MetricsSnapshot, QueryResponse } from '../types/api'
import { useConversationStore } from './useConversationStore'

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
  submitQuestion: (input: { conversationId: string; question: string; context: ConversationContext }) => Promise<void>
  stopStreaming: () => void
  clearError: () => void
}

function getAgentContext(response: QueryResponse): ConversationContext {
  return {
    category: response.agent_state.selected_categories[0],
    prior_intent: response.agent_state.intent ?? undefined,
    known_facts: response.agent_state.extracted_facts ?? {},
  }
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
  submitQuestion: async ({ conversationId, question, context }) => {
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

    try {
      await streamVisaAssistant({
        mode,
        question: trimmed,
        context,
        signal: controller.signal,
        onEvent: (event) => {
          if (event.type === 'message_delta') {
            streamedText += event.delta
            conversationStore.updateMessage(conversationId, assistantMessageId, { text: streamedText })
          }

          if (event.type === 'citation_delta') {
            const current = useConversationStore
              .getState()
              .conversations.find((conversation) => conversation.id === conversationId)
              ?.messages.find((message) => message.id === assistantMessageId)

            if (current?.response) {
              conversationStore.updateMessage(conversationId, assistantMessageId, {
                response: {
                  ...current.response,
                  citations: [...current.response.citations, event.citation],
                },
              })
            }
          }

          if (event.type === 'final') {
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              text: event.response.answer,
              response: event.response,
              status: 'completed',
            })
            if (mode === 'agentic') {
              conversationStore.updateContext(conversationId, getAgentContext(event.response))
            }
          }

          if (event.type === 'error') {
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              status: 'failed',
              error: event.error.message,
            })
            set({ error: event.error.message })
          }
        },
      })

      if (!streamedText) {
        const response = await queryVisaAssistant({
          mode,
          question: trimmed,
          context,
          signal: controller.signal,
        })
        conversationStore.updateMessage(conversationId, assistantMessageId, {
          text: response.answer,
          response,
          status: 'completed',
        })
        if (mode === 'agentic') {
          conversationStore.updateContext(conversationId, getAgentContext(response))
        }
      } else {
        conversationStore.updateMessage(conversationId, assistantMessageId, { status: 'completed' })
      }
    } catch (cause) {
      if (!controller.signal.aborted && !streamedText) {
        try {
          const response = await queryVisaAssistant({
            mode,
            question: trimmed,
            context,
            signal: controller.signal,
          })
          conversationStore.updateMessage(conversationId, assistantMessageId, {
            text: response.answer,
            response,
            status: 'completed',
          })
          if (mode === 'agentic') {
            conversationStore.updateContext(conversationId, getAgentContext(response))
          }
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

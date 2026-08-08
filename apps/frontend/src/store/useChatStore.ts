import { create } from 'zustand'
import { queryVisaAssistant, streamVisaAssistant, type ApiError } from '../api'
import type { AgentRun, ChatImageAttachment, ChatMode, ConnectionStatus, ConversationContext, Message, QueryResponse } from '../types/api'
import { useConversationStore } from './useConversationStore'
import { useApplicationStore } from './useApplicationStore'
import { applyPublicAgentEvent, finishAgentRun } from '../features/chat/agentRun'
import { emitTelemetry } from '../features/telemetry'

type ChatState = {
  mode: ChatMode
  input: string
  attachments: ChatImageAttachment[]
  isStreaming: boolean
  connectionStatus: ConnectionStatus
  reconnectAttempt: number
  error: string | null
  abortController?: AbortController
  streamingConversationId?: string
  streamingMessageId?: string
  setMode: (mode: ChatMode) => void
  setInput: (input: string) => void
  setAttachments: (attachments: ChatImageAttachment[]) => void
  submitQuestion: (input: { conversationId: string; caseId?: string; question: string; attachments: ChatImageAttachment[]; context: ConversationContext }) => Promise<void>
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

function synchronizeApplicationProposal(response: QueryResponse) {
  if (response.applicationProposal) {
    useApplicationStore.getState().upsertServerProposal(response.applicationProposal)
  }
}

export const useChatStore = create<ChatState>((set, get) => ({
  mode: 'agentic',
  input: '',
  attachments: [],
  isStreaming: false,
  connectionStatus: 'idle',
  reconnectAttempt: 0,
  error: null,
  abortController: undefined,
  streamingConversationId: undefined,
  streamingMessageId: undefined,
  setMode: (mode) => set({ mode }),
  setInput: (input) => set({ input }),
  setAttachments: (attachments) => set({ attachments }),
  clearError: () => set({ error: null, connectionStatus: 'idle' }),
  stopStreaming: () => {
    const { abortController, streamingConversationId, streamingMessageId } = get()
    abortController?.abort()

    if (streamingConversationId && streamingMessageId) {
      const conversationStore = useConversationStore.getState()
      conversationStore.updateMessage(streamingConversationId, streamingMessageId, {
        status: 'cancelled',
      })
    }

    set({ isStreaming: false, abortController: undefined, streamingConversationId: undefined, streamingMessageId: undefined, connectionStatus: 'idle', reconnectAttempt: 0 })
  },
  submitQuestion: async ({ conversationId, caseId, question, attachments, context }) => {
    const trimmed = question.trim()
    if ((!trimmed && !attachments.length) || get().isStreaming) return
    const submittedQuestion = trimmed || 'Please describe the attached image.'

    const mode = get().mode
    const controller = new AbortController()
    const assistantMessageId = crypto.randomUUID()
    const runId = crypto.randomUUID()
    const conversationStore = useConversationStore.getState()
    const submittedAt = new Date().toISOString()
    emitTelemetry('chat.message.sent', { mode, attachmentCount: attachments.length }, { runId })
    if (attachments.length) emitTelemetry('attachment.added', { source: 'chat', attachmentCount: attachments.length }, { runId })

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      text: trimmed,
      attachments,
      createdAt: submittedAt,
      status: 'completed',
    }
    const assistantMessage: Message = {
      id: assistantMessageId,
      role: 'assistant',
      text: '',
      createdAt: submittedAt,
      status: 'streaming',
    }

    conversationStore.appendMessage(conversationId, userMessage)
    conversationStore.appendMessage(conversationId, assistantMessage)
    set({ input: '', attachments: [], isStreaming: true, connectionStatus: 'connecting', reconnectAttempt: 0, error: null, abortController: controller, streamingConversationId: conversationId, streamingMessageId: assistantMessageId })

    let streamedText = ''
    let finalResponseReceived = false
    let streamError: ApiError | null = null
    let agentRun: AgentRun | undefined

    try {
      await streamVisaAssistant({
        mode,
        question: submittedQuestion,
        // Only pass attachmentIds for uploaded images (new flow);
        // attachments with inline base64 are no longer used.
        attachmentIds: attachments.filter(Boolean).map((a) => a.fileId ?? a.id!),
        context,
        caseId,
        runId,
        signal: controller.signal,
        onStatusChange: (status, attempt) => {
          if (controller.signal.aborted) return
          set({
            connectionStatus: status,
            reconnectAttempt: attempt ?? 0,
          })
        },
        onEvent: (event) => {
          if (controller.signal.aborted) return

          if ('schemaVersion' in event) {
            if (
              agentRun
              && agentRun.runId === event.runId
              && event.sequence <= agentRun.lastSequence
            ) {
              return
            }
            agentRun = applyPublicAgentEvent(agentRun, event)

            if (event.type === 'answer_delta') {
              if (typeof event.offset === 'number') {
                if (event.offset > streamedText.length) {
                  return
                }
                const existing = streamedText.slice(
                  event.offset,
                  event.offset + event.delta.length,
                )
                if (existing !== event.delta) {
                  streamedText = `${streamedText.slice(0, event.offset)}${event.delta}`
                }
              } else {
                streamedText += event.delta
              }
              conversationStore.updateMessage(conversationId, assistantMessageId, {
                text: streamedText,
                agentRun,
              })
              return
            }

            if (event.type === 'final') {
              finalResponseReceived = true
              conversationStore.updateMessage(conversationId, assistantMessageId, {
                text: event.response.answer,
                response: event.response,
                status: 'completed',
                agentRun,
              })
              conversationStore.updateContext(conversationId, getAgentContext(event.response))
              synchronizeApplicationProposal(event.response)
              return
            }

            if (event.type === 'error') {
              streamError = {
                type: 'server',
                message: event.error.message,
                code: event.error.code,
                detail: event.error,
              }
              conversationStore.updateMessage(conversationId, assistantMessageId, {
                status: event.error.status === 'cancelled' ? 'cancelled' : 'failed',
                error: event.error.message,
                agentRun,
              })
              set({ error: event.error.message })
              return
            }

            conversationStore.updateMessage(conversationId, assistantMessageId, { agentRun })
            return
          }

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
            agentRun = finishAgentRun(agentRun, 'completed', 'Answer ready')
            conversationStore.updateMessage(conversationId, assistantMessageId, {
              text: event.response.answer,
              response: event.response,
              status: 'completed',
              agentRun,
              progress: {
                stage: 'completed',
                label: 'Completed',
              },
            })
            conversationStore.updateContext(conversationId, getAgentContext(event.response))
            synchronizeApplicationProposal(event.response)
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
          question: submittedQuestion,
          attachmentIds: attachments.filter(Boolean).map((a) => a.fileId ?? a.id!),
          context,
          caseId,
          runId,
          signal: controller.signal,
        })
        conversationStore.updateMessage(conversationId, assistantMessageId, {
          text: response.answer,
          response,
          status: 'completed',
          agentRun: finishAgentRun(agentRun, 'completed', 'Answer ready'),
          progress: {
            stage: 'completed',
            label: 'Completed',
          },
        })
        conversationStore.updateContext(conversationId, getAgentContext(response))
        synchronizeApplicationProposal(response)
      } else if (!finalResponseReceived) {
        agentRun = finishAgentRun(agentRun, 'completed', 'Answer ready')
        conversationStore.updateMessage(conversationId, assistantMessageId, {
          status: 'completed',
          agentRun,
        })
      }
    } catch (cause) {
      if (!controller.signal.aborted && !streamedText && !streamError) {
        try {
          const response = await queryVisaAssistant({
            mode,
            question: submittedQuestion,
            attachmentIds: attachments.filter(Boolean).map((a) => a.fileId ?? a.id!),
            context,
            caseId,
            runId,
            signal: controller.signal,
          })
          conversationStore.updateMessage(conversationId, assistantMessageId, {
            text: response.answer,
            response,
            status: 'completed',
            agentRun: finishAgentRun(agentRun, 'completed', 'Answer ready'),
            progress: {
              stage: 'completed',
              label: 'Completed',
            },
          })
          conversationStore.updateContext(conversationId, getAgentContext(response))
          synchronizeApplicationProposal(response)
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
      if (!agentRun || agentRun.status === 'running') {
        agentRun = finishAgentRun(
          agentRun,
          controller.signal.aborted ? 'cancelled' : 'failed',
          message,
        )
      }
      conversationStore.updateMessage(conversationId, assistantMessageId, {
        status: controller.signal.aborted ? 'cancelled' : 'failed',
        error: message,
        agentRun,
      })
      set({ error: message })
    } finally {
      set({ isStreaming: false, abortController: undefined, streamingConversationId: undefined, streamingMessageId: undefined, connectionStatus: 'idle', reconnectAttempt: 0 })
    }
  },
}))

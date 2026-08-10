import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ChatMode, ConversationContext, ConversationMessage, ConversationSummary, Message } from '../types/api'
import { emitTelemetry } from '../features/telemetry'
import { resolveChatImageUrl } from '../api/endpoints/chat-images.api'

export type Conversation = {
  id: string
  caseId?: string | null
  title: string
  mode: ChatMode
  messages: Message[]
  messagesHydratedAt?: number
  messageCount: number
  sortOrder: number
  context: ConversationContext
  createdAt: string
  updatedAt: string
}

type ConversationState = {
  conversations: Conversation[]
  currentConversationId?: string
  setCurrentConversationId: (id?: string) => void
  createConversation: (input?: { title?: string; mode?: ChatMode; caseId?: string }) => Conversation
  appendMessage: (conversationId: string, message: Message) => void
  updateMessage: (conversationId: string, messageId: string, patch: Partial<Message>) => void
  updateContext: (conversationId: string, context: ConversationContext) => void
  hydrateConversation: (conversation: ConversationSummary, messages?: ConversationMessage[]) => void
  hydrateConversationSummaries: (conversations: ConversationSummary[]) => void
  renameConversation: (conversationId: string, title: string) => void
  removeConversation: (conversationId: string) => void
  reorderConversations: (orderedIds: string[]) => void
  resetConversation: (conversationId: string) => void
}

const emptyContext: ConversationContext = { knownFacts: {} }

function toUiContext(conversation: ConversationSummary): ConversationContext {
  return {
    category: conversation.context.category,
    priorIntent: conversation.context.priorIntent,
    knownFacts: conversation.context.knownFacts ?? {},
    missingFacts: conversation.context.missingFacts ?? [],
    conversationId: conversation.id,
  }
}

function toUiMessage(message: ConversationMessage): Message | null {
  return {
    id: message.id,
    role: message.role,
    text: message.text,
    createdAt: message.createdAt,
    status: message.status,
    response: message.response,
    error: message.error,
    applicationAction: message.applicationAction,
    attachments: message.attachments?.map((attachment) => ({
      ...attachment,
      url: resolveChatImageUrl(attachment.url),
    })),
  }
}

function preserveLocalRunState(serverMessages: Message[], localMessages: Message[]) {
  return serverMessages.map((serverMessage, index) => {
    if (serverMessage.role !== 'assistant') return serverMessage

    const localMessage =
      localMessages.find((message) => message.id === serverMessage.id)
      ?? [...localMessages]
        .reverse()
        .find(
          (message) =>
            message.role === 'assistant'
            && message.text === serverMessage.text,
        )
      ?? (
        localMessages[index]?.role === 'assistant'
          ? localMessages[index]
          : undefined
      )

    if (!localMessage) return serverMessage

    return {
      ...serverMessage,
      ...(localMessage.agentRun ? { agentRun: localMessage.agentRun } : {}),
      ...(localMessage.progress ? { progress: localMessage.progress } : {}),
    }
  })
}

export const useConversationStore = create<ConversationState>()(
  persist(
    (set) => ({
      conversations: [],
      currentConversationId: undefined,
      setCurrentConversationId: (id) => {
        if (id) emitTelemetry('conversation.selected', { source: 'recent_list' })
        set({ currentConversationId: id })
      },
      createConversation: (input) => {
        const now = new Date().toISOString()
        const id = crypto.randomUUID()
        const conversation: Conversation = {
          id,
          caseId: input?.caseId ?? null,
          title: input?.title ?? 'New visa conversation',
          mode: input?.mode ?? 'agentic',
          messages: [],
          messageCount: 0,
          sortOrder: 0,
          context: { ...emptyContext, conversationId: id },
          createdAt: now,
          updatedAt: now,
        }

        set((state) => ({
          conversations: [conversation, ...state.conversations],
          currentConversationId: conversation.id,
        }))

        emitTelemetry('conversation.created', { mode: conversation.mode })

        return conversation
      },
      appendMessage: (conversationId, message) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  messages: [...conversation.messages, message],
                  messagesHydratedAt: Date.now(),
                  messageCount: (conversation.messageCount ?? conversation.messages.length) + 1,
                  updatedAt: new Date().toISOString(),
                }
              : conversation,
          ),
        })),
      updateMessage: (conversationId, messageId, patch) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  messages: conversation.messages.map((message) =>
                    message.id === messageId ? { ...message, ...patch } : message,
                  ),
                  messagesHydratedAt: Date.now(),
                  updatedAt: new Date().toISOString(),
                }
              : conversation,
          ),
        })),
      updateContext: (conversationId, context) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? { ...conversation, context: { ...context, conversationId }, updatedAt: new Date().toISOString() }
              : conversation,
          ),
        })),
      hydrateConversation: (serverConversation, serverMessages) =>
        set((state) => {
          const hydrated: Conversation = {
            id: serverConversation.id,
            caseId: serverConversation.caseId,
            title: serverConversation.title,
            mode: serverConversation.mode,
            messages: serverMessages?.map(toUiMessage).filter((message): message is Message => Boolean(message)) ?? [],
            messagesHydratedAt: serverMessages === undefined ? undefined : Date.now(),
            messageCount: serverConversation.messageCount,
            sortOrder: serverConversation.sortOrder ?? 0,
            context: toUiContext(serverConversation),
            createdAt: serverConversation.createdAt,
            updatedAt: serverConversation.updatedAt,
          }
          const exists = state.conversations.some((conversation) => conversation.id === hydrated.id)

          return {
            conversations: exists
              ? state.conversations.map((conversation) =>
                  conversation.id === hydrated.id
                    ? {
                        ...conversation,
                        ...hydrated,
                        messages: serverMessages === undefined
                          ? conversation.messages
                          : preserveLocalRunState(hydrated.messages, conversation.messages),
                        messagesHydratedAt: serverMessages === undefined
                          ? conversation.messagesHydratedAt
                          : hydrated.messagesHydratedAt,
                      }
                    : conversation,
                )
              : [hydrated, ...state.conversations],
            currentConversationId: hydrated.id,
          }
        }),
      hydrateConversationSummaries: (serverConversations) =>
        set((state) => {
          const existingById = new Map(state.conversations.map((conversation) => [conversation.id, conversation]))
          const hydrated = serverConversations.map((serverConversation) => {
            const existing = existingById.get(serverConversation.id)
            return {
              id: serverConversation.id,
              caseId: serverConversation.caseId,
              title: serverConversation.title,
              mode: serverConversation.mode,
              messages: existing?.messages ?? [],
              messagesHydratedAt: existing?.messagesHydratedAt,
              messageCount: serverConversation.messageCount,
              sortOrder: serverConversation.sortOrder ?? 0,
              context: toUiContext(serverConversation),
              createdAt: serverConversation.createdAt,
              updatedAt: serverConversation.updatedAt,
            }
          })
          return {
            conversations: hydrated.slice(0, 30),
            currentConversationId: hydrated.some((conversation) => conversation.id === state.currentConversationId)
              ? state.currentConversationId
              : hydrated[0]?.id,
          }
        }),
      resetConversation: (conversationId) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  messages: [],
                  messagesHydratedAt: Date.now(),
                  messageCount: 0,
                  context: { ...emptyContext, conversationId },
                  updatedAt: new Date().toISOString(),
                }
              : conversation,
          ),
        })),
      renameConversation: (conversationId, title) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? { ...conversation, title }
              : conversation,
          ),
        })),
      removeConversation: (conversationId) =>
        set((state) => {
          const conversations = state.conversations.filter(
            (conversation) => conversation.id !== conversationId,
          )
          return {
            conversations,
            currentConversationId:
              state.currentConversationId === conversationId
                ? conversations[0]?.id
                : state.currentConversationId,
          }
        }),
      reorderConversations: (orderedIds) =>
        set((state) => {
          const byId = new Map(
            state.conversations.map((conversation) => [conversation.id, conversation]),
          )
          const ordered = orderedIds.flatMap((id, index) => {
            const conversation = byId.get(id)
            if (!conversation) return []
            byId.delete(id)
            return [{ ...conversation, sortOrder: index + 1 }]
          })
          return { conversations: [...ordered, ...byId.values()] }
        }),
    }),
    {
      name: 'ukvisacompass-conversations',
      // Message bodies can be large (especially citations and agent metadata), so
      // they must be fetched from the BFF rather than stored in localStorage.
      // Bumping the version discards the legacy full-history cache on the next load.
      version: 2,
      partialize: (state) => ({
        conversations: state.conversations.slice(0, 20).map((conversation) => ({
          ...conversation,
          messages: [],
          messagesHydratedAt: undefined,
        })),
        currentConversationId: state.currentConversationId,
      }),
    },
  ),
)

export function selectCurrentConversation(state: ConversationState) {
  return state.conversations.find((conversation) => conversation.id === state.currentConversationId)
}

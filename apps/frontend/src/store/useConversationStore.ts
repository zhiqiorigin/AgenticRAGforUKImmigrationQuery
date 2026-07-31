import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ChatMode, ConversationContext, ConversationMessage, ConversationSummary, Message } from '../types/api'

export type Conversation = {
  id: string
  caseId?: string | null
  title: string
  mode: ChatMode
  messages: Message[]
  messageCount: number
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
  if (message.role === 'system') return null

  return {
    id: message.id,
    role: message.role,
    text: message.text,
    createdAt: message.createdAt,
    status: message.status,
    response: message.response,
    error: message.error,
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
      setCurrentConversationId: (id) => set({ currentConversationId: id }),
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
          context: { ...emptyContext, conversationId: id },
          createdAt: now,
          updatedAt: now,
        }

        set((state) => ({
          conversations: [conversation, ...state.conversations],
          currentConversationId: conversation.id,
        }))

        return conversation
      },
      appendMessage: (conversationId, message) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  messages: [...conversation.messages, message],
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
      hydrateConversation: (serverConversation, serverMessages = []) =>
        set((state) => {
          const hydrated: Conversation = {
            id: serverConversation.id,
            caseId: serverConversation.caseId,
            title: serverConversation.title,
            mode: serverConversation.mode,
            messages: serverMessages.map(toUiMessage).filter((message): message is Message => Boolean(message)),
            messageCount: serverConversation.messageCount,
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
                        messages: hydrated.messages.length
                          ? preserveLocalRunState(hydrated.messages, conversation.messages)
                          : conversation.messages,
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
              messageCount: serverConversation.messageCount,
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
              ? { ...conversation, messages: [], messageCount: 0, context: { ...emptyContext, conversationId }, updatedAt: new Date().toISOString() }
              : conversation,
          ),
        })),
    }),
    {
      name: 'ukvisacompass-conversations',
      version: 1,
      partialize: (state) => ({
        conversations: state.conversations.slice(0, 20),
        currentConversationId: state.currentConversationId,
      }),
    },
  ),
)

export function selectCurrentConversation(state: ConversationState) {
  return state.conversations.find((conversation) => conversation.id === state.currentConversationId)
}

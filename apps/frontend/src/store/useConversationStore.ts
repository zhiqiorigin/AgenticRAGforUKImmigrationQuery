import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ChatMode, ConversationContext, Message } from '../types/api'

export type Conversation = {
  id: string
  title: string
  mode: ChatMode
  messages: Message[]
  context: ConversationContext
  createdAt: string
  updatedAt: string
}

type ConversationState = {
  conversations: Conversation[]
  currentConversationId?: string
  setCurrentConversationId: (id?: string) => void
  createConversation: (input?: { title?: string; mode?: ChatMode }) => Conversation
  appendMessage: (conversationId: string, message: Message) => void
  updateMessage: (conversationId: string, messageId: string, patch: Partial<Message>) => void
  updateContext: (conversationId: string, context: ConversationContext) => void
  resetConversation: (conversationId: string) => void
}

const emptyContext: ConversationContext = { known_facts: {} }

export const useConversationStore = create<ConversationState>()(
  persist(
    (set) => ({
      conversations: [],
      currentConversationId: undefined,
      setCurrentConversationId: (id) => set({ currentConversationId: id }),
      createConversation: (input) => {
        const now = new Date().toISOString()
        const conversation: Conversation = {
          id: crypto.randomUUID(),
          title: input?.title ?? 'New visa conversation',
          mode: input?.mode ?? 'agentic',
          messages: [],
          context: emptyContext,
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
              ? { ...conversation, context, updatedAt: new Date().toISOString() }
              : conversation,
          ),
        })),
      resetConversation: (conversationId) =>
        set((state) => ({
          conversations: state.conversations.map((conversation) =>
            conversation.id === conversationId
              ? { ...conversation, messages: [], context: emptyContext, updatedAt: new Date().toISOString() }
              : conversation,
          ),
        })),
    }),
    {
      name: 'memora-conversations',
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

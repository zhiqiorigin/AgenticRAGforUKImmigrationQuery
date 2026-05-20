import { ChatWindow } from '../../../components/chat'
import type { Conversation } from '../../../store/useConversationStore'
import type { Message } from '../../../types/api'
import { AssistantWelcomePanel } from './AssistantWelcomePanel'

export function AssistantChatPane({
  conversation,
  input,
  isStreaming,
  error,
  onInputChange,
  onStop,
  onSubmit,
}: {
  conversation?: Conversation
  input: string
  isStreaming: boolean
  error: string | null
  onInputChange: (value: string) => void
  onStop: () => void
  onSubmit: (conversation: Conversation) => void
}) {
  const messages: Message[] = conversation?.messages ?? []

  return (
    <section className="assistant-chat-canvas" aria-label="UK visa chat workspace">
      <ChatWindow
        messages={messages}
        input={input}
        isStreaming={isStreaming}
        error={error}
        onInputChange={onInputChange}
        onStop={onStop}
        emptyContent={<AssistantWelcomePanel onPick={onInputChange} />}
        onSubmit={() => {
          if (!conversation) return
          onSubmit(conversation)
        }}
      />
    </section>
  )
}

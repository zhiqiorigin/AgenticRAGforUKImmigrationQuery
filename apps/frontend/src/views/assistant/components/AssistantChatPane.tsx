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
    <div className="assistant-chat-stack">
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
      <p className="assistant-privacy-note">您的对话内容将在隐私保护下处理，仅用于提供专业建议。</p>
    </div>
  )
}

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
  isRecentPanelCollapsed,
  onToggleRecentPanel,
  onSubmit,
}: {
  conversation?: Conversation
  input: string
  isStreaming: boolean
  error: string | null
  onInputChange: (value: string) => void
  onStop: () => void
  isRecentPanelCollapsed: boolean
  onToggleRecentPanel: () => void
  onSubmit: (conversation: Conversation) => void
}) {
  const messages: Message[] = conversation?.messages ?? []

  return (
    <section className="assistant-chat-canvas" aria-label="UK visa chat workspace">
      <div className="assistant-chat-topbar">
        <div className="assistant-chat-topbar-left" aria-hidden="true" />
        <button
          className="chat-topbar-button"
          type="button"
          aria-label={isRecentPanelCollapsed ? '展开最近对话' : '隐藏最近对话'}
          aria-pressed={!isRecentPanelCollapsed}
          onClick={onToggleRecentPanel}
        >
          <span className="chat-topbar-icon recent-panel" aria-hidden="true" />
        </button>
      </div>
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

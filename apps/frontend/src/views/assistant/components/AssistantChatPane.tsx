import { ChatWindow } from '../../../components/chat'
import { useTranslation } from '../../../i18n/useTranslation'
import type { Conversation } from '../../../store/useConversationStore'
import type { ChatImageAttachment, ConnectionStatus, Message } from '../../../types/api'
import { AssistantWelcomePanel } from './AssistantWelcomePanel'

export function AssistantChatPane({
  conversation,
  isConversationLoading,
  input,
  attachments,
  isStreaming,
  connectionStatus,
  reconnectAttempt,
  error,
  onInputChange,
  onAttachmentsChange,
  onStop,
  onErrorDismiss,
  onSubmit,
}: {
  conversation?: Conversation
  isConversationLoading: boolean
  input: string
  attachments: ChatImageAttachment[]
  isStreaming: boolean
  connectionStatus?: ConnectionStatus
  reconnectAttempt?: number
  error: string | null
  onInputChange: (value: string) => void
  onAttachmentsChange: (attachments: ChatImageAttachment[]) => void
  onStop: () => void
  onErrorDismiss: () => void
  onSubmit: (conversation: Conversation) => void
}) {
  const { t } = useTranslation()
  const messages: Message[] = conversation?.messages ?? []

  return (
    <div className="assistant-chat-stack">
      <section className="assistant-chat-canvas" aria-label="UK visa chat workspace">
        {isConversationLoading ? (
          <div className="conversation-loading-state" aria-live="polite" aria-busy="true">
            <span className="conversation-loading-avatar" aria-hidden="true" />
            <div aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
            <p>Loading conversation…</p>
          </div>
        ) : (
          <ChatWindow
            messages={messages}
            input={input}
            attachments={attachments}
            isStreaming={isStreaming}
            connectionStatus={connectionStatus}
            reconnectAttempt={reconnectAttempt}
            error={error}
            onInputChange={onInputChange}
            onAttachmentsChange={onAttachmentsChange}
            onStop={onStop}
            onErrorDismiss={onErrorDismiss}
            emptyContent={<AssistantWelcomePanel onPick={onInputChange} />}
            onSubmit={() => {
              if (!conversation) return
              onSubmit(conversation)
            }}
          />
        )}
      </section>
      <p className="assistant-privacy-note">{t('chat.privacyNote')}</p>
    </div>
  )
}

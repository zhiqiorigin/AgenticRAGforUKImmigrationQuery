import type { ReactNode } from 'react'
import type { Message } from '../../types/api'
import { ChatComposer } from './ChatComposer'
import { ChatMessage } from './ChatMessage'
import { useTranslation } from '../../i18n/useTranslation'

export function ChatWindow({
  messages,
  input,
  isStreaming,
  error,
  onInputChange,
  onSubmit,
  onStop,
  emptyContent,
}: {
  messages: Message[]
  input: string
  isStreaming: boolean
  error: string | null
  onInputChange: (value: string) => void
  onSubmit: () => void
  onStop: () => void
  emptyContent?: ReactNode
}) {
  const { t } = useTranslation()
  const errorIsShownInMessage = Boolean(error && messages.some((message) => message.error === error))

  return (
    <section className="chat-window">
      {messages.length === 0 && !isStreaming ? (
        <div className="empty-state">
          {emptyContent ?? (
            <>
              <div className="document-visual" aria-hidden="true">
                <i />
                <span />
                <span />
                <span />
              </div>
              <h2>{t('chat.emptyTitle')}</h2>
              <p>{t('chat.emptyCopy')}</p>
            </>
          )}
        </div>
      ) : (
        <div className="message-list">
          {messages.map((message) => (
            <ChatMessage message={message} onSuggestedReply={onInputChange} key={message.id} />
          ))}
        </div>
      )}

      {error && !errorIsShownInMessage ? <div className="error-banner">{error}</div> : null}
      <ChatComposer
        value={input}
        isLoading={isStreaming}
        onChange={onInputChange}
        onSubmit={onSubmit}
        onStop={onStop}
      />
      <p className="chat-privacy-note">您的对话内容将在隐私保护下处理，仅用于提供专业建议。</p>
    </section>
  )
}

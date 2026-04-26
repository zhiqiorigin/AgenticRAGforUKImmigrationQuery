import type { Message } from '../../../types/api'

export function MessageList({
  messages,
  isLoading,
}: {
  messages: Message[]
  isLoading: boolean
}) {
  if (messages.length === 0 && !isLoading) {
    return (
      <div className="empty-state">
        <div className="document-visual" aria-hidden="true">
          <i />
          <span />
          <span />
          <span />
        </div>
        <h2>Start with a visa question</h2>
        <p>Ask a policy question, or answer a clarification prompt to continue a multi-turn flow.</p>
      </div>
    )
  }

  return (
    <div className="message-list">
      {messages.map((message) => (
        <article className={`message ${message.role}`} key={message.id}>
          <div className="message-meta">{message.role === 'user' ? 'You' : 'Assistant'}</div>
          <p>{message.text}</p>
        </article>
      ))}
      {isLoading ? (
        <article className="message assistant loading">
          <div className="message-meta">Assistant</div>
          <p>Checking policy evidence...</p>
        </article>
      ) : null}
    </div>
  )
}

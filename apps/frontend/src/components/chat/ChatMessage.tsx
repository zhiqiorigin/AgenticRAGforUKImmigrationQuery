import type { Message } from '../../types/api'
import { ChatMarkdown } from './ChatMarkdown'
import { ChatMessageActions } from './ChatMessageActions'

export function ChatMessage({ message }: { message: Message }) {
  const isAssistant = message.role === 'assistant'
  const isStreaming = message.status === 'streaming'

  return (
    <article className={`message ${message.role} ${message.status ?? ''}`}>
      <div className="message-meta">
        {message.role === 'user' ? 'You' : 'Assistant'}
        {message.status === 'failed' ? <span>Failed</span> : null}
        {message.status === 'cancelled' ? <span>Stopped</span> : null}
      </div>
      {isAssistant ? (
        <ChatMarkdown
          content={message.text || (isStreaming ? 'Checking policy evidence...' : '')}
          isStreaming={isStreaming}
        />
      ) : (
        <p>{message.text}</p>
      )}
      {message.error ? <p className="message-error">{message.error}</p> : null}
      {isAssistant && message.text ? <ChatMessageActions content={message.text} /> : null}
    </article>
  )
}

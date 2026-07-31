import type { Message } from '../../types/api'
import { ChatMarkdown } from './ChatMarkdown'
import { ChatMessageActions } from './ChatMessageActions'
import { WorkflowProposalReview } from '../workflow/WorkflowProposalReview'
import { useApplicationStore } from '../../store/useApplicationStore'
import { EvidenceDisclosure } from './EvidenceDisclosure'
import { AgentActivityTimeline } from './AgentActivityTimeline'

export function ChatMessage({
  message,
  onSuggestedReply,
  retryQuestion,
  onRetry,
}: {
  message: Message
  onSuggestedReply?: (value: string) => void
  retryQuestion?: string
  onRetry?: (question: string) => void
}) {
  const isAssistant = message.role === 'assistant'
  const isStreaming = message.status === 'streaming'
  const proposal = useApplicationStore((state) => state.application?.proposals.find((item) => item.sourceMessageId === message.id))
  const response = message.response

  return (
    <article className={`message ${message.role} ${message.status ?? ''}`}>
      <div className="message-meta">
        <strong>{message.role === 'user' ? 'You' : 'Assistant'}</strong>
        {message.status === 'failed' ? <span>Failed</span> : null}
        {message.status === 'cancelled' ? <span>Stopped</span> : null}
      </div>
      {isAssistant && message.agentRun ? <AgentActivityTimeline run={message.agentRun} /> : null}
      {isAssistant && isStreaming && message.progress && !message.agentRun ? (
        <div className="message-progress" aria-live="polite">
          <span>{message.progress.label}</span>
          {message.progress.detail ? <em>{message.progress.detail}</em> : null}
        </div>
      ) : null}
      {isAssistant && message.text ? (
        <ChatMarkdown
          content={message.text}
          isStreaming={isStreaming}
        />
      ) : !isAssistant ? (
        <p>{message.text}</p>
      ) : null}
      {message.error ? <p className="message-error">{message.error}</p> : null}
      {message.status === 'failed' && retryQuestion ? (
        <div className="message-retry-actions">
          <button type="button" onClick={() => onRetry?.(retryQuestion)}>
            <svg aria-hidden="true" viewBox="0 0 24 24">
              <path d="M5 8v5h5" />
              <path d="M6.6 17a7 7 0 1 0-.7-8.2L5 10" />
            </svg>
            Retry
          </button>
        </div>
      ) : null}
      {isAssistant && response?.agentState.nextQuestion ? (
        <section className="chat-clarification-card">
          <span>Information needed</span>
          <strong>{response.agentState.nextQuestion}</strong>
          <p>This answer may change when you provide the missing information.</p>
          <button type="button" className="secondary-action" onClick={() => onSuggestedReply?.(response.agentState.nextQuestion ?? '')}>Answer this question</button>
        </section>
      ) : null}
      {isAssistant && message.text ? <ChatMessageActions content={message.text} createdAt={message.createdAt} /> : null}
      {isAssistant && response ? <EvidenceDisclosure response={response} /> : null}
      {isAssistant && proposal ? <WorkflowProposalReview proposal={proposal} variant="compact" /> : null}
    </article>
  )
}

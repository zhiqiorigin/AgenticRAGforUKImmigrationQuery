import type { Message } from '../../types/api'
import { ChatMarkdown } from './ChatMarkdown'
import { ChatMessageActions } from './ChatMessageActions'
import { WorkflowProposalReview } from '../workflow/WorkflowProposalReview'
import { useApplicationStore } from '../../store/useApplicationStore'
import { EvidenceDisclosure } from './EvidenceDisclosure'

export function ChatMessage({ message, onSuggestedReply }: { message: Message; onSuggestedReply?: (value: string) => void }) {
  const isAssistant = message.role === 'assistant'
  const isStreaming = message.status === 'streaming'
  const proposal = useApplicationStore((state) => state.application?.proposals.find((item) => item.sourceMessageId === message.id))
  const response = message.response

  return (
    <article className={`message ${message.role} ${message.status ?? ''}`}>
      <div className="message-meta">
        {message.role === 'user' ? 'You' : 'Assistant'}
        {message.status === 'failed' ? <span>Failed</span> : null}
        {message.status === 'cancelled' ? <span>Stopped</span> : null}
      </div>
      {isAssistant && isStreaming && message.progress ? (
        <div className="message-progress" aria-live="polite">
          <span>{message.progress.label}</span>
          {message.progress.detail ? <em>{message.progress.detail}</em> : null}
        </div>
      ) : null}
      {isAssistant ? (
        <ChatMarkdown
          content={message.text || (isStreaming ? message.progress?.label ?? 'Checking policy evidence...' : '')}
          isStreaming={isStreaming}
        />
      ) : (
        <p>{message.text}</p>
      )}
      {message.error ? <p className="message-error">{message.error}</p> : null}
      {isAssistant && response?.agentState.nextQuestion ? (
        <section className="chat-clarification-card">
          <span>Information needed</span>
          <strong>{response.agentState.nextQuestion}</strong>
          <p>This answer may change when you provide the missing information.</p>
          <button type="button" className="secondary-action" onClick={() => onSuggestedReply?.(response.agentState.nextQuestion ?? '')}>Answer this question</button>
        </section>
      ) : null}
      {isAssistant && response ? <EvidenceDisclosure response={response} /> : null}
      {isAssistant && response?.agentState.nextAction ? <div className="chat-next-action"><span>Suggested next step</span><strong>{response.agentState.nextAction}</strong></div> : null}
      {isAssistant && proposal ? <WorkflowProposalReview proposal={proposal} variant="compact" /> : null}
      {isAssistant && message.text ? <ChatMessageActions content={message.text} /> : null}
    </article>
  )
}

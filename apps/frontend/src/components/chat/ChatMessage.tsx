import { memo, useState } from 'react'
import type { ChatImageAttachment, ConnectionStatus, Message } from '../../types/api'
import { ChatMarkdown } from './ChatMarkdown'
import { ChatMessageActions } from './ChatMessageActions'
import { WorkflowProposalReview } from '../workflow/WorkflowProposalReview'
import { useApplicationStore } from '../../store/useApplicationStore'
import { EvidenceDisclosure } from './EvidenceDisclosure'
import { AgentActivityTimeline } from './AgentActivityTimeline'
import { ApplicationActionReceiptCard } from './ApplicationActionReceiptCard'
import { ChatImagePreview } from './ChatImagePreview'

export const ChatMessage = memo(function ChatMessage({
  message,
  onSuggestedReply,
  retryQuestion,
  retryAttachments,
  onRetry,
  connectionStatus,
  reconnectAttempt,
}: {
  message: Message
  onSuggestedReply?: (value: string) => void
  retryQuestion?: string
  retryAttachments?: ChatImageAttachment[]
  onRetry?: (question: string, attachments: ChatImageAttachment[]) => void
  connectionStatus?: ConnectionStatus
  reconnectAttempt?: number
}) {
  const [previewAttachment, setPreviewAttachment] = useState<ChatImageAttachment>()
  const isAssistant = message.role === 'assistant'
  const isStreaming = message.status === 'streaming'
  const response = message.response
  const receiptProposal = useApplicationStore((state) =>
    message.applicationAction
      ? state.application?.proposals.find(
          (item) => item.id === message.applicationAction?.proposalId,
        )
      : undefined,
  )
  const proposal = useApplicationStore((state) =>
    state.application?.proposals.find((item) =>
      response?.applicationProposal
        ? item.id === response.applicationProposal.id
        : item.sourceMessageId === message.id,
    ),
  )

  if (message.role === 'system' && message.applicationAction) {
    return (
      <article className="message system completed">
        <ApplicationActionReceiptCard
          receipt={message.applicationAction}
          proposal={receiptProposal}
        />
      </article>
    )
  }

  return (
    <article className={`message ${message.role} ${message.status ?? ''}`}>
      {message.status === 'failed' ? (
        <div className="message-meta message-meta-failed">
          <span>Failed</span>
        </div>
      ) : null}
      {isAssistant && isStreaming && connectionStatus === 'reconnecting' ? (
        <div className="message-reconnecting-indicator" aria-live="polite">
          <span className="agent-thinking-pulse" aria-hidden="true" />
          <span>Reconnecting{reconnectAttempt ? ` (attempt ${reconnectAttempt})` : ''}…</span>
        </div>
      ) : null}
      {isAssistant && message.agentRun ? <AgentActivityTimeline run={message.agentRun} /> : null}
      {isAssistant && isStreaming && message.progress && !message.agentRun ? (
        <div className="message-progress" aria-live="polite">
          <span>{message.progress.label}</span>
          {message.progress.detail ? <em>{message.progress.detail}</em> : null}
        </div>
      ) : null}
      {message.attachments?.length ? (
        <div className="message-image-grid" aria-label="Attached images">
          {message.attachments.map((attachment) => (
            <button
              type="button"
              aria-label={`Preview ${attachment.name}`}
              onClick={() => setPreviewAttachment(attachment)}
              key={attachment.fileId}
            >
              <img src={attachment.previewUrl ?? attachment.url ?? attachment.dataUrl} alt={attachment.name} loading="lazy" />
            </button>
          ))}
        </div>
      ) : null}
      {previewAttachment ? (
        <ChatImagePreview
          attachment={previewAttachment}
          onClose={() => setPreviewAttachment(undefined)}
        />
      ) : null}
      {isAssistant && message.text ? (
        <ChatMarkdown
          content={message.text}
          isStreaming={isStreaming || message.status === 'cancelled'}
        />
      ) : !isAssistant && message.text ? (
        <p>{message.text}</p>
      ) : null}
      {message.status === 'failed' && message.error ? (
        <p className="message-error">{message.error}</p>
      ) : null}
      {message.status === 'cancelled' ? (
        <p className="message-cancelled-notice">Request was cancelled</p>
      ) : null}
      {(message.status === 'failed' || message.status === 'cancelled') && retryQuestion ? (
        <div className="message-retry-actions">
          <button type="button" onClick={() => onRetry?.(retryQuestion, retryAttachments ?? [])}>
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
      {isAssistant && response?.applicationCaseSelection ? (
        <section className="chat-clarification-card" aria-label="Choose an application">
          <span>Application needed</span>
          <strong>Which application should I use?</strong>
          <div className="message-retry-actions">
            {response.applicationCaseSelection.candidates.map((candidate) => (
              <button
                type="button"
                key={candidate.caseRef}
                onClick={() =>
                  onSuggestedReply?.(
                    `Use my ${candidate.title} (${candidate.route ?? 'route not confirmed'}).`,
                  )
                }
              >
                {candidate.title}
              </button>
            ))}
          </div>
          {response.applicationCaseSelection.hasMore ? (
            <p>More applications exist. Open the relevant application and start a new conversation if it is not listed.</p>
          ) : null}
        </section>
      ) : null}
      {isAssistant && message.text ? <ChatMessageActions content={message.text} createdAt={message.createdAt} /> : null}
      {isAssistant && response ? <EvidenceDisclosure response={response} /> : null}
      {isAssistant && proposal ? <WorkflowProposalReview proposal={proposal} variant="compact" /> : null}
    </article>
  )
})

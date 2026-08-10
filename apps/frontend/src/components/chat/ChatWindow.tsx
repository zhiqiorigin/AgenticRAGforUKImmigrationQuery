import { useCallback, useLayoutEffect, useMemo, useRef, type ReactNode } from 'react'
import { useVirtualizer } from '@tanstack/react-virtual'
import type { ChatImageAttachment, ConnectionStatus, Message } from '../../types/api'
import { ChatComposer } from './ChatComposer'
import { ChatMessage } from './ChatMessage'
import { useTranslation } from '../../i18n/useTranslation'
import { NetworkErrorToast } from '../feedback/NetworkErrorToast'

const VIRTUAL_MESSAGE_THRESHOLD = 40

function dayStamp(value?: string) {
  if (!value) return 0
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 0
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()
}

function dateDividerLabel(value: string | undefined, locale: string) {
  if (!value) return locale === 'zh-CN' ? '本次对话' : 'This conversation'
  const stamp = dayStamp(value)
  const today = dayStamp(new Date().toISOString())
  const day = 24 * 60 * 60 * 1000
  if (stamp === today) return locale === 'zh-CN' ? '今天' : 'Today'
  if (stamp === today - day) return locale === 'zh-CN' ? '昨天' : 'Yesterday'
  return new Intl.DateTimeFormat(locale, { month: 'short', day: 'numeric', year: 'numeric' })
    .format(new Date(value))
}

function MessageTimelineItem({
  message,
  previousMessage,
  locale,
  onSuggestedReply,
  retryQuestion,
  retryAttachments,
  onRetry,
  connectionStatus,
  reconnectAttempt,
  isLatest,
}: {
  message: Message
  previousMessage?: Message
  locale: string
  onSuggestedReply: (value: string) => void
  retryQuestion?: string
  retryAttachments?: ChatImageAttachment[]
  onRetry: (question: string, attachments: ChatImageAttachment[]) => void
  connectionStatus?: ConnectionStatus
  reconnectAttempt?: number
  isLatest: boolean
}) {
  const showDate = !previousMessage || dayStamp(previousMessage.createdAt) !== dayStamp(message.createdAt)
  return (
    <div className={`message-timeline-item${isLatest ? ' is-latest' : ''}`}>
      {showDate ? <div className="message-date-divider"><span>{dateDividerLabel(message.createdAt, locale)}</span></div> : null}
      <ChatMessage
        message={message}
        onSuggestedReply={onSuggestedReply}
        retryQuestion={retryQuestion}
        retryAttachments={retryAttachments}
        onRetry={onRetry}
        connectionStatus={connectionStatus}
        reconnectAttempt={reconnectAttempt}
      />
    </div>
  )
}

export function ChatWindow({
  messages,
  input,
  attachments,
  isStreaming,
  connectionStatus,
  reconnectAttempt,
  error,
  onInputChange,
  onAttachmentsChange,
  onSubmit,
  onStop,
  onErrorDismiss,
  emptyContent,
}: {
  messages: Message[]
  input: string
  attachments: ChatImageAttachment[]
  isStreaming: boolean
  connectionStatus?: ConnectionStatus
  reconnectAttempt?: number
  error: string | null
  onInputChange: (value: string) => void
  onAttachmentsChange: (attachments: ChatImageAttachment[]) => void
  onSubmit: () => void
  onStop: () => void
  onErrorDismiss: () => void
  emptyContent?: ReactNode
}) {
  const { t, locale } = useTranslation()
  const messageListRef = useRef<HTMLDivElement>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)
  const shouldFollowOutputRef = useRef(true)
  const previousMessageCountRef = useRef(0)
  const shouldVirtualize = messages.length > VIRTUAL_MESSAGE_THRESHOLD
  const retryTurns = useMemo(() => {
    let latestTurn: { question: string; attachments: ChatImageAttachment[] } | undefined
    return messages.map((message) => {
      if (message.role === 'user') {
        latestTurn = { question: message.text, attachments: message.attachments ?? [] }
        return undefined
      }
      return message.status === 'failed' ? latestTurn : undefined
    })
  }, [messages])
  const handleRetry = useCallback((question: string, retryImages: ChatImageAttachment[]) => {
    onInputChange(question)
    onAttachmentsChange(retryImages)
    window.requestAnimationFrame(() => composerRef.current?.focus())
  }, [onAttachmentsChange, onInputChange])
  const taskShortcuts = locale === 'zh-CN'
    ? [
        { label: '查询签证费用', prompt: '我想查询英国签证申请费用。' },
        { label: '检查所需材料', prompt: '请帮我检查申请英国签证需要准备哪些材料。' },
        { label: '判断是否符合条件', prompt: '请帮我判断我是否符合这个英国签证路线的条件。' },
      ]
    : [
        { label: 'Check visa fees', prompt: 'What are the fees for this UK visa application?' },
        { label: 'Check required documents', prompt: 'What documents do I need for this UK visa application?' },
        { label: 'Check eligibility', prompt: 'Can you help me check whether I am eligible for this UK visa route?' },
      ]
  const slashQuery = input.trimStart()
  const isSlashCommandOpen = slashQuery.startsWith('/') && !isStreaming
  const matchingShortcuts = taskShortcuts.filter((shortcut) =>
    shortcut.label.toLowerCase().includes(slashQuery.slice(1).toLowerCase()),
  )
  // TanStack Virtual returns callbacks that the React Compiler cannot safely
  // memoize — the compiler skips this component, which is the correct fallback.
  // eslint-disable-next-line react-hooks/incompatible-library
  const messageVirtualizer = useVirtualizer({
    count: messages.length,
    enabled: shouldVirtualize,
    estimateSize: (index) => messages[index]?.role === 'user' ? 92 : 240,
    getItemKey: (index) => messages[index]?.id ?? index,
    getScrollElement: () => messageListRef.current,
    overscan: 6,
  })

  useLayoutEffect(() => {
    if (messages.length !== previousMessageCountRef.current) {
      previousMessageCountRef.current = messages.length
      shouldFollowOutputRef.current = true
    }

    const messageList = messageListRef.current
    if (messageList && shouldFollowOutputRef.current) {
      messageList.scrollTop = messageList.scrollHeight
    }
  }, [isStreaming, messages])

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
        <div
          className={`message-list${shouldVirtualize ? ' virtualized' : ''}`}
          ref={messageListRef}
          onScroll={(event) => {
            const element = event.currentTarget
            const distanceFromBottom =
              element.scrollHeight - element.scrollTop - element.clientHeight
            shouldFollowOutputRef.current = distanceFromBottom <= 72
          }}
        >
          {shouldVirtualize ? (
            <div
              className="message-list-virtual-space"
              style={{ height: `${messageVirtualizer.getTotalSize()}px` }}
            >
              {messageVirtualizer.getVirtualItems().map((virtualRow) => {
                const message = messages[virtualRow.index]
                return (
                  <div
                    className="virtual-message-row"
                    data-index={virtualRow.index}
                    key={virtualRow.key}
                    ref={messageVirtualizer.measureElement}
                    style={{ transform: `translateY(${virtualRow.start}px)` }}
                  >
                    <MessageTimelineItem
                      message={message}
                      previousMessage={messages[virtualRow.index - 1]}
                      locale={locale}
                      onSuggestedReply={onInputChange}
                      retryQuestion={retryTurns[virtualRow.index]?.question}
                      retryAttachments={retryTurns[virtualRow.index]?.attachments}
                      onRetry={handleRetry}
                      connectionStatus={connectionStatus}
                      reconnectAttempt={reconnectAttempt}
                      isLatest={virtualRow.index === messages.length - 1}
                    />
                  </div>
                )
              })}
            </div>
          ) : messages.map((message, index) => (
            <MessageTimelineItem
              message={message}
              previousMessage={messages[index - 1]}
              locale={locale}
              onSuggestedReply={onInputChange}
              retryQuestion={retryTurns[index]?.question}
              retryAttachments={retryTurns[index]?.attachments}
              onRetry={handleRetry}
              connectionStatus={connectionStatus}
              reconnectAttempt={reconnectAttempt}
              isLatest={index === messages.length - 1}
              key={message.id}
            />
          ))}
        </div>
      )}

      {error ? <NetworkErrorToast message={error} onDismiss={onErrorDismiss} /> : null}
      {isSlashCommandOpen ? (
        <div className="chat-task-entry" aria-label={locale === 'zh-CN' ? '快捷任务' : 'Quick tasks'}>
          <span>{locale === 'zh-CN' ? '快捷开始' : 'Quick start'}</span>
          <div>
            {matchingShortcuts.map((shortcut) => (
              <button
                type="button"
                key={shortcut.label}
                onClick={() => {
                  onInputChange(shortcut.prompt)
                  window.requestAnimationFrame(() => composerRef.current?.focus())
                }}
              >
                {shortcut.label}
              </button>
            ))}
          </div>
        </div>
      ) : null}
      <ChatComposer
        ref={composerRef}
        value={input}
        attachments={attachments}
        isLoading={isStreaming}
        onChange={onInputChange}
        onAttachmentsChange={onAttachmentsChange}
        onSubmit={onSubmit}
        onStop={onStop}
      />
    </section>
  )
}

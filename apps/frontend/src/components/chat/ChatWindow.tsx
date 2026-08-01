import { useLayoutEffect, useMemo, useRef, type ReactNode } from 'react'
import { useVirtualizer } from '@tanstack/react-virtual'
import type { Message } from '../../types/api'
import { ChatComposer } from './ChatComposer'
import { ChatMessage } from './ChatMessage'
import { useTranslation } from '../../i18n/useTranslation'

const VIRTUAL_MESSAGE_THRESHOLD = 40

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
  const messageListRef = useRef<HTMLDivElement>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)
  const shouldFollowOutputRef = useRef(true)
  const previousMessageCountRef = useRef(0)
  const errorIsShownInMessage = Boolean(error && messages.some((message) => message.error === error))
  const shouldVirtualize = messages.length > VIRTUAL_MESSAGE_THRESHOLD
  const retryQuestions = useMemo(() => {
    let latestQuestion: string | undefined
    return messages.map((message) => {
      if (message.role === 'user') {
        latestQuestion = message.text
        return undefined
      }
      return message.status === 'failed' ? latestQuestion : undefined
    })
  }, [messages])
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
                    <ChatMessage
                      message={message}
                      onSuggestedReply={onInputChange}
                      retryQuestion={retryQuestions[virtualRow.index]}
                      onRetry={(question) => {
                        onInputChange(question)
                        window.requestAnimationFrame(() => composerRef.current?.focus())
                      }}
                    />
                  </div>
                )
              })}
            </div>
          ) : messages.map((message, index) => (
            <ChatMessage
              message={message}
              onSuggestedReply={onInputChange}
              retryQuestion={retryQuestions[index]}
              onRetry={(question) => {
                onInputChange(question)
                window.requestAnimationFrame(() => composerRef.current?.focus())
              }}
              key={message.id}
            />
          ))}
        </div>
      )}

      {error && !errorIsShownInMessage ? <div className="error-banner">{error}</div> : null}
      <ChatComposer
        ref={composerRef}
        value={input}
        isLoading={isStreaming}
        onChange={onInputChange}
        onSubmit={onSubmit}
        onStop={onStop}
      />
    </section>
  )
}

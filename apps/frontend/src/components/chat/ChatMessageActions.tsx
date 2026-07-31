import { useEffect, useRef, useState } from 'react'
import { useTranslation } from '../../i18n/useTranslation'

function formatMessageTime(value?: string) {
  if (!value) return null

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null

  const today = new Date()
  const isToday = date.getFullYear() === today.getFullYear()
    && date.getMonth() === today.getMonth()
    && date.getDate() === today.getDate()

  return {
    compact: new Intl.DateTimeFormat(undefined, isToday
      ? { hour: '2-digit', minute: '2-digit' }
      : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }).format(date),
    full: new Intl.DateTimeFormat(undefined, {
      dateStyle: 'long',
      timeStyle: 'medium',
    }).format(date),
  }
}

export function ChatMessageActions({ content, createdAt }: { content: string; createdAt?: string }) {
  const { t } = useTranslation()
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'failed'>('idle')
  const resetTimer = useRef<number | undefined>(undefined)
  const messageTime = formatMessageTime(createdAt)

  useEffect(() => () => {
    if (resetTimer.current !== undefined) {
      window.clearTimeout(resetTimer.current)
    }
  }, [])

  const copyAnswer = async () => {
    try {
      if (!navigator.clipboard) {
        throw new Error('Clipboard API is unavailable')
      }
      await navigator.clipboard.writeText(content)
      setCopyState('copied')
    } catch {
      setCopyState('failed')
    }

    if (resetTimer.current !== undefined) {
      window.clearTimeout(resetTimer.current)
    }
    resetTimer.current = window.setTimeout(() => setCopyState('idle'), 1800)
  }

  const label = copyState === 'copied'
    ? t('chat.copied')
    : copyState === 'failed'
      ? t('chat.copyFailed')
      : t('chat.copy')

  return (
    <div className="chat-message-actions">
      <button
        className="chat-copy-button"
        type="button"
        data-state={copyState}
        aria-label={label}
        title={label}
        onClick={() => void copyAnswer()}
      >
        {copyState === 'copied' ? (
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <path d="m5 12.5 4.2 4.2L19 7" />
          </svg>
        ) : (
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <rect x="8" y="8" width="11" height="11" rx="2" />
            <path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" />
          </svg>
        )}
        <span className="sr-only" aria-live="polite">{label}</span>
      </button>
      {messageTime ? (
        <time className="chat-message-time" dateTime={createdAt} title={messageTime.full}>
          {messageTime.compact}
        </time>
      ) : null}
    </div>
  )
}

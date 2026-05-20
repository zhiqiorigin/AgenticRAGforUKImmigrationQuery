import { useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { useTranslation } from '../../i18n/useTranslation'

export function ChatComposer({
  value,
  isLoading,
  onChange,
  onSubmit,
  onStop,
}: {
  value: string
  isLoading: boolean
  onChange: (value: string) => void
  onSubmit: () => void
  onStop: () => void
}) {
  const { t } = useTranslation()
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const [isExpanded, setIsExpanded] = useState(false)

  useLayoutEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) return

    textarea.style.height = '22px'
    const nextIsExpanded = Boolean(value) && textarea.scrollHeight > 48
    setIsExpanded(nextIsExpanded)
    textarea.style.height = nextIsExpanded ? `${Math.min(textarea.scrollHeight, 132)}px` : '22px'
  }, [value])

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    onSubmit()
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      onSubmit()
    }
  }

  return (
    <form className={`composer${isExpanded ? ' expanded' : ''}`} onSubmit={handleSubmit}>
      <button className="composer-tool add-tool" type="button" aria-label="Add context">
        <span aria-hidden="true" />
      </button>
      <label className="composer-input-wrap">
        <span className="sr-only">Visa question</span>
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={t('chat.placeholder')}
          rows={1}
        />
      </label>
      <div className="composer-actions">
        <button className="composer-mode-button" type="button" aria-label="Advanced mode">
          进阶
          <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none">
            <path d="m7 10 5 5 5-5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
        {isLoading ? (
          <button className="composer-submit" type="button" onClick={onStop}>
            {t('chat.stop')}
          </button>
        ) : (
          <button className="composer-submit" type="submit" disabled={!value.trim()} aria-label={t('chat.ask')}>
            <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none">
              <path d="m4 12.6 15.6-7.2-4.4 15.2-3.1-6.1L4 12.6Z" fill="currentColor" />
              <path d="m12.2 14.4 7.1-8.7" stroke="#fff" strokeWidth="1.5" strokeLinecap="round" />
            </svg>
          </button>
        )}
      </div>
    </form>
  )
}

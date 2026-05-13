import type { FormEvent, KeyboardEvent } from 'react'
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
    <form className="composer" onSubmit={handleSubmit}>
      <button className="composer-tool" type="button" aria-label="Add context">
        +
      </button>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={t('chat.placeholder')}
        rows={3}
      />
      <button className="composer-tool search-tool" type="button">
        Search policy
      </button>
      {isLoading ? (
        <button className="composer-submit" type="button" onClick={onStop}>
          {t('chat.stop')}
        </button>
      ) : (
        <button className="composer-submit" type="submit" disabled={!value.trim()} aria-label={t('chat.ask')}>
          {t('chat.ask')}
        </button>
      )}
    </form>
  )
}

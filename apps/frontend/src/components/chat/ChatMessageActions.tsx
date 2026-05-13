import { useTranslation } from '../../i18n/useTranslation'

export function ChatMessageActions({ content }: { content: string }) {
  const { t } = useTranslation()

  return (
    <div className="chat-message-actions">
      <button
        className="ghost-button"
        type="button"
        onClick={() => void navigator.clipboard?.writeText(content)}
      >
        {t('chat.copy')}
      </button>
    </div>
  )
}

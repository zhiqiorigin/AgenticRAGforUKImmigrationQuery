import { useMemo, useState } from 'react'
import type { Conversation } from '../../../store/useConversationStore'
import { useTranslation } from '../../../i18n/useTranslation'

function formatConversationTime(value: string, locale: 'en' | 'zh-CN') {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleDateString(locale === 'zh-CN' ? 'zh-CN' : 'en-GB', { month: 'short', day: 'numeric' })
}

export function RecentConversationsCard({
  conversations,
  activeConversationId,
  isCreatingConversation,
  isNewConversationDisabled,
  onCreateConversation,
  onOpenConversation,
  onCloseMobile,
}: {
  conversations: Conversation[]
  activeConversationId?: string
  isCreatingConversation: boolean
  isNewConversationDisabled: boolean
  onCreateConversation: () => void
  onOpenConversation: (id: string) => void
  onCloseMobile: () => void
}) {
  const { locale, t } = useTranslation()
  const [search, setSearch] = useState('')
  const recentConversations = useMemo(() => {
    const normalized = search.trim().toLowerCase()
    return conversations.filter((conversation) => !normalized || conversation.title.toLowerCase().includes(normalized)).slice(0, 20)
  }, [conversations, search])

  return (
    <section className="assistant-rail-card recent-card">
      <div className="rail-card-header">
        <div className="recent-panel-title" aria-label={t('conversations.recentAria')}>
          <span className="recent-panel-title-icon" aria-hidden="true" />
          <div>
            <h2>{t('conversations.recentTitle')}</h2>
            <p>{t('conversations.recentSubtitle')}</p>
          </div>
        </div>
        <div className="recent-header-actions">
          <strong>{recentConversations.length}</strong>
          <button
            className="recent-panel-mobile-close"
            type="button"
            aria-label={t('conversations.close')}
            onClick={onCloseMobile}
          >
            <span aria-hidden="true">×</span>
          </button>
        </div>
      </div>
      <label className="recent-search">
        <span className="sr-only">{t('conversations.search')}</span>
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={t('conversations.search')} />
      </label>
      <div className="recent-list">
        {recentConversations.length ? recentConversations.map((conversation) => {
          const messageCount = conversation.messageCount ?? conversation.messages.length
          return (
              <button
                type="button"
                data-active={conversation.id === activeConversationId}
                key={conversation.id}
                onClick={() => onOpenConversation(conversation.id)}
              >
                <span className="recent-icon" aria-hidden="true">
                  {conversation.title.slice(0, 1).toUpperCase()}
                </span>
                <span className="recent-copy">
                  <strong>{conversation.title}</strong>
                  {messageCount > 0 ? (
                    <em>
                      {messageCount} {messageCount === 1
                        ? t('conversations.messageSingular')
                        : t('conversations.messagePlural')}
                    </em>
                  ) : null}
                </span>
                <time>{formatConversationTime(conversation.updatedAt, locale)}</time>
              </button>
            )
        }) : <div className="recent-empty"><strong>{search ? t('conversations.noMatch') : t('conversations.noHistory')}</strong><p>{search ? t('conversations.trySearch') : t('conversations.startPrompt')}</p></div>}
      </div>
      <button
        className="new-chat-button"
        type="button"
        disabled={isNewConversationDisabled}
        title={isNewConversationDisabled && !isCreatingConversation ? t('conversations.alreadyEmpty') : undefined}
        onClick={onCreateConversation}
      >
        <span aria-hidden="true" />
        <strong>{isCreatingConversation ? t('conversations.creating') : t('conversations.new')}</strong>
      </button>
    </section>
  )
}

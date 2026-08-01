import { useMemo, useState } from 'react'
import type { Conversation } from '../../../store/useConversationStore'
import { useTranslation } from '../../../i18n/useTranslation'

function formatConversationTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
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
  const { locale } = useTranslation()
  const isChinese = locale === 'zh-CN'
  const [search, setSearch] = useState('')
  const recentConversations = useMemo(() => {
    const normalized = search.trim().toLowerCase()
    return conversations.filter((conversation) => !normalized || conversation.title.toLowerCase().includes(normalized)).slice(0, 20)
  }, [conversations, search])

  return (
    <section className="assistant-rail-card recent-card">
      <div className="rail-card-header">
        <div className="recent-panel-title" aria-label="最近对话">
          <span className="recent-panel-title-icon" aria-hidden="true" />
          <div>
            <h2>Recent</h2>
            <p>Conversations</p>
          </div>
        </div>
        <div className="recent-header-actions">
          <strong>{recentConversations.length}</strong>
          <button
            className="recent-panel-mobile-close"
            type="button"
            aria-label={isChinese ? '关闭最近对话' : 'Close recent conversations'}
            onClick={onCloseMobile}
          >
            <span aria-hidden="true">×</span>
          </button>
        </div>
      </div>
      <label className="recent-search">
        <span className="sr-only">Search conversations</span>
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search conversations" />
      </label>
      <div className="recent-list">
        {recentConversations.length ? recentConversations.map((conversation) => (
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
                  <em>{conversation.messages.length} messages</em>
                </span>
                <time>{formatConversationTime(conversation.updatedAt)}</time>
              </button>
            )) : <div className="recent-empty"><strong>{search ? 'No matching conversations' : 'No conversation history yet'}</strong><p>{search ? 'Try a different search term.' : 'Start a new conversation to see it here.'}</p></div>}
      </div>
      <button
        className="new-chat-button"
        type="button"
        disabled={isNewConversationDisabled}
        title={isNewConversationDisabled && !isCreatingConversation ? 'This conversation is already empty' : undefined}
        onClick={onCreateConversation}
      >
        <span aria-hidden="true" />
        <strong>{isCreatingConversation ? '创建中…' : '新建对话'}</strong>
      </button>
    </section>
  )
}

import type { Conversation } from '../../../store/useConversationStore'

const FALLBACK_CONVERSATIONS = [
  { title: 'Skilled Worker 签证评估', detail: '资格要求与担保路径', time: '10:31' },
  { title: '学生签证材料清单', detail: 'CAS、资金与翻译材料', time: '昨天' },
  { title: '配偶签证资格咨询', detail: '关系证明与收入门槛', time: '上周' },
  { title: '探索签证费用估算', detail: '申请费与 IHS 预算', time: '上周五' },
  { title: '创新者签证要求', detail: '背书与商业材料', time: '上周二' },
]

function formatConversationTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

export function RecentConversationsCard({
  conversations,
  activeConversationId,
  onCreateConversation,
  onOpenConversation,
}: {
  conversations: Conversation[]
  activeConversationId?: string
  onCreateConversation: () => void
  onOpenConversation: (id: string) => void
}) {
  const recentConversations = conversations.slice(0, 5)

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
          <strong>{recentConversations.length || FALLBACK_CONVERSATIONS.length}</strong>
        </div>
      </div>
      <div className="recent-list">
        {recentConversations.length
          ? recentConversations.map((conversation) => (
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
            ))
          : FALLBACK_CONVERSATIONS.map((conversation) => (
              <button type="button" key={conversation.title}>
                <span className="recent-icon" aria-hidden="true">
                  {conversation.title.slice(0, 1)}
                </span>
                <span className="recent-copy">
                  <strong>{conversation.title}</strong>
                  <em>{conversation.detail}</em>
                </span>
                <time>{conversation.time}</time>
              </button>
            ))}
      </div>
      <button className="new-chat-button" type="button" onClick={onCreateConversation}>
        <span aria-hidden="true" />
        <strong>新建对话</strong>
      </button>
    </section>
  )
}

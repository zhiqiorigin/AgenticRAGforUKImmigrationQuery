import type { Conversation } from '../../../store/useConversationStore'

const FALLBACK_CONVERSATIONS = [
  { title: 'Skilled Worker 签证评估', time: '10:31' },
  { title: '学生签证材料清单', time: '昨天' },
  { title: '配偶签证资格咨询', time: '上周' },
  { title: '探索签证费用估算', time: '上周五' },
  { title: '创新者签证要求', time: '上周二' },
]

function formatConversationTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

export function RecentConversationsCard({
  conversations,
  onCreateConversation,
  onOpenConversation,
}: {
  conversations: Conversation[]
  onCreateConversation: () => void
  onOpenConversation: (id: string) => void
}) {
  const recentConversations = conversations.slice(0, 5)

  return (
    <section className="assistant-rail-card recent-card">
      <div className="rail-card-header">
        <h2>最近对话</h2>
        <button type="button">查看全部</button>
      </div>
      <div className="recent-list">
        {recentConversations.length
          ? recentConversations.map((conversation) => (
              <button type="button" key={conversation.id} onClick={() => onOpenConversation(conversation.id)}>
                <span>{conversation.title}</span>
                <time>{formatConversationTime(conversation.updatedAt)}</time>
              </button>
            ))
          : FALLBACK_CONVERSATIONS.map((conversation) => (
              <button type="button" key={conversation.title}>
                <span>{conversation.title}</span>
                <time>{conversation.time}</time>
              </button>
            ))}
      </div>
      <button className="new-chat-button" type="button" onClick={onCreateConversation}>
        <span aria-hidden="true">+</span>
        新建对话
      </button>
    </section>
  )
}

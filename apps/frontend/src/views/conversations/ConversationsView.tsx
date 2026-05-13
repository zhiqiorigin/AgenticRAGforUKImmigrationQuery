import { Link } from 'react-router-dom'
import { useConversationStore } from '../../store/useConversationStore'

export function ConversationsView() {
  const conversations = useConversationStore((state) => state.conversations)
  const createConversation = useConversationStore((state) => state.createConversation)

  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Conversation memory</p>
          <h1>Chat history</h1>
          <p className="header-copy">Resume previous visa questions, preserve case context, and compare answer quality.</p>
        </div>
      </section>
      <section className="dashboard-card wide">
        <div className="section-heading">
          <h2>Conversations</h2>
          <button type="button" onClick={() => createConversation({ title: 'New visa conversation' })}>
            New conversation
          </button>
        </div>
        <div className="operations-table">
          {conversations.map((conversation) => (
            <div key={conversation.id}>
              <span>{conversation.mode}</span>
              <Link to={`/conversations/${conversation.id}`}>
                <strong>{conversation.title}</strong>
              </Link>
              <em>{conversation.messages.length} messages</em>
              <em>{new Date(conversation.updatedAt).toLocaleDateString()}</em>
            </div>
          ))}
          {!conversations.length ? <p className="muted">No conversations yet.</p> : null}
        </div>
      </section>
    </div>
  )
}

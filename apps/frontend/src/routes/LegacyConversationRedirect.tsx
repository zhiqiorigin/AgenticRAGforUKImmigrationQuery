import { Navigate, useParams } from 'react-router-dom'

export function LegacyConversationRedirect() {
  const { conversationId } = useParams()

  return <Navigate to={conversationId ? `/workspace/assistant/${conversationId}` : '/workspace/assistant'} replace />
}

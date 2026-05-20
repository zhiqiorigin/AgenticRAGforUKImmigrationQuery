import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { AssistantChatPane } from './components/AssistantChatPane'
import { RecentConversationsCard } from './components/RecentConversationsCard'
import { VisaStatusCard } from './components/VisaStatusCard'

export function AssistantView() {
  const [isSummaryOpen, setIsSummaryOpen] = useState(false)
  const { conversationId } = useParams()
  const navigate = useNavigate()
  const conversation = useConversationStore(selectCurrentConversation)
  const currentConversationId = useConversationStore((state) => state.currentConversationId)
  const setCurrentConversationId = useConversationStore((state) => state.setCurrentConversationId)
  const createConversation = useConversationStore((state) => state.createConversation)
  const conversations = useConversationStore((state) => state.conversations)
  const input = useChatStore((state) => state.input)
  const mode = useChatStore((state) => state.mode)
  const setInput = useChatStore((state) => state.setInput)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const error = useChatStore((state) => state.error)
  const submitQuestion = useChatStore((state) => state.submitQuestion)
  const stopStreaming = useChatStore((state) => state.stopStreaming)

  useEffect(() => {
    if (conversationId) {
      const exists = conversations.some((item) => item.id === conversationId)
      if (exists && currentConversationId !== conversationId) {
        setCurrentConversationId(conversationId)
      }
      return
    }

    if (!currentConversationId) {
      const next = createConversation()
      void navigate(`/workspace/conversations/${next.id}`, { replace: true })
    }
  }, [conversationId, conversations, createConversation, currentConversationId, navigate, setCurrentConversationId])

  return (
    <div className={`assistant-view grid h-full min-h-0 overflow-hidden pb-6${isSummaryOpen ? ' summary-open' : ''}`}>
      <button
        className="assistant-summary-toggle"
        type="button"
        aria-label="Open visa workspace summary"
        aria-expanded={isSummaryOpen}
        onClick={() => setIsSummaryOpen(true)}
      >
        <span aria-hidden="true">☰</span>
        状态
      </button>
      <button
        className="assistant-summary-overlay"
        type="button"
        aria-label="Close visa workspace summary"
        onClick={() => setIsSummaryOpen(false)}
      />
      <AssistantChatPane
        conversation={conversation}
        input={input}
        isStreaming={isStreaming}
        error={error}
        onInputChange={setInput}
        onStop={stopStreaming}
        onSubmit={(activeConversation) => {
          void submitQuestion({
            conversationId: activeConversation.id,
            question: input,
            context: activeConversation.context,
          })
        }}
      />
      <aside
        className="assistant-summary-rail grid min-h-0 min-w-0 grid-rows-[auto_minmax(0,1fr)] gap-[18px] overflow-hidden max-[980px]:grid-cols-2 max-[980px]:grid-rows-none max-[980px]:overflow-visible max-[820px]:grid-cols-1"
        aria-label="Visa workspace summary"
      >
        <VisaStatusCard />
        <RecentConversationsCard
          conversations={conversations}
          onCreateConversation={() => {
            const next = createConversation({ title: 'New visa conversation', mode })
            setIsSummaryOpen(false)
            void navigate(`/workspace/conversations/${next.id}`)
          }}
          onOpenConversation={(id) => {
            setCurrentConversationId(id)
            setIsSummaryOpen(false)
            void navigate(`/workspace/conversations/${id}`)
          }}
        />
      </aside>
    </div>
  )
}

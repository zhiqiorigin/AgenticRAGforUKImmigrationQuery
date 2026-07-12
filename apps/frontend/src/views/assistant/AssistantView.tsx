import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { createConversation as createBffConversation, getConversation, getConversationMessages, listConversations } from '../../api'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { AssistantChatPane } from './components/AssistantChatPane'
import { RecentConversationsCard } from './components/RecentConversationsCard'

export function AssistantView() {
  const [isSummaryOpen, setIsSummaryOpen] = useState(false)
  const [isRecentPanelCollapsed, setIsRecentPanelCollapsed] = useState(false)
  const loadedConversationId = useRef<string | null>(null)
  const { conversationId } = useParams()
  const navigate = useNavigate()
  const conversation = useConversationStore(selectCurrentConversation)
  const currentConversationId = useConversationStore((state) => state.currentConversationId)
  const setCurrentConversationId = useConversationStore((state) => state.setCurrentConversationId)
  const createConversation = useConversationStore((state) => state.createConversation)
  const hydrateConversation = useConversationStore((state) => state.hydrateConversation)
  const hydrateConversationSummaries = useConversationStore((state) => state.hydrateConversationSummaries)
  const conversations = useConversationStore((state) => state.conversations)
  const input = useChatStore((state) => state.input)
  const mode = useChatStore((state) => state.mode)
  const setInput = useChatStore((state) => state.setInput)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const error = useChatStore((state) => state.error)
  const submitQuestion = useChatStore((state) => state.submitQuestion)
  const stopStreaming = useChatStore((state) => state.stopStreaming)

  const handleCreateConversation = () => {
    setIsSummaryOpen(false)
    void createBffConversation({ title: 'New visa conversation', mode })
      .then((serverConversation) => {
        hydrateConversation(serverConversation)
        void navigate(`/workspace/assistant/${serverConversation.id}`)
      })
      .catch(() => {
        const next = createConversation({ title: 'New visa conversation', mode })
        void navigate(`/workspace/assistant/${next.id}`)
      })
  }

  useEffect(() => {
    const controller = new AbortController()

    void listConversations({ status: 'active', limit: 20, offset: 0, signal: controller.signal })
      .then((response) => hydrateConversationSummaries(response.items))
      .catch(() => undefined)

    return () => controller.abort()
  }, [hydrateConversationSummaries])

  useEffect(() => {
    const controller = new AbortController()

    if (conversationId) {
      const exists = conversations.some((item) => item.id === conversationId)
      if (exists && currentConversationId !== conversationId) {
        setCurrentConversationId(conversationId)
      }

      if (loadedConversationId.current === conversationId) {
        return () => controller.abort()
      }
      loadedConversationId.current = conversationId

      void Promise.all([
        getConversation(conversationId, controller.signal),
        getConversationMessages(conversationId, controller.signal),
      ])
        .then(([serverConversation, messages]) => {
          hydrateConversation(serverConversation, messages)
        })
        .catch(() => {
          if (!exists) {
            void navigate('/workspace/assistant', { replace: true })
          }
        })

      return () => controller.abort()
    }

    if (!currentConversationId) {
      void createBffConversation()
        .then((serverConversation) => {
          hydrateConversation(serverConversation)
          void navigate(`/workspace/assistant/${serverConversation.id}`, { replace: true })
        })
        .catch(() => {
          const next = createConversation()
          void navigate(`/workspace/assistant/${next.id}`, { replace: true })
        })
    }

    return () => controller.abort()
  }, [
    conversationId,
    conversations,
    createConversation,
    currentConversationId,
    hydrateConversation,
    navigate,
    setCurrentConversationId,
  ])

  return (
    <div
      className={`assistant-view grid h-full min-h-0 overflow-hidden pb-6${isSummaryOpen ? ' summary-open' : ''}${
        isRecentPanelCollapsed ? ' recent-collapsed' : ''
      }`}
    >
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
        isRecentPanelCollapsed={isRecentPanelCollapsed}
        onToggleRecentPanel={() => setIsRecentPanelCollapsed((value) => !value)}
        onSubmit={(activeConversation) => {
          void submitQuestion({
            conversationId: activeConversation.id,
            question: input,
            context: activeConversation.context,
          })
        }}
      />
      <aside
        className="assistant-summary-rail grid min-h-0 min-w-0 grid-rows-[minmax(0,1fr)] gap-[18px] overflow-hidden max-[980px]:grid-cols-1 max-[980px]:grid-rows-none max-[980px]:overflow-visible"
        aria-label="Visa workspace summary"
        aria-hidden={isRecentPanelCollapsed}
      >
        <RecentConversationsCard
          conversations={conversations}
          activeConversationId={conversation?.id}
          onCreateConversation={handleCreateConversation}
          onOpenConversation={(id) => {
            setCurrentConversationId(id)
            setIsSummaryOpen(false)
            void navigate(`/workspace/assistant/${id}`)
          }}
        />
      </aside>
    </div>
  )
}

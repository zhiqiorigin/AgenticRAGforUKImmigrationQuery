import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { createConversation as createBffConversation, getConversation, getConversationMessages, listConversations, type ApiError } from '../../api'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { AssistantChatPane } from './components/AssistantChatPane'
import { RecentConversationsCard } from './components/RecentConversationsCard'
import { useApplicationStore } from '../../store/useApplicationStore'
import { useTranslation } from '../../i18n/useTranslation'

export function AssistantView() {
  const { locale } = useTranslation()
  const [isSummaryOpen, setIsSummaryOpen] = useState(false)
  const [isRecentPanelCollapsed, setIsRecentPanelCollapsed] = useState(false)
  const [isCreatingConversation, setIsCreatingConversation] = useState(false)
  const [loadedConversationCaseKey, setLoadedConversationCaseKey] = useState<string | null>(null)
  const [conversationListAttempt, setConversationListAttempt] = useState(0)
  const [conversationError, setConversationError] = useState<string | null>(null)
  const creationInFlightRef = useRef(false)
  const loadedConversationId = useRef<string | null>(null)
  const { conversationId } = useParams()
  const navigate = useNavigate()
  const conversation = useConversationStore(selectCurrentConversation)
  const currentConversationId = useConversationStore((state) => state.currentConversationId)
  const setCurrentConversationId = useConversationStore((state) => state.setCurrentConversationId)
  const hydrateConversation = useConversationStore((state) => state.hydrateConversation)
  const hydrateConversationSummaries = useConversationStore((state) => state.hydrateConversationSummaries)
  const conversations = useConversationStore((state) => state.conversations)
  const application = useApplicationStore((state) => state.application)
  const applicationSyncStatus = useApplicationStore((state) => state.syncStatus)
  const input = useChatStore((state) => state.input)
  const mode = useChatStore((state) => state.mode)
  const setInput = useChatStore((state) => state.setInput)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const error = useChatStore((state) => state.error)
  const submitQuestion = useChatStore((state) => state.submitQuestion)
  const stopStreaming = useChatStore((state) => state.stopStreaming)
  const isCaseContextReady = applicationSyncStatus === 'synced'
  const conversationCaseKey = application?.id ?? 'unbound'
  const hasLoadedConversationList = loadedConversationCaseKey === conversationCaseKey
  const isNewConversationDisabled = !isCaseContextReady || !hasLoadedConversationList || isCreatingConversation || Boolean(conversation && conversation.messages.length === 0)
  const isChinese = locale === 'zh-CN'

  const handleCreateConversation = () => {
    setIsSummaryOpen(false)

    if (creationInFlightRef.current || !isCaseContextReady || !hasLoadedConversationList) return

    if (conversation?.messages.length === 0) {
      void navigate(`/workspace/assistant/${conversation.id}`)
      return
    }

    creationInFlightRef.current = true
    setIsCreatingConversation(true)
    setConversationError(null)
    void createBffConversation({ title: 'New visa conversation', mode, caseId: application?.id })
      .then((serverConversation) => {
        hydrateConversation(serverConversation)
        void navigate(`/workspace/assistant/${serverConversation.id}`)
      })
      .catch((cause) => setConversationError((cause as { message?: string })?.message ?? 'The conversation could not be created.'))
      .finally(() => {
        creationInFlightRef.current = false
        setIsCreatingConversation(false)
      })
  }

  useEffect(() => {
    const controller = new AbortController()

    if (!isCaseContextReady) return () => controller.abort()

    void listConversations({ status: 'active', limit: 20, offset: 0, signal: controller.signal })
      .then((response) => {
        hydrateConversationSummaries(response.items.filter((item) => (item.caseId ?? undefined) === application?.id))
        setLoadedConversationCaseKey(conversationCaseKey)
        setConversationError(null)
      })
      .catch((cause) => {
        if ((cause as ApiError)?.code === 'ERR_CANCELED') return
        setConversationError((cause as ApiError)?.message ?? 'Conversation history could not be loaded.')
      })

    return () => controller.abort()
  }, [application?.id, conversationCaseKey, conversationListAttempt, hydrateConversationSummaries, isCaseContextReady])

  useEffect(() => {
    const controller = new AbortController()

    if (!isCaseContextReady || !hasLoadedConversationList) return () => controller.abort()

    if (conversationId) {
      const exists = conversations.some((item) => item.id === conversationId && (item.caseId ?? undefined) === application?.id)
      if (exists && currentConversationId !== conversationId) {
        setCurrentConversationId(conversationId)
      }

      const loadKey = `${application?.id ?? 'unbound'}:${conversationId}`
      if (loadedConversationId.current === loadKey) {
        return () => controller.abort()
      }
      loadedConversationId.current = loadKey

      void Promise.all([
        getConversation(conversationId, controller.signal),
        getConversationMessages(conversationId, controller.signal),
      ])
        .then(([serverConversation, messages]) => {
          if ((serverConversation.caseId ?? undefined) !== application?.id) {
            void navigate('/workspace/assistant', { replace: true })
            return
          }
          hydrateConversation(serverConversation, messages)
        })
        .catch(() => {
          if (!exists) {
            void navigate('/workspace/assistant', { replace: true })
          }
        })

      return () => controller.abort()
    }

    if (!currentConversationId && !creationInFlightRef.current) {
      creationInFlightRef.current = true
      void Promise.resolve()
        .then(() => {
          setIsCreatingConversation(true)
          setConversationError(null)
          return createBffConversation({ caseId: application?.id })
        })
        .then((serverConversation) => {
          hydrateConversation(serverConversation)
          void navigate(`/workspace/assistant/${serverConversation.id}`, { replace: true })
        })
        .catch((cause) => setConversationError((cause as { message?: string })?.message ?? 'The conversation could not be created.'))
        .finally(() => {
          creationInFlightRef.current = false
          setIsCreatingConversation(false)
        })
    }

    return () => controller.abort()
  }, [
    conversationId,
    conversations,
    currentConversationId,
    hydrateConversation,
    application?.id,
    hasLoadedConversationList,
    isCaseContextReady,
    navigate,
    setCurrentConversationId,
  ])

  return (
    <div
      className={`assistant-view grid h-full min-h-0 overflow-hidden pb-6${isSummaryOpen ? ' summary-open' : ''}${
        isRecentPanelCollapsed ? ' recent-collapsed' : ''
      }`}
    >
      <header className="workspace-page-header assistant-workspace-header">
        <div>
          <h1>{isChinese ? '政策助手' : 'Policy assistant'}</h1>
          <p className="assistant-header-copy">{isChinese ? '回答会尽量引用 GOV.UK；信息不足时会先向你提问。' : 'Answers cite GOV.UK where possible and ask for missing facts before you act.'}</p>
          {conversationError ? <p className="assistant-header-error" role="alert"><span>{conversationError}</span>{!hasLoadedConversationList ? <button type="button" onClick={() => setConversationListAttempt((value) => value + 1)}>Retry</button> : null}</p> : null}
        </div>
        <div className="page-header-actions">
          <button
            type="button"
            className="secondary-action recent-panel-toggle-button"
            aria-expanded={!isRecentPanelCollapsed}
            onClick={() => setIsRecentPanelCollapsed((value) => !value)}
          >
            <span className="recent-panel-toggle-icon" aria-hidden="true" />
            {isRecentPanelCollapsed
              ? (isChinese ? '显示对话' : 'Show conversations')
              : (isChinese ? '收起对话' : 'Hide conversations')}
          </button>
          {application ? <button type="button" className="secondary-action" onClick={() => void navigate('/workspace/application')}>{isChinese ? '查看我的申请' : 'View my application'}</button> : null}
        </div>
      </header>
      <button
        className="assistant-summary-toggle"
        type="button"
        aria-label={isChinese ? '打开最近对话' : 'Open recent conversations'}
        aria-expanded={isSummaryOpen}
        onClick={() => setIsSummaryOpen(true)}
      >
        <span aria-hidden="true">☰</span>
        {isChinese ? '对话' : 'Conversations'}
      </button>
      <button
        className="assistant-summary-overlay"
        type="button"
        aria-label={isChinese ? '关闭最近对话' : 'Close recent conversations'}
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
            caseId: application?.id,
            question: input,
            context: activeConversation.context,
          })
        }}
      />
      <aside
        className="assistant-summary-rail grid min-h-0 min-w-0 grid-rows-[minmax(0,1fr)] gap-[18px] overflow-hidden max-[980px]:grid-cols-1 max-[980px]:grid-rows-none max-[980px]:overflow-visible"
        aria-label={isChinese ? '最近对话' : 'Recent conversations'}
      >
        <RecentConversationsCard
          conversations={conversations}
          activeConversationId={conversation?.id}
          isCreatingConversation={isCreatingConversation}
          isNewConversationDisabled={isNewConversationDisabled}
          onCreateConversation={handleCreateConversation}
          onCloseMobile={() => setIsSummaryOpen(false)}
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

import { useEffect, useRef, useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router-dom'
import {
  createConversation as createBffConversation,
  deleteConversation as deleteBffConversation,
  reorderConversations as reorderBffConversations,
  updateConversation as updateBffConversation,
  type ApiError,
} from '../../api'
import {
  cacheConversation,
  fetchConversation,
  fetchConversationList,
  fetchConversationMessages,
  invalidateConversationLists,
  removeConversationFromCache,
} from '../../api/applicationQueries'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { AssistantChatPane } from './components/AssistantChatPane'
import { RecentConversationsCard } from './components/RecentConversationsCard'
import { useApplicationStore } from '../../store/useApplicationStore'
import { useTranslation } from '../../i18n/useTranslation'
import type { WorkspaceOutletContext } from '../../layouts/WorkspaceLayout'
import { NetworkErrorToast } from '../../components/feedback/NetworkErrorToast'

const CONVERSATION_CACHE_TTL_MS = 2 * 60 * 1000

export function AssistantView() {
  const { locale } = useTranslation()
  const {
    isConversationDrawerOpen,
    openConversationDrawer,
    closeConversationDrawer,
  } = useOutletContext<WorkspaceOutletContext>()
  const { conversationId } = useParams()
  const [isRecentPanelCollapsed, setIsRecentPanelCollapsed] = useState(false)
  const [isCreatingConversation, setIsCreatingConversation] = useState(false)
  const [deletingConversationId, setDeletingConversationId] = useState<string | null>(null)
  const [renamingConversationId, setRenamingConversationId] = useState<string | null>(null)
  const [isReorderingConversations, setIsReorderingConversations] = useState(false)
  const [loadedConversationCaseKey, setLoadedConversationCaseKey] = useState<string | null>(null)
  const [conversationListAttempt, setConversationListAttempt] = useState(0)
  const [conversationError, setConversationError] = useState<string | null>(null)
  const [loadingConversationId, setLoadingConversationId] = useState<string | null>(() => conversationId ?? null)
  const creationInFlightRef = useRef(false)
  const navigate = useNavigate()
  const conversation = useConversationStore(selectCurrentConversation)
  const currentConversationId = useConversationStore((state) => state.currentConversationId)
  const setCurrentConversationId = useConversationStore((state) => state.setCurrentConversationId)
  const hydrateConversation = useConversationStore((state) => state.hydrateConversation)
  const hydrateConversationSummaries = useConversationStore((state) => state.hydrateConversationSummaries)
  const removeConversation = useConversationStore((state) => state.removeConversation)
  const renameLocalConversation = useConversationStore((state) => state.renameConversation)
  const reorderLocalConversations = useConversationStore((state) => state.reorderConversations)
  const conversations = useConversationStore((state) => state.conversations)
  const application = useApplicationStore((state) => state.application)
  const applicationSyncStatus = useApplicationStore((state) => state.syncStatus)
  const applicationSyncError = useApplicationStore((state) => state.syncError)
  const switchApplication = useApplicationStore((state) => state.switchApplication)
  const input = useChatStore((state) => state.input)
  const attachments = useChatStore((state) => state.attachments)
  const mode = useChatStore((state) => state.mode)
  const setInput = useChatStore((state) => state.setInput)
  const setAttachments = useChatStore((state) => state.setAttachments)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const streamingConversationId = useChatStore((state) => state.streamingConversationId)
  const error = useChatStore((state) => state.error)
	const connectionStatus = useChatStore((state) => state.connectionStatus)
	const reconnectAttempt = useChatStore((state) => state.reconnectAttempt)
  const clearError = useChatStore((state) => state.clearError)
  const submitQuestion = useChatStore((state) => state.submitQuestion)
  const stopStreaming = useChatStore((state) => state.stopStreaming)
  const isCaseContextReady = applicationSyncStatus === 'synced'
  const conversationCaseKey = application?.id ?? 'unbound'
  const hasLoadedConversationList = loadedConversationCaseKey === conversationCaseKey
  const isNewConversationDisabled = !isCaseContextReady || !hasLoadedConversationList || isCreatingConversation || Boolean(conversation && (conversation.messages?.length ?? 0) === 0)
  const isChinese = locale === 'zh-CN'
  const conversationTitle = conversation?.title?.trim() || (isChinese ? '新对话' : 'New conversation')

  const handleCreateConversation = () => {
    closeConversationDrawer()

    if (creationInFlightRef.current || !isCaseContextReady || !hasLoadedConversationList) return

    if ((conversation?.messages?.length ?? 0) === 0 && conversation) {
      void navigate(`/workspace/assistant/${conversation.id}`)
      return
    }

    creationInFlightRef.current = true
    setIsCreatingConversation(true)
    setConversationError(null)
    void createBffConversation({ title: 'New visa conversation', mode, caseId: application?.id })
      .then((serverConversation) => {
        cacheConversation(serverConversation)
        hydrateConversation(serverConversation)
        void navigate(`/workspace/assistant/${serverConversation.id}`)
      })
      .catch((cause) => setConversationError((cause as { message?: string })?.message ?? 'The conversation could not be created.'))
      .finally(() => {
        creationInFlightRef.current = false
        setIsCreatingConversation(false)
      })
  }

  const handleDeleteConversation = async (id: string) => {
    if (deletingConversationId || (isStreaming && id === currentConversationId)) return
    setDeletingConversationId(id)
    setConversationError(null)
    try {
      await deleteBffConversation(id)
      removeConversationFromCache(id)
      const wasCurrent = id === currentConversationId || id === conversationId
      removeConversation(id)
      if (wasCurrent) {
        const next = useConversationStore.getState().conversations[0]
        setCurrentConversationId(next?.id)
        await navigate(
          next ? `/workspace/assistant/${next.id}` : '/workspace/assistant',
          { replace: true },
        )
      }
    } catch (cause) {
      setConversationError(
        (cause as ApiError)?.message ?? 'The conversation could not be deleted.',
      )
    } finally {
      setDeletingConversationId(null)
    }
  }

  const handleRenameConversation = async (id: string, title: string) => {
    const normalizedTitle = title.trim()
    if (!normalizedTitle || renamingConversationId) return
    setRenamingConversationId(id)
    setConversationError(null)
    try {
      const updated = await updateBffConversation(id, { title: normalizedTitle })
      cacheConversation(updated)
      renameLocalConversation(id, updated.title)
    } catch (cause) {
      setConversationError(
        (cause as ApiError)?.message ?? 'The conversation could not be renamed.',
      )
      throw cause
    } finally {
      setRenamingConversationId(null)
    }
  }

  const handleReorderConversations = async (orderedIds: string[]) => {
    if (isReorderingConversations) return
    const previousIds = useConversationStore
      .getState()
      .conversations.map((item) => item.id)
    reorderLocalConversations(orderedIds)
    setIsReorderingConversations(true)
    setConversationError(null)
    try {
      await reorderBffConversations(orderedIds)
      invalidateConversationLists()
    } catch (cause) {
      reorderLocalConversations(previousIds)
      setConversationError(
        (cause as ApiError)?.message ?? 'The conversation order could not be saved.',
      )
    } finally {
      setIsReorderingConversations(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()

    if (!isCaseContextReady) return () => controller.abort()

    void fetchConversationList({ status: 'active', limit: 20, offset: 0 })
      .then((response) => {
        hydrateConversationSummaries(response.items)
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
      const target = useConversationStore.getState().conversations.find((item) => item.id === conversationId)
      const exists = Boolean(target)
      const hasHydratedMessages = target?.messagesHydratedAt !== undefined
      const hasFreshMessages = hasHydratedMessages
        && Date.now() - target.messagesHydratedAt! < CONVERSATION_CACHE_TTL_MS

      if (exists && currentConversationId !== conversationId) {
        setCurrentConversationId(conversationId)
      }

      if (hasFreshMessages) {
        setLoadingConversationId((current) => current === conversationId ? null : current)
        return () => controller.abort()
      }

      setLoadingConversationId(hasHydratedMessages ? null : conversationId)
      void Promise.all([
        fetchConversation(conversationId),
        fetchConversationMessages(conversationId),
      ])
        .then(([serverConversation, messages]) => {
          if (controller.signal.aborted) return
          if (serverConversation.caseId && serverConversation.caseId !== application?.id) {
            void switchApplication(serverConversation.caseId)
            return
          }
          hydrateConversation(serverConversation, messages)
          setLoadingConversationId((current) => current === conversationId ? null : current)
        })
        .catch((cause) => {
          if ((cause as ApiError)?.code === 'ERR_CANCELED') return
          setLoadingConversationId((current) => current === conversationId ? null : current)
          setConversationError((cause as ApiError)?.message ?? 'The conversation could not be loaded.')
          if (!exists) {
            void navigate('/workspace/assistant', { replace: true })
          }
        })

      return () => controller.abort()
    }

    if (currentConversationId) {
      void navigate(`/workspace/assistant/${currentConversationId}`, { replace: true })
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
          cacheConversation(serverConversation)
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
    currentConversationId,
    hydrateConversation,
    application?.id,
    hasLoadedConversationList,
    isCaseContextReady,
    navigate,
    setCurrentConversationId,
    switchApplication,
  ])

  return (
    <div
      className={`assistant-view grid h-full min-h-0 overflow-hidden pb-6${isConversationDrawerOpen ? ' summary-open' : ''}${
        isRecentPanelCollapsed ? ' recent-collapsed' : ''
      }`}
    >
      <header className="workspace-page-header assistant-workspace-header">
        <div className="assistant-conversation-title" aria-live="polite">
          <span className="assistant-conversation-title-icon" aria-hidden="true" />
          <h1 title={conversationTitle}>{conversationTitle}</h1>
        </div>
        <div className="page-header-actions">
          <button
            type="button"
            className="secondary-action assistant-summary-header-toggle"
            aria-label={isChinese ? '打开最近对话' : 'Open recent conversations'}
            aria-expanded={isConversationDrawerOpen}
            onClick={openConversationDrawer}
          >
            <span className="recent-panel-toggle-icon" aria-hidden="true" />
            {isChinese ? '对话' : 'Conversations'}
          </button>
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
        </div>
      </header>
      {conversationError && !applicationSyncError ? (
        <NetworkErrorToast
          message={conversationError}
          isRetrying={!hasLoadedConversationList && isCreatingConversation}
          onRetry={!hasLoadedConversationList
            ? () => setConversationListAttempt((value) => value + 1)
            : undefined}
          onDismiss={() => setConversationError(null)}
        />
      ) : null}
      <button
        className="assistant-summary-overlay"
        type="button"
        aria-label={isChinese ? '关闭最近对话' : 'Close recent conversations'}
        onClick={closeConversationDrawer}
      />
      <AssistantChatPane
        conversation={conversation}
        isConversationLoading={Boolean(
          conversationId
          && (loadingConversationId === conversationId || currentConversationId !== conversationId),
        )}
        input={input}
        attachments={attachments}
        isStreaming={isStreaming}
        connectionStatus={connectionStatus}
        reconnectAttempt={reconnectAttempt}
        error={applicationSyncError || conversationError ? null : error}
        onInputChange={setInput}
        onAttachmentsChange={setAttachments}
        onStop={stopStreaming}
        onErrorDismiss={clearError}
        onSubmit={(activeConversation) => {
          void submitQuestion({
            conversationId: activeConversation.id,
            caseId: application?.id,
            question: input,
            attachments,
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
          activeConversationId={conversationId ?? conversation?.id}
          isCreatingConversation={isCreatingConversation}
          isNewConversationDisabled={isNewConversationDisabled}
          deletingConversationId={deletingConversationId}
          renamingConversationId={renamingConversationId}
          isReordering={isReorderingConversations}
          lockedConversationId={isStreaming ? streamingConversationId : undefined}
          onCreateConversation={handleCreateConversation}
          onDeleteConversation={handleDeleteConversation}
          onRenameConversation={handleRenameConversation}
          onReorderConversations={handleReorderConversations}
          onCloseMobile={closeConversationDrawer}
          onOpenConversation={(id) => {
            if (id === conversationId) {
              closeConversationDrawer()
              return
            }

            const target = conversations.find((item) => item.id === id)
            const hasHydratedMessages = target?.messagesHydratedAt !== undefined
            setLoadingConversationId(hasHydratedMessages ? null : id)
            closeConversationDrawer()

            if (!target?.caseId || target.caseId === application?.id) {
              setCurrentConversationId(id)
              void navigate(`/workspace/assistant/${id}`)
              return
            }

            void switchApplication(target.caseId)
              .then(() => {
                setCurrentConversationId(id)
                return navigate(`/workspace/assistant/${id}`)
              })
              .catch((cause) => {
                setLoadingConversationId(null)
                setConversationError((cause as { message?: string })?.message ?? 'The conversation could not be opened.')
              })
          }}
        />
      </aside>
    </div>
  )
}

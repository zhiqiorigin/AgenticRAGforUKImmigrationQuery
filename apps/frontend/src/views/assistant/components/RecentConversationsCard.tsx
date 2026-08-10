import { useEffect, useMemo, useState, type DragEvent, type FormEvent, type MouseEvent } from 'react'
import { createPortal } from 'react-dom'
import type { Conversation } from '../../../store/useConversationStore'
import { useTranslation } from '../../../i18n/useTranslation'

export function RecentConversationsCard({
  conversations,
  activeConversationId,
  isCreatingConversation,
  isNewConversationDisabled,
  deletingConversationId,
  renamingConversationId,
  isReordering,
  lockedConversationId,
  onCreateConversation,
  onOpenConversation,
  onDeleteConversation,
  onRenameConversation,
  onReorderConversations,
  onCloseMobile,
}: {
  conversations: Conversation[]
  activeConversationId?: string
  isCreatingConversation: boolean
  isNewConversationDisabled: boolean
  deletingConversationId?: string | null
  renamingConversationId?: string | null
  isReordering: boolean
  lockedConversationId?: string
  onCreateConversation: () => void
  onOpenConversation: (id: string) => void
  onDeleteConversation: (id: string) => Promise<void>
  onRenameConversation: (id: string, title: string) => Promise<void>
  onReorderConversations: (orderedIds: string[]) => Promise<void>
  onCloseMobile: () => void
}) {
  const { t } = useTranslation()
  const [search, setSearch] = useState('')
  const [draggingId, setDraggingId] = useState<string | null>(null)
  const [dropTargetId, setDropTargetId] = useState<string | null>(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null)
  const [menuConversationId, setMenuConversationId] = useState<string | null>(null)
  const [menuPosition, setMenuPosition] = useState<{ left: number; top: number } | null>(null)
  const [editingConversationId, setEditingConversationId] = useState<string | null>(null)
  const [renameDraft, setRenameDraft] = useState('')
  const recentConversations = useMemo(() => {
    const normalized = search.trim().toLowerCase()
    return conversations.filter((conversation) => !normalized || conversation.title.toLowerCase().includes(normalized)).slice(0, 20)
  }, [conversations, search])
  const canReorder = !search.trim() && !isReordering
  const menuConversation = conversations.find((conversation) => conversation.id === menuConversationId)

  useEffect(() => {
    if (!menuConversationId) return
    const closeMenu = () => {
      setMenuConversationId(null)
      setMenuPosition(null)
    }
    const closeOnPointerDown = (event: PointerEvent) => {
      const menuRoot = event.target instanceof Element
        ? event.target.closest('[data-conversation-menu-root]')
        : null
      if (menuRoot?.getAttribute('data-conversation-menu-root') === menuConversationId) return
      closeMenu()
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') closeMenu()
    }
    document.addEventListener('pointerdown', closeOnPointerDown)
    document.addEventListener('keydown', closeOnEscape)
    document.addEventListener('scroll', closeMenu, true)
    window.addEventListener('resize', closeMenu)
    return () => {
      document.removeEventListener('pointerdown', closeOnPointerDown)
      document.removeEventListener('keydown', closeOnEscape)
      document.removeEventListener('scroll', closeMenu, true)
      window.removeEventListener('resize', closeMenu)
    }
  }, [menuConversationId])

  const startRename = (conversation: Conversation) => {
    setMenuConversationId(null)
    setMenuPosition(null)
    setConfirmDeleteId(null)
    setRenameDraft(conversation.title)
    setEditingConversationId(conversation.id)
  }

  const submitRename = async (event: FormEvent<HTMLFormElement>, id: string) => {
    event.preventDefault()
    const normalizedTitle = renameDraft.trim()
    if (!normalizedTitle) return
    try {
      await onRenameConversation(id, normalizedTitle)
      setEditingConversationId(null)
    } catch {
      // The parent surfaces the request error while this input stays editable.
    }
  }

  const toggleConversationMenu = (event: MouseEvent<HTMLButtonElement>, conversationId: string) => {
    if (menuConversationId === conversationId) {
      setMenuConversationId(null)
      setMenuPosition(null)
      return
    }
    const triggerRect = event.currentTarget.getBoundingClientRect()
    const menuWidth = 126
    setMenuPosition({
      left: Math.max(8, triggerRect.left - menuWidth - 6),
      top: Math.max(50, Math.min(window.innerHeight - 50, triggerRect.top + triggerRect.height / 2)),
    })
    setMenuConversationId(conversationId)
  }

  const dropConversation = (targetId: string) => {
    if (!draggingId || draggingId === targetId) return
    const orderedIds = conversations.map((conversation) => conversation.id)
    const fromIndex = orderedIds.indexOf(draggingId)
    const targetIndex = orderedIds.indexOf(targetId)
    if (fromIndex < 0 || targetIndex < 0) return
    orderedIds.splice(fromIndex, 1)
    orderedIds.splice(targetIndex, 0, draggingId)
    void onReorderConversations(orderedIds)
  }

  const handleDragStart = (event: DragEvent<HTMLElement>, id: string) => {
    if (!canReorder || id === lockedConversationId) {
      event.preventDefault()
      return
    }
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', id)
    setDraggingId(id)
  }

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
          const isLocked = conversation.id === lockedConversationId
          const isDeleting = conversation.id === deletingConversationId
          const isConfirmingDelete = conversation.id === confirmDeleteId
          const isRenaming = conversation.id === renamingConversationId
          const isEditing = conversation.id === editingConversationId
          const isMenuOpen = conversation.id === menuConversationId
          return (
              <article
                className="recent-conversation-item"
                data-active={conversation.id === activeConversationId}
                data-dragging={conversation.id === draggingId}
                data-drop-target={conversation.id === dropTargetId}
                data-menu-open={isMenuOpen}
                data-confirming-delete={isConfirmingDelete}
                key={conversation.id}
                draggable={canReorder && !isLocked && !isConfirmingDelete && !isEditing && !isMenuOpen}
                onDragStart={(event) => handleDragStart(event, conversation.id)}
                onDragOver={(event) => {
                  if (!draggingId || draggingId === conversation.id) return
                  event.preventDefault()
                  event.dataTransfer.dropEffect = 'move'
                  setDropTargetId(conversation.id)
                }}
                onDragLeave={() => setDropTargetId((id) => id === conversation.id ? null : id)}
                onDrop={(event) => {
                  event.preventDefault()
                  dropConversation(conversation.id)
                  setDraggingId(null)
                  setDropTargetId(null)
                }}
                onDragEnd={() => {
                  setDraggingId(null)
                  setDropTargetId(null)
                }}
              >
                {isEditing ? (
                  <form
                    className="recent-rename-form"
                    onSubmit={(event) => void submitRename(event, conversation.id)}
                  >
                    <input
                      autoFocus
                      aria-label={t('conversations.renameLabel')}
                      disabled={isRenaming}
                      maxLength={120}
                      value={renameDraft}
                      onChange={(event) => setRenameDraft(event.target.value)}
                      onFocus={(event) => event.currentTarget.select()}
                      onBlur={() => {
                        if (!isRenaming) setEditingConversationId(null)
                      }}
                      onKeyDown={(event) => {
                        if (event.key === 'Escape' && !isRenaming) {
                          setEditingConversationId(null)
                        }
                      }}
                    />
                  </form>
                ) : isConfirmingDelete ? (
                  <div className="recent-delete-confirm" role="alertdialog" aria-label={t('conversations.deleteConfirmTitle')}>
                    <span>
                      <strong>{t('conversations.deleteConfirmTitle')}</strong>
                      <small>{t('conversations.deleteConfirmCopy')}</small>
                    </span>
                    <span>
                      <button type="button" onClick={() => setConfirmDeleteId(null)}>{t('conversations.cancel')}</button>
                      <button
                        className="danger"
                        type="button"
                        disabled={isDeleting}
                        onClick={() => void onDeleteConversation(conversation.id)}
                      >
                        {isDeleting ? t('conversations.deleting') : t('conversations.delete')}
                      </button>
                    </span>
                  </div>
                ) : (
                  <>
                    <button
                      className="recent-conversation-open"
                      type="button"
                      onClick={() => onOpenConversation(conversation.id)}
                    >
                      <span className={`recent-icon${isLocked ? ' streaming' : ''}`} aria-hidden="true">
                        {isLocked ? (
                          <span className="recent-streaming-spinner" />
                        ) : (
                          conversation.title.slice(0, 1).toUpperCase()
                        )}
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
                    </button>
                    <div
                      className="recent-conversation-menu-root"
                      data-conversation-menu-root={conversation.id}
                    >
                      <button
                        className="recent-conversation-more"
                        type="button"
                        disabled={isLocked || Boolean(deletingConversationId) || Boolean(renamingConversationId)}
                        aria-label={`${t('conversations.moreActions')}: ${conversation.title}`}
                        aria-haspopup="menu"
                        aria-expanded={isMenuOpen}
                        onClick={(event) => toggleConversationMenu(event, conversation.id)}
                      >
                        <svg aria-hidden="true" viewBox="0 0 20 20">
                          <circle cx="4" cy="10" r="1.35" />
                          <circle cx="10" cy="10" r="1.35" />
                          <circle cx="16" cy="10" r="1.35" />
                        </svg>
                      </button>
                    </div>
                  </>
                )}
              </article>
            )
        }) : <div className="recent-empty"><strong>{search ? t('conversations.noMatch') : t('conversations.noHistory')}</strong><p>{search ? t('conversations.trySearch') : t('conversations.startPrompt')}</p></div>}
      </div>
      {menuConversation && menuPosition ? createPortal(
        <div
          className="recent-conversation-menu"
          data-conversation-menu-root={menuConversation.id}
          role="menu"
          style={menuPosition}
        >
          <button
            type="button"
            role="menuitem"
            onClick={() => startRename(menuConversation)}
          >
            <svg aria-hidden="true" viewBox="0 0 20 20">
              <path d="m4 14.8.7-3.3 7.9-7.9 2.8 2.8-7.9 7.9-3.5.5ZM11.7 4.5l2.8 2.8" />
            </svg>
            {t('conversations.rename')}
          </button>
          <button
            className="danger"
            type="button"
            role="menuitem"
            onClick={() => {
              setMenuConversationId(null)
              setMenuPosition(null)
              setConfirmDeleteId(menuConversation.id)
            }}
          >
            <svg aria-hidden="true" viewBox="0 0 20 20">
              <path d="M4.5 6h11M8 3.8h4M6.5 6l.6 10h5.8l.6-10M8.5 8.5v5M11.5 8.5v5" />
            </svg>
            {t('conversations.delete')}
          </button>
        </div>,
        document.body,
      ) : null}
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

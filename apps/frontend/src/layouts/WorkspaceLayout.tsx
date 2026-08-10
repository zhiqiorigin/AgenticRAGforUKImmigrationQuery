import { useEffect, useState } from 'react'
import { Outlet, useLocation, useNavigation } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { Sidebar } from './Sidebar'
import { useApplicationStore } from '../store/useApplicationStore'
import { useTranslation } from '../i18n/useTranslation'
import { NetworkErrorToast } from '../components/feedback/NetworkErrorToast'
import { ContentSkeleton } from '../components/feedback/ContentSkeleton'

const SIDEBAR_COLLAPSED_STORAGE_KEY = 'ukvisacompass.workspace.sidebar-collapsed'

export type WorkspaceOutletContext = {
  isConversationDrawerOpen: boolean
  openConversationDrawer: () => void
  closeConversationDrawer: () => void
}

export function WorkspaceLayout() {
  const { locale } = useTranslation()
  const location = useLocation()
  const navigation = useNavigation()
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false)
  const [conversationDrawerPath, setConversationDrawerPath] = useState<string | null>(null)
  const [isDesktopSidebarCollapsed, setIsDesktopSidebarCollapsed] = useState(() => {
    if (typeof window === 'undefined') return false
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_STORAGE_KEY) === 'true'
  })
  const initializeApplication = useApplicationStore((state) => state.initializeApplication)
  const syncError = useApplicationStore((state) => state.syncError)
  const syncStatus = useApplicationStore((state) => state.syncStatus)
  const dismissSyncError = useApplicationStore((state) => state.dismissSyncError)

  useEffect(() => {
    void initializeApplication()
  }, [initializeApplication])

  useEffect(() => {
    window.localStorage.setItem(SIDEBAR_COLLAPSED_STORAGE_KEY, String(isDesktopSidebarCollapsed))
  }, [isDesktopSidebarCollapsed])

  const isAssistantRoute = location.pathname.startsWith('/workspace/assistant')
  const isOverviewRoute = location.pathname === '/workspace/overview'
  const isConversationDrawerOpen = conversationDrawerPath === location.pathname
  const isChinese = locale === 'zh-CN'

  return (
    <main className={`app-shell${isMobileSidebarOpen ? ' mobile-sidebar-open' : ''}${isDesktopSidebarCollapsed ? ' sidebar-collapsed' : ''}${isOverviewRoute ? ' overview-shell' : ''}`}>
      <header className="workspace-mobile-bar">
        <button
          className="mobile-menu-button"
          type="button"
          aria-label="Open workspace navigation"
          aria-expanded={isMobileSidebarOpen}
          onClick={() => setIsMobileSidebarOpen((value) => !value)}
        >
          <span />
          <span />
        </button>
        <span className="workspace-mobile-brand">
          <img src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
          <strong>UK Visa Compass</strong>
        </span>
        {isAssistantRoute ? (
          <button
            className="workspace-conversations-button"
            type="button"
            aria-label={isChinese ? '打开最近对话' : 'Open recent conversations'}
            aria-expanded={isConversationDrawerOpen}
            onClick={() => setConversationDrawerPath(location.pathname)}
          >
            <span className="recent-panel-toggle-icon" aria-hidden="true" />
            <span className="workspace-conversations-label">{isChinese ? '对话' : 'Conversations'}</span>
          </button>
        ) : <span className="workspace-mobile-bar-spacer" aria-hidden="true" />}
      </header>
      <button
        className="mobile-sidebar-overlay"
        type="button"
        aria-label="Close workspace navigation"
        onClick={() => setIsMobileSidebarOpen(false)}
      />
      <Sidebar
        isCollapsed={isDesktopSidebarCollapsed}
        onToggleCollapsed={() => setIsDesktopSidebarCollapsed((value) => !value)}
        onNavigate={() => setIsMobileSidebarOpen(false)}
      />
      <section className="conversation-panel" aria-label="UK visa assistant">
        <div className="main-content">
          {syncError ? (
            <NetworkErrorToast
              message={syncError}
              isRetrying={syncStatus === 'syncing'}
              onRetry={() => void initializeApplication()}
              onDismiss={dismissSyncError}
            />
          ) : null}
          <Outlet context={{
            isConversationDrawerOpen,
            openConversationDrawer: () => setConversationDrawerPath(location.pathname),
            closeConversationDrawer: () => setConversationDrawerPath(null),
          } satisfies WorkspaceOutletContext} />
          {navigation.state === 'loading' ? <div className="route-loading-overlay"><ContentSkeleton variant="route" label="Loading workspace page" /></div> : null}
        </div>
      </section>
    </main>
  )
}

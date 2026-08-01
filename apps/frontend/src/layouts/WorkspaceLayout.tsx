import { useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { Sidebar } from './Sidebar'
import { useApplicationStore } from '../store/useApplicationStore'

const SIDEBAR_COLLAPSED_STORAGE_KEY = 'ukvisacompass.workspace.sidebar-collapsed'

export function WorkspaceLayout() {
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false)
  const [isDesktopSidebarCollapsed, setIsDesktopSidebarCollapsed] = useState(() => {
    if (typeof window === 'undefined') return false
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_STORAGE_KEY) === 'true'
  })
  const initializeApplication = useApplicationStore((state) => state.initializeApplication)
  const syncError = useApplicationStore((state) => state.syncError)
  const syncStatus = useApplicationStore((state) => state.syncStatus)

  useEffect(() => {
    void initializeApplication()
  }, [initializeApplication])

  useEffect(() => {
    window.localStorage.setItem(SIDEBAR_COLLAPSED_STORAGE_KEY, String(isDesktopSidebarCollapsed))
  }, [isDesktopSidebarCollapsed])

  return (
    <main className={`app-shell${isMobileSidebarOpen ? ' mobile-sidebar-open' : ''}${isDesktopSidebarCollapsed ? ' sidebar-collapsed' : ''}`}>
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
            <div className="application-sync-banner" role="alert">
              <span>{syncError}</span>
              <button type="button" onClick={() => void initializeApplication()} disabled={syncStatus === 'syncing'}>
                {syncStatus === 'syncing' ? 'Retrying...' : 'Retry'}
              </button>
            </div>
          ) : null}
          <Outlet />
        </div>
      </section>
    </main>
  )
}

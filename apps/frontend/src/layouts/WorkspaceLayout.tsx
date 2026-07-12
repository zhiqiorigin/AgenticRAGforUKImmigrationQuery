import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { Sidebar } from './Sidebar'

export function WorkspaceLayout() {
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false)

  return (
    <main className={`app-shell${isMobileSidebarOpen ? ' mobile-sidebar-open' : ''}`}>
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
      <Sidebar onNavigate={() => setIsMobileSidebarOpen(false)} />
      <section className="conversation-panel" aria-label="UK visa assistant">
        <div className="main-content">
          <Outlet />
        </div>
      </section>
    </main>
  )
}

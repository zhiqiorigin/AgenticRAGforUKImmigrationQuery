import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'

export function WorkspaceLayout() {
  return (
    <main className="app-shell">
      <Sidebar />
      <section className="conversation-panel" aria-label="UK visa assistant">
        <div className="main-content">
          <Outlet />
        </div>
      </section>
    </main>
  )
}

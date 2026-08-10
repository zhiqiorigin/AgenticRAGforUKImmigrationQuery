import { useEffect, useRef, useState } from 'react'
import { NavLink } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { useTranslation } from '../i18n/useTranslation'
import { isActionableWorkflowProposal } from '../features/application/types'
import { useApplicationStore } from '../store/useApplicationStore'

type NavIconType = 'overview' | 'assistant' | 'application' | 'policy' | 'operations'

function NavIcon({ type }: { type: NavIconType }) {
  const common = { width: 20, height: 20, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.9, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true }
  if (type === 'overview') return <svg {...common}><rect x="4" y="4" width="6" height="6" rx="2" /><rect x="14" y="4" width="6" height="6" rx="2" /><rect x="4" y="14" width="6" height="6" rx="2" /><path d="m14.5 17 2 2 3.5-4" /></svg>
  if (type === 'assistant') return <svg {...common}><path d="M12 4.5a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15Z" /><path d="M9 12h.1m5.8 0h.1M9.5 15c1.6 1 3.4 1 5 0" /><path d="m17.2 17.2 2.3 2.3" /></svg>
  if (type === 'application') return <svg {...common}><path d="M7 3.8h7l3 3v13.4H7V3.8Z" /><path d="M14 4v3h3M9.5 11h5M9.5 14h5M9.5 17h3" /></svg>
  if (type === 'policy') return <svg {...common}><path d="M6.5 4.5h9A2.5 2.5 0 0 1 18 7v12.5H6.5a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2Z" /><path d="M8 4.5v15M11 9h4M11 12.5h4" /></svg>
  return <svg {...common}><path d="M4 19V9m5 10V5m5 14v-7m5 7V3" /><path d="M3 19.5h18" /></svg>
}

function SidebarToggleIcon({ isCollapsed }: { isCollapsed: boolean }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3.5" width="18" height="17" rx="3" />
      <path d="M9 3.5v17" />
      <path d={isCollapsed ? 'm14 9 3 3-3 3' : 'm17 9-3 3 3 3'} />
    </svg>
  )
}

const NAV_ITEMS: Array<{ to: string; labelKey: string; metaKey: string; icon: NavIconType }> = [
  { to: '/workspace/overview', labelKey: 'nav.overview', metaKey: 'nav.overviewMeta', icon: 'overview' },
  { to: '/workspace/assistant', labelKey: 'nav.assistant', metaKey: 'nav.assistantMeta', icon: 'assistant' },
  { to: '/workspace/application', labelKey: 'nav.application', metaKey: 'nav.applicationMeta', icon: 'application' },
  { to: '/workspace/policies', labelKey: 'nav.policy', metaKey: 'nav.policyMeta', icon: 'policy' },
  ...(import.meta.env.VITE_OPERATIONS_ENABLED === 'true' ? [{ to: '/workspace/operations', labelKey: 'nav.operations', metaKey: 'nav.operationsMeta', icon: 'operations' as const }] : []),
]

export function Sidebar({
  isCollapsed = false,
  onToggleCollapsed,
  onNavigate,
}: {
  isCollapsed?: boolean
  onToggleCollapsed?: () => void
  onNavigate?: () => void
}) {
  const { locale, t, toggleLocale } = useTranslation()
  const isChinese = locale === 'zh-CN'
  const [isAccountMenuOpen, setIsAccountMenuOpen] = useState(false)
  const accountMenuRef = useRef<HTMLDivElement>(null)
  const pendingProposalCount = useApplicationStore(
    (state) => state.application?.proposals.filter(
      isActionableWorkflowProposal,
    ).length ?? 0,
  )

  useEffect(() => {
    if (!isAccountMenuOpen) return

    const handlePointerDown = (event: PointerEvent) => {
      if (!accountMenuRef.current?.contains(event.target as Node)) setIsAccountMenuOpen(false)
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setIsAccountMenuOpen(false)
    }

    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isAccountMenuOpen])

  const handleNavigate = () => {
    setIsAccountMenuOpen(false)
    onNavigate?.()
  }

  return (
    <aside className="sidebar">
      <div className="brand-block">
        <img className="brand-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
        <strong>UK VISA</strong>
        <button
          className="sidebar-collapse-toggle"
          type="button"
          aria-label={isCollapsed ? (isChinese ? '展开导航栏' : 'Expand navigation') : (isChinese ? '收起导航栏' : 'Collapse navigation')}
          aria-expanded={!isCollapsed}
          title={isCollapsed ? (isChinese ? '展开导航栏' : 'Expand navigation') : (isChinese ? '收起导航栏' : 'Collapse navigation')}
          onClick={onToggleCollapsed}
        >
          <SidebarToggleIcon isCollapsed={isCollapsed} />
        </button>
      </div>
      <nav className="side-nav" aria-label="Workspace sections">
        {NAV_ITEMS.map((item) => (
          <NavLink className={({ isActive }) => (isActive ? 'active' : '')} to={item.to} key={item.to} aria-label={t(item.labelKey)} title={isCollapsed ? t(item.labelKey) : undefined} onClick={handleNavigate}>
            <span className="side-nav-icon"><NavIcon type={item.icon} /></span>
            <span className="side-nav-copy"><span>{t(item.labelKey)}</span><em>{t(item.metaKey)}</em></span>
            {item.icon === 'application' && pendingProposalCount ? <span className="nav-count" aria-label={`${pendingProposalCount} pending changes`}>{pendingProposalCount}</span> : null}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-account" ref={accountMenuRef}>
        <button
          className="sidebar-account-trigger"
          type="button"
          aria-label={isChinese ? '打开用户菜单' : 'Open user menu'}
          aria-expanded={isAccountMenuOpen}
          aria-haspopup="menu"
          aria-controls="workspace-account-menu"
          onClick={() => setIsAccountMenuOpen((value) => !value)}
        >
          <span className="sidebar-avatar-wrap" aria-hidden="true">
            <span className="sidebar-avatar">U</span>
            <span className="sidebar-avatar-status" />
          </span>
          <span className="sidebar-account-copy">
            <strong title="Workspace user">Workspace user</strong>
            <em title="Local product session">Local product session</em>
          </span>
          <svg className="sidebar-account-chevron" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="m6 3 4 5-4 5" />
          </svg>
        </button>
        {isAccountMenuOpen ? (
          <div className="sidebar-account-menu" id="workspace-account-menu" role="menu">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                toggleLocale()
                setIsAccountMenuOpen(false)
              }}
            >
              <span>{isChinese ? '语言' : 'Language'}</span>
              <em>{isChinese ? '切换到 English' : 'Switch to 中文'}</em>
            </button>
            <button type="button" role="menuitem" disabled>
              <span>{isChinese ? '设置' : 'Settings'}</span>
              <em>{isChinese ? '即将开放' : 'Coming soon'}</em>
            </button>
          </div>
        ) : null}
      </div>
    </aside>
  )
}

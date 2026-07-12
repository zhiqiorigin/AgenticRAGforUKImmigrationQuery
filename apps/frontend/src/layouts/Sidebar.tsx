import { useState } from 'react'
import { NavLink } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { useTranslation } from '../i18n/useTranslation'

type NavIconType = 'assistant' | 'overview' | 'materials' | 'policy' | 'review' | 'operations'

function NavIcon({ type }: { type: NavIconType }) {
  const common = {
    width: 20,
    height: 20,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.9,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true,
  }

  if (type === 'assistant') {
    return (
      <svg {...common}>
        <path d="M12 5.2a6.8 6.8 0 1 0 0 13.6 6.8 6.8 0 0 0 0-13.6Z" />
        <path d="M9.2 12.2h.1m5.4 0h.1" />
        <path d="M9.4 15.2c1.7 1 3.5 1 5.2 0" />
        <path d="m17.1 17.1 2.1 2.1" />
      </svg>
    )
  }

  if (type === 'overview') {
    return (
      <svg {...common}>
        <path d="M8.5 4.5h-2a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2Z" />
        <path d="M17.5 4.5h-2a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2Z" />
        <path d="M8.5 13.5h-2a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2Z" />
        <path d="M19.5 15.5 16.5 19l-2-2" />
      </svg>
    )
  }

  if (type === 'materials') {
    return (
      <svg {...common}>
        <path d="M8 4.5h8l2.5 2.5v12.5h-13V4.5Z" />
        <path d="M15.8 4.8V7h2.2" />
        <path d="M8.5 10h7" />
        <path d="M8.5 13.5h7" />
        <path d="M8.5 17h4.5" />
      </svg>
    )
  }

  if (type === 'policy') {
    return (
      <svg {...common}>
        <path d="M7 4.5h8.5A2.5 2.5 0 0 1 18 7v12.5H7a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2Z" />
        <path d="M8 4.5v15" />
        <path d="M11 9h4" />
        <path d="M11 12.5h4" />
      </svg>
    )
  }

  if (type === 'review') {
    return (
      <svg {...common}>
        <path d="M12 3.8 19 7v5.1c0 4.1-2.7 6.7-7 8.1-4.3-1.4-7-4-7-8.1V7l7-3.2Z" />
        <path d="m9.2 12.4 1.8 1.8 3.8-4" />
      </svg>
    )
  }

  return (
    <svg {...common}>
      <path d="M18 8.5a6 6 0 1 0-12 0c0 7-2 7.5-2 9h16c0-1.5-2-2-2-9Z" />
      <path d="M9.8 20a2.4 2.4 0 0 0 4.4 0" />
    </svg>
  )
}

const NAV_ITEMS: Array<{ to: string; labelKey: string; meta: string; icon: NavIconType }> = [
  { to: '/workspace/assistant', labelKey: 'nav.assistant', meta: 'guided chat', icon: 'assistant' },
  { to: '/workspace/overview', labelKey: 'nav.overview', meta: 'case status', icon: 'overview' },
  { to: '/workspace/materials', labelKey: 'nav.materials', meta: 'documents', icon: 'materials' },
  { to: '/workspace/policy-library', labelKey: 'nav.policy', meta: 'policy list', icon: 'policy' },
  { to: '/workspace/review', labelKey: 'nav.review', meta: 'answer audit', icon: 'review' },
  { to: '/workspace/operations', labelKey: 'nav.operations', meta: 'traffic monitor', icon: 'operations' },
]

const ACCOUNT_MENU_ITEMS = [
  { label: 'Profile', detail: 'View and edit profile' },
  { label: 'Settings', detail: 'Workspace preferences' },
  { label: 'Appearance', detail: 'Theme and display' },
  { label: 'Sign out', detail: 'Leave this workspace' },
]

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { locale, t, toggleLocale } = useTranslation()
  const [isAccountMenuOpen, setIsAccountMenuOpen] = useState(false)

  return (
    <aside className="sidebar">
      <div className="brand-block">
        <img className="brand-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
        <strong>UK Visa Compass</strong>
      </div>

      <div className="side-nav" aria-label="Workspace sections">
        {NAV_ITEMS.map((item) => (
          <NavLink className={({ isActive }) => (isActive ? 'active' : '')} to={item.to} key={item.to} onClick={onNavigate}>
            <span className="side-nav-icon">
              <NavIcon type={item.icon} />
            </span>
            <span className="side-nav-copy">
              <span>{t(item.labelKey)}</span>
              <em>{item.meta}</em>
            </span>
          </NavLink>
        ))}
      </div>

      <div className="sidebar-account">
        {isAccountMenuOpen ? (
          <div className="sidebar-account-menu" role="menu" aria-label="Account menu">
            {ACCOUNT_MENU_ITEMS.map((item) => (
              <button type="button" role="menuitem" key={item.label}>
                <span>{item.label}</span>
                <em>{item.detail}</em>
              </button>
            ))}
            <button className="sidebar-language-button" type="button" role="menuitem" onClick={toggleLocale}>
              <span>
                {t('topbar.language')}
                <em>Switch workspace language</em>
              </span>
              <strong>{locale === 'en' ? 'EN' : '中文'}</strong>
            </button>
          </div>
        ) : null}
        <button
          className="sidebar-account-trigger"
          type="button"
          aria-expanded={isAccountMenuOpen}
          aria-haspopup="menu"
          onClick={() => setIsAccountMenuOpen((value) => !value)}
        >
          <span className="sidebar-avatar" aria-hidden="true">
            U
          </span>
          <span className="sidebar-account-copy">
            <strong>Workspace User</strong>
            <em>View and edit profile</em>
          </span>
          <span className="sidebar-account-chevron" aria-hidden="true">
            ›
          </span>
        </button>
      </div>
    </aside>
  )
}

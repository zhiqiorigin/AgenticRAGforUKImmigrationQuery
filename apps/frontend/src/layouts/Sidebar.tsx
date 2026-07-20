import { NavLink } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { useTranslation } from '../i18n/useTranslation'
import { useApplicationStore } from '../store/useApplicationStore'

type NavIconType = 'overview' | 'assistant' | 'application' | 'policy'

function NavIcon({ type }: { type: NavIconType }) {
  const common = { width: 20, height: 20, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.9, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true }
  if (type === 'overview') return <svg {...common}><rect x="4" y="4" width="6" height="6" rx="2" /><rect x="14" y="4" width="6" height="6" rx="2" /><rect x="4" y="14" width="6" height="6" rx="2" /><path d="m14.5 17 2 2 3.5-4" /></svg>
  if (type === 'assistant') return <svg {...common}><path d="M12 4.5a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15Z" /><path d="M9 12h.1m5.8 0h.1M9.5 15c1.6 1 3.4 1 5 0" /><path d="m17.2 17.2 2.3 2.3" /></svg>
  if (type === 'application') return <svg {...common}><path d="M7 3.8h7l3 3v13.4H7V3.8Z" /><path d="M14 4v3h3M9.5 11h5M9.5 14h5M9.5 17h3" /></svg>
  return <svg {...common}><path d="M6.5 4.5h9A2.5 2.5 0 0 1 18 7v12.5H6.5a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2Z" /><path d="M8 4.5v15M11 9h4M11 12.5h4" /></svg>
}

const NAV_ITEMS: Array<{ to: string; labelKey: string; metaKey: string; icon: NavIconType }> = [
  { to: '/workspace/overview', labelKey: 'nav.overview', metaKey: 'nav.overviewMeta', icon: 'overview' },
  { to: '/workspace/assistant', labelKey: 'nav.assistant', metaKey: 'nav.assistantMeta', icon: 'assistant' },
  { to: '/workspace/application', labelKey: 'nav.application', metaKey: 'nav.applicationMeta', icon: 'application' },
  { to: '/workspace/policies', labelKey: 'nav.policy', metaKey: 'nav.policyMeta', icon: 'policy' },
]

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { locale, t, toggleLocale } = useTranslation()
  const pendingProposalCount = useApplicationStore((state) => state.application?.proposals.filter((proposal) => proposal.status === 'pending_review' || proposal.status === 'partially_reviewed').length ?? 0)

  return (
    <aside className="sidebar">
      <div className="brand-block"><img className="brand-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" /><strong>UK Visa Compass</strong></div>
      <nav className="side-nav" aria-label="Workspace sections">
        {NAV_ITEMS.map((item) => (
          <NavLink className={({ isActive }) => (isActive ? 'active' : '')} to={item.to} key={item.to} onClick={onNavigate}>
            <span className="side-nav-icon"><NavIcon type={item.icon} /></span>
            <span className="side-nav-copy"><span>{t(item.labelKey)}</span><em>{t(item.metaKey)}</em></span>
            {item.icon === 'application' && pendingProposalCount ? <span className="nav-count" aria-label={`${pendingProposalCount} pending changes`}>{pendingProposalCount}</span> : null}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-account simplified">
        <div className="local-session"><span className="sidebar-avatar" aria-hidden="true">U</span><span><strong>Workspace user</strong><em>Local product session</em></span></div>
        <button className="sidebar-language-button standalone" type="button" onClick={toggleLocale}><span>{t('topbar.language')}</span><strong>{locale === 'en' ? 'EN' : '中文'}</strong></button>
      </div>
    </aside>
  )
}

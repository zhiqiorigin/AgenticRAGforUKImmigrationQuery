import { NavLink } from 'react-router-dom'
import { memoraLogoMark } from '../assets'
import { useTranslation } from '../i18n/useTranslation'

const NAV_ITEMS = [
  { to: '/workspace/assistant', labelKey: 'nav.assistant', meta: 'guided chat' },
  { to: '/workspace/overview', labelKey: 'nav.overview', meta: 'case status' },
  { to: '/workspace/materials', labelKey: 'nav.materials', meta: 'documents' },
  { to: '/workspace/policy-library', labelKey: 'nav.policy', meta: 'policy list' },
  { to: '/workspace/review', labelKey: 'nav.review', meta: 'answer audit' },
  { to: '/workspace/operations', labelKey: 'nav.operations', meta: 'traffic monitor' },
]

export function Sidebar() {
  const { t } = useTranslation()

  return (
    <aside className="sidebar">
      <div className="brand-block">
        <img className="brand-mark" src={memoraLogoMark} alt="" aria-hidden="true" />
        <div>
          <strong>UKVisaCompass</strong>
          <span>{t('app.subtitle')}</span>
        </div>
      </div>

      <div className="side-nav" aria-label="Workspace sections">
        {NAV_ITEMS.map((item) => (
          <NavLink className={({ isActive }) => (isActive ? 'active' : '')} to={item.to} key={item.to}>
            <span>{t(item.labelKey)}</span>
            <em>{item.meta}</em>
          </NavLink>
        ))}
      </div>

      <div className="sidebar-case">
        <span>Current Case</span>
        <strong>UK Student Visa</strong>
        <em>General Student</em>
      </div>
    </aside>
  )
}

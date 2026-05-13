import { useTranslation } from '../i18n/useTranslation'

export function Topbar() {
  const { locale, t, toggleLocale } = useTranslation()

  return (
    <nav className="workspace-topbar" aria-label="Workspace status">
      <span>{t('topbar.region')}</span>
      <div>
        <strong>BFF</strong>
        <strong>Agentic RAG</strong>
        <strong>GOV.UK evidence</strong>
        <button className="ghost-button" type="button" onClick={toggleLocale}>
          {t('topbar.language')}: {locale === 'en' ? 'EN' : '中文'}
        </button>
      </div>
    </nav>
  )
}

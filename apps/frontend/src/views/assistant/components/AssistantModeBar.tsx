import { useTranslation } from '../../../i18n/useTranslation'
import { useChatStore } from '../../../store/useChatStore'

export function AssistantModeBar() {
  const { t } = useTranslation()
  const mode = useChatStore((state) => state.mode)
  const setMode = useChatStore((state) => state.setMode)

  return (
    <div className="assistant-mode-bar" aria-label={t('mode.title')}>
      <span>{t('mode.title')}</span>
      <div className="segmented-control">
        <button className={mode === 'agentic' ? 'active' : ''} onClick={() => setMode('agentic')} type="button">
          {t('mode.agentic')}
        </button>
        <button className={mode === 'rag' ? 'active' : ''} onClick={() => setMode('rag')} type="button">
          {t('mode.rag')}
        </button>
      </div>
    </div>
  )
}

import { useNavigate } from 'react-router-dom'
import { useTranslation } from '../../../i18n/useTranslation'

export function CommandBoard() {
  const navigate = useNavigate()
  const { t } = useTranslation()

  return (
    <section className="command-board">
      <button type="button" onClick={() => void navigate('/assistant')}>
        <span>Policy Q&A</span>
        <strong>{t('overview.ask')}</strong>
      </button>
      <button type="button" onClick={() => void navigate('/materials')}>
        <span>Application pack</span>
        <strong>{t('overview.prepare')}</strong>
      </button>
      <button type="button" onClick={() => void navigate('/review')}>
        <span>Answer quality</span>
        <strong>{t('overview.review')}</strong>
      </button>
    </section>
  )
}

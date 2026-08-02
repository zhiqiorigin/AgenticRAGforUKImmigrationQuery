import type { PolicyGraphSceneControls } from '../policyGraph.types'
import { useTranslation } from '../../../i18n/useTranslation'

type PolicyGraphControlsProps = PolicyGraphSceneControls & {
  motionEnabled: boolean
  reducedMotion: boolean
  zoomPercent: number
}

export function PolicyGraphControls({
  motionEnabled,
  reducedMotion,
  resetView,
  toggleMotion,
  zoomIn,
  zoomOut,
  zoomPercent,
}: PolicyGraphControlsProps) {
  const { t } = useTranslation()
  return (
    <div className="policy-graph-webgl-controls" aria-label={t('policy.graphControls')}>
      <button type="button" onClick={zoomOut} aria-label={t('policy.zoomOut')}>−</button>
      <output aria-label={t('policy.zoom')}>{zoomPercent}%</output>
      <button type="button" onClick={zoomIn} aria-label={t('policy.zoomIn')}>+</button>
      <button type="button" onClick={resetView}>{t('policy.resetView')}</button>
      <button
        type="button"
        data-active={motionEnabled}
        onClick={toggleMotion}
        disabled={reducedMotion}
        title={reducedMotion ? t('policy.motionDisabled') : undefined}
      >
        {motionEnabled ? t('policy.pauseMotion') : t('policy.resumeMotion')}
      </button>
    </div>
  )
}

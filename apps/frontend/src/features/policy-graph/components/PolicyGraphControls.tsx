import type { PolicyGraphSceneControls } from '../policyGraph.types'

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
  return (
    <div className="policy-graph-webgl-controls" aria-label="Graph controls">
      <button type="button" onClick={zoomOut} aria-label="Zoom out">−</button>
      <output aria-label="Graph zoom">{zoomPercent}%</output>
      <button type="button" onClick={zoomIn} aria-label="Zoom in">+</button>
      <button type="button" onClick={resetView}>Reset view</button>
      <button
        type="button"
        data-active={motionEnabled}
        onClick={toggleMotion}
        disabled={reducedMotion}
        title={reducedMotion ? 'Motion is disabled by your system preference' : undefined}
      >
        {motionEnabled ? 'Pause motion' : 'Resume motion'}
      </button>
    </div>
  )
}

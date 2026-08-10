import { useMemo, useRef } from 'react'
import type { PolicyGraph } from '../../../types/api'
import { usePolicyGraphScene } from '../hooks/usePolicyGraphScene'
import { useReducedMotion } from '../hooks/useReducedMotion'
import { createPolicyGraphology } from '../policyGraphModel'
import { PolicyGraphControls } from './PolicyGraphControls'
import { useTranslation } from '../../../i18n/useTranslation'
import '../policyGraph.css'

type PolicyGraphCanvasProps = {
  graph: PolicyGraph
  getCategoryLabel: (slug?: string | null) => string
  onSelectPage: (
    pageId: string | null,
    origin?: { x: number; y: number },
  ) => void
}

export function PolicyGraphCanvas({
  getCategoryLabel,
  graph: policyGraph,
  onSelectPage,
}: PolicyGraphCanvasProps) {
  const { t } = useTranslation()
  const containerRef = useRef<HTMLDivElement>(null)
  const trailCanvasRef = useRef<HTMLCanvasElement>(null)
  const reducedMotion = useReducedMotion()
  const graph = useMemo(
    () => createPolicyGraphology(policyGraph, getCategoryLabel),
    [getCategoryLabel, policyGraph],
  )
  const pageCount = policyGraph.corpus.totalDocuments
  const scene = usePolicyGraphScene({
    containerRef,
    graph,
    onSelectPage,
    reducedMotion,
    trailCanvasRef,
  })

  return (
    <section
      className="policy-graph-webgl"
      data-ready={scene.ready}
      aria-labelledby="policy-graph-title"
    >
      <h2 className="sr-only" id="policy-graph-title">{t('policy.graphTitle')}</h2>
      <div className="policy-graph-surface" aria-hidden="true" />
      <div ref={containerRef} className="policy-graph-sigma" />
      <canvas ref={trailCanvasRef} className="policy-graph-trails" aria-hidden="true" />
      <div className="policy-graph-edge-fade" aria-hidden="true" />

      <PolicyGraphControls
        motionEnabled={scene.motionEnabled}
        reducedMotion={reducedMotion}
        resetView={scene.resetView}
        toggleMotion={scene.toggleMotion}
        zoomIn={scene.zoomIn}
        zoomOut={scene.zoomOut}
        zoomPercent={scene.zoomPercent}
      />

      <div className="policy-graph-webgl-status" aria-live="polite">
        {scene.activeLabel
          ? <><span>{t('policy.connected')}</span><strong>{scene.activeLabel}</strong></>
          : scene.focusedLabel
            ? <><span>{t('policy.focused')}</span><strong>{scene.focusedLabel}</strong></>
            : <><span>{t('policy.relationships')}</span><strong>{t('policy.hoverNode')}</strong></>}
      </div>
      <p className="policy-graph-webgl-hint">
        {pageCount} {t('policy.pagesIndexed')} · {t('policy.selectBranch')} · {t('policy.dragNodes')} · {t('policy.scrollZoom')}
      </p>
    </section>
  )
}

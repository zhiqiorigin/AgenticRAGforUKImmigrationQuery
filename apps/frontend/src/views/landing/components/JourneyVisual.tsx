import { type CSSProperties } from 'react'
import { JOURNEY_STAGES } from '../landingContent'
import type { JourneyStageId } from '../landing.types'
import { ParticleFlow } from './ParticleFlow'

export function JourneyVisual({ activeStage }: { activeStage: JourneyStageId }) {
  const activeIndex = JOURNEY_STAGES.findIndex((stage) => stage.id === activeStage)

  return (
    <div className={`lp-journey-visual is-${activeStage}`} style={{ '--active-index': activeIndex } as CSSProperties}>
      <ParticleFlow activeStage={activeStage} />
      <div className="lp-stage-beacon" aria-hidden="true">
        <span>{JOURNEY_STAGES[activeIndex]?.step}</span>
      </div>
      <div className="lp-visual-frame">
        <div className="lp-visual-topbar">
          <span />
          <span />
          <span />
          <strong>Veridex case file</strong>
        </div>

        <div className="lp-visual-grid">
          <aside className="lp-visual-rail">
            {JOURNEY_STAGES.map((stage, index) => (
              <div className={`lp-rail-step ${index <= activeIndex ? 'is-lit' : ''}`} key={stage.id}>
                <span>{stage.step}</span>
                <em>{stage.eyebrow}</em>
              </div>
            ))}
          </aside>

          <section className="lp-visual-stage">
            <div className="lp-flow-thread" aria-hidden="true">
              <span className="thread-a" />
              <span className="thread-b" />
              <span className="thread-c" />
            </div>

            <div className="lp-scanline" aria-hidden="true" />

            <div className="lp-case-card lp-case-facts">
              <p>Case facts</p>
              <strong>Student visa, London, dependant review</strong>
              <div className="lp-chip-row">
                <span>CAS ready</span>
                <span>Funds window</span>
                <span>2 missing facts</span>
              </div>
            </div>

            <div className="lp-policy-card">
              <p>Policy answer</p>
              <strong>Maintenance funds require route-specific evidence.</strong>
              <span className="lp-citation-line">GOV.UK source linked</span>
            </div>

            <div className="lp-evidence-card">
              <p>Evidence checklist</p>
              <div><span>Bank statement</span><em>Review</em></div>
              <div><span>CAS letter</span><em>Ready</em></div>
              <div><span>Dependant proof</span><em>Missing</em></div>
            </div>

            <div className="lp-review-card">
              <p>Reliability review</p>
              <div className="lp-review-meter"><span /></div>
              <strong>3 checks complete</strong>
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}

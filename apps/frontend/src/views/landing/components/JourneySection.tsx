import type { RefObject } from 'react'
import { JOURNEY_STAGES } from '../landingContent'
import type { JourneyStageId } from '../landing.types'
import { JourneyVisual } from './JourneyVisual'

type JourneySectionProps = {
  activeStage: JourneyStageId
  journeyProgress: number
  listRef: RefObject<HTMLDivElement | null>
  stageRefs: RefObject<Array<HTMLElement | null>>
  visibleStages: Set<JourneyStageId>
}

export function JourneySection({ activeStage, listRef, stageRefs, visibleStages }: JourneySectionProps) {
  return (
    <section className="lp-journey" id="journey" aria-labelledby="journey-title">
      <div className="lp-section-heading">
        <p className="lp-eyebrow">Policy journey timeline</p>
        <h2 id="journey-title">Scroll through the application stages Veridex supports.</h2>
      </div>

      <div className="lp-journey-layout">
        <div className="lp-stage-list" ref={listRef}>
          <div className="lp-journey-line" aria-hidden="true">
            <svg viewBox="0 0 100 1000" preserveAspectRatio="none">
              <defs>
                <linearGradient id="journeyLineGradient" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="#77b7e6" />
                  <stop offset="48%" stopColor="#2563a6" />
                  <stop offset="100%" stopColor="#0d3b66" />
                </linearGradient>
              </defs>
              <path
                className="lp-journey-line-track"
                d="M50 0 C68 84 32 148 50 230 C72 336 30 416 50 520 C70 624 34 704 50 790 C66 884 42 938 50 1000"
                pathLength="1"
              />
              <path
                className="lp-journey-line-progress"
                d="M50 0 C68 84 32 148 50 230 C72 336 30 416 50 520 C70 624 34 704 50 790 C66 884 42 938 50 1000"
                pathLength="1"
              />
            </svg>
          </div>
          {JOURNEY_STAGES.map((stage, index) => (
            <article
              className={`lp-stage-copy is-${stage.id} ${activeStage === stage.id ? 'is-active' : ''} ${visibleStages.has(stage.id) ? 'has-entered' : ''}`}
              data-stage={stage.id}
              key={stage.id}
              ref={(element) => {
                stageRefs.current[index] = element
              }}
            >
              <span className="lp-stage-sprout" aria-hidden="true">
                <span className="lp-stage-stem" />
                <span className="lp-stage-node" />
              </span>
              <span>{stage.step}</span>
              <p className="lp-eyebrow">{stage.eyebrow}</p>
              <h3>{stage.title}</h3>
              <p>{stage.body}</p>
              <ul>
                {stage.bullets.map((bullet) => (
                  <li key={bullet}>{bullet}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
        <div className="lp-sticky-visual">
          <JourneyVisual activeStage={activeStage} />
        </div>
      </div>
    </section>
  )
}

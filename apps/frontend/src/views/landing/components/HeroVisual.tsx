import { ParticleFlow } from './ParticleFlow'

export function HeroVisual() {
  return (
    <div className="lp-hero-visual" aria-label="Visa evidence journey preview">
      <ParticleFlow activeStage="facts" />
      <div className="lp-orbit">
        <span className="lp-orbit-line" />
        <div className="lp-orbit-node node-a">
          <strong>Facts</strong>
          <em>route context</em>
        </div>
        <div className="lp-orbit-node node-b">
          <strong>Policy</strong>
          <em>source linked</em>
        </div>
        <div className="lp-orbit-node node-c">
          <strong>Evidence</strong>
          <em>checklist</em>
        </div>
        <div className="lp-orbit-node node-d">
          <strong>Review</strong>
          <em>reliability</em>
        </div>
      </div>
      <div className="lp-floating-answer">
        <span>Question</span>
        <strong>How do I prove maintenance funds?</strong>
        <p>Answer prepared with citations, missing facts, and evidence actions.</p>
        <div className="lp-answer-stream" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
      </div>
    </div>
  )
}

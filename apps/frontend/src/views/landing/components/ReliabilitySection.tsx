import { REVIEW_CHECKS } from '../landingContent'

export function ReliabilitySection() {
  return (
    <section className="lp-reliability" id="reliability" aria-labelledby="reliability-title">
      <div className="lp-reliability-copy">
        <p className="lp-eyebrow">Before relying on an answer</p>
        <h2 id="reliability-title">Reliability is visible, not hidden behind the chat.</h2>
        <p>
          Veridex keeps source coverage, missing facts, and unsupported claims close to the answer so users can decide what is ready and what still needs evidence.
        </p>
      </div>
      <div className="lp-review-panel">
        {REVIEW_CHECKS.map((check) => (
          <div className={`lp-check tone-${check.tone}`} key={check.label}>
            <strong>{check.value}</strong>
            <span>{check.label}</span>
          </div>
        ))}
      </div>
    </section>
  )
}

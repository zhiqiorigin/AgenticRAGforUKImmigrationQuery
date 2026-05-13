import { Link } from 'react-router-dom'
import { TRUST_SIGNALS } from '../landingContent'
import { HeroVisual } from './HeroVisual'

export function HeroSection() {
  return (
    <header className="lp-hero">
      <section className="lp-hero-copy">
        <p className="lp-eyebrow">AI policy evidence workspace</p>
        <h1>UK visa evidence, policy answers, and review in one guided workspace.</h1>
        <p className="lp-lede">
          Veridex helps applicants turn route facts, GOV.UK policy references, and required materials into a structured case workspace.
        </p>
        <div className="lp-actions">
          <Link className="lp-button primary" to="/workspace/overview">Start your case</Link>
          <Link className="lp-button secondary" to="/workspace/assistant">Ask a visa question</Link>
        </div>
        <div className="lp-trust-row" aria-label="Trust signals">
          {TRUST_SIGNALS.map((signal) => (
            <span key={signal}>{signal}</span>
          ))}
        </div>
      </section>
      <HeroVisual />
    </header>
  )
}

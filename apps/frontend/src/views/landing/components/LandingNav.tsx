import { Link } from 'react-router-dom'

export function LandingNav({ isScrolled }: { isScrolled: boolean }) {
  return (
    <nav className={`lp-nav ${isScrolled ? 'is-scrolled' : ''}`} aria-label="Public navigation">
      <Link className="lp-brand" to="/">
        <span>V</span>
        <span className="lp-brand-copy">
          <strong>Veridex</strong>
          <em>UK Visa Evidence Assistant</em>
        </span>
      </Link>

      <div className="lp-nav-primary" aria-label="Primary navigation">
        <a href="#journey">Journey</a>
        <a href="#routes">Routes</a>
        <a href="#reliability">Reliability</a>
      </div>

      <div className="lp-local-actions">
        <Link className="lp-nav-question" to="/workspace/assistant">Ask</Link>
        <Link className="lp-nav-cta" to="/workspace/overview">Enter workspace</Link>
      </div>
    </nav>
  )
}

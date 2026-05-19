import { Link } from 'react-router-dom'
import { memoraLogoMark } from '../../../assets'

export function LandingNav({ isScrolled }: { isScrolled: boolean }) {
  return (
    <nav className={`lp-nav ${isScrolled ? 'is-scrolled' : ''}`} aria-label="Public navigation">
      <Link className="lp-brand" to="/">
        <img className="lp-brand-mark" src={memoraLogoMark} alt="" aria-hidden="true" />
        <span className="lp-brand-copy">
          <strong>Memora</strong>
          <em>UK Visa Compass</em>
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

import { Link } from 'react-router-dom'
import { ROUTES } from '../landingContent'

export function RouteSection() {
  return (
    <section className="lp-routes" id="routes" aria-labelledby="routes-title">
      <div>
        <p className="lp-eyebrow">Choose the route context</p>
        <h2 id="routes-title">Start from the visa path, then build the evidence file.</h2>
      </div>
      <div className="lp-route-grid">
        {ROUTES.map((route) => (
          <Link className="lp-route-card" to="/workspace/overview" key={route.name}>
            <span>{route.meta}</span>
            <strong>{route.name}</strong>
            <em>{route.detail}</em>
          </Link>
        ))}
      </div>
    </section>
  )
}

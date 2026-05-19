import { Link } from 'react-router-dom'
import { memoraLogoMark } from '../../../assets'
import BubbleMenu, { type MenuItem } from './BubbleMenu'
import { HeroVisual } from './HeroVisual'

const TRUST_BUBBLE_ITEMS: MenuItem[] = [
  {
    label: 'GOV.UK source tracking',
    href: '#reliability',
    ariaLabel: 'GOV.UK source tracking',
    rotation: -4,
    hoverStyles: { bgColor: '#dbeafe', textColor: '#0d3b66' },
  },
  {
    label: 'Bilingual explanation',
    href: '#journey',
    ariaLabel: 'Bilingual explanation',
    rotation: 5,
    hoverStyles: { bgColor: '#c7e7fb', textColor: '#102a44' },
  },
  {
    label: 'Unsupported claim checks',
    href: '#reliability',
    ariaLabel: 'Unsupported claim checks',
    rotation: -6,
    hoverStyles: { bgColor: '#f5d6ce', textColor: '#6f2f24' },
  },
]

export function HeroSection() {
  return (
    <header className="lp-hero">
      <section className="lp-hero-copy">
        <h1>UK visa evidence, policy answers, and review in one guided workspace.</h1>
        <p className="lp-lede">
          Veridex helps applicants turn route facts, GOV.UK policy references, and required materials into a structured case workspace.
        </p>
        <div className="lp-actions">
          <Link className="lp-button primary" to="/workspace/overview">Start your case</Link>
          <Link className="lp-button secondary" to="/workspace/assistant">Ask a visa question</Link>
        </div>
        <div className="lp-trust-row" aria-label="Trust signals">
          <BubbleMenu
            className="lp-trust-bubble-menu"
            logo={<img src={memoraLogoMark} alt="" aria-hidden="true" />}
            items={TRUST_BUBBLE_ITEMS}
            menuAriaLabel="Open trust signals"
            menuBg="rgba(251, 253, 255, 0.9)"
            menuContentColor="#0d3b66"
            defaultOpen
            showControls={false}
            animationDuration={0.42}
            staggerDelay={0.09}
          />
        </div>
      </section>
      <HeroVisual />
    </header>
  )
}

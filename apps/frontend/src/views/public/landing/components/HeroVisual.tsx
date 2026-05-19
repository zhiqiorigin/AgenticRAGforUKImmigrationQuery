import { paperPlanePathIcon, ukLandmarkShieldIllustration } from '../../../../assets'

export function HeroVisual() {
  return (
    <div className="lp-hero-visual" aria-label="英国签证与伦敦地标插画">
      <div className="lp-hero-visual-ribbon" aria-hidden="true" />
      <img className="lp-hero-plane" src={paperPlanePathIcon} alt="" aria-hidden="true" />
      <img className="lp-hero-illustration" src={ukLandmarkShieldIllustration} alt="" aria-hidden="true" />
    </div>
  )
}

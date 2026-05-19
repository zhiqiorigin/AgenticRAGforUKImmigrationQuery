import { Link } from 'react-router-dom'
import { checkBadgeIcon } from '../../../../assets'
import { HeroVisual } from './HeroVisual'

const HERO_POINTS = ['精准评估成功率', '定制化方案规划', '专业顾问支持', '全程合规保障']

export function HeroSection() {
  return (
    <header className="lp-hero-shell">
      <section className="lp-hero">
        <div className="lp-hero-copy">
          <p className="lp-kicker">专业护航 · 成就您的</p>
          <h1>
            <span>英国签证与</span>
            <span>移民之路</span>
          </h1>
          <p className="lp-lede">
            AI 智能评估 + 专业顾问团队
          </p>
          <div className="lp-hero-points" aria-label="服务优势">
            {HERO_POINTS.map((point) => (
              <span key={point}>
                <img src={checkBadgeIcon} alt="" aria-hidden="true" />
                {point}
              </span>
            ))}
          </div>
          <div className="lp-actions">
            <Link className="lp-button primary" to="/workspace/overview">
              进入工作台
              <span aria-hidden="true">→</span>
            </Link>
          </div>
          <p className="lp-hero-note">免费评估</p>
        </div>
        <HeroVisual />
      </section>
    </header>
  )
}

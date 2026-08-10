import { usePortalStore } from '../portal.store'
import { Link } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../../../../assets'
import { useActAnimation } from '../hooks/useActAnimation'

const STATS = [
  { value: '12', label: '覆盖签证类别' },
  { value: '500+', label: 'GOV.UK 官方来源' },
]

export function ArrivalOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const visible = progress >= 0.92
  const { shouldRender, animClass, cardClass } = useActAnimation(visible)
  if (!shouldRender) return null

  return (
    <section className="portal-section" style={{ justifyContent: 'center', alignItems: 'flex-start', paddingTop: '20vh' }}>
      <div className="portal-section-inner" style={{ textAlign: 'center' }}>
        <p className={animClass} style={{ color: 'var(--primary)', fontSize: 11, fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', margin: 0 }}>Your Journey Begins</p>
        <h2 className={`${animClass} portal-stagger-1`}
          style={{ color: 'var(--ink)', fontSize: 'clamp(28px, 4.5vw, 48px)', fontWeight: 700, margin: '6px 0 0' }}>
          你的签证之路，即将启程
        </h2>

        <div className="portal-arrival-ctas">
          {[
            { to: '/workspace/application', icon: '🚀', title: '开始我的申请', desc: '创建免费工作区，开始准备签证材料', delay: 'portal-stagger-2' },
            { to: '/workspace/assistant', icon: '💬', title: '先问一个政策问题', desc: '用自然语言询问英国签证政策', delay: 'portal-stagger-3' },
            { to: '/cases', icon: '📚', title: '浏览更多案例', desc: '了解其他人如何成功申请英国签证', delay: 'portal-stagger-4' },
          ].map((card) => (
            <Link key={card.to} to={card.to} className={`portal-cta-card ${cardClass} ${card.delay}`}>
              <span style={{ fontSize: 26, display: 'block', marginBottom: 8 }}>{card.icon}</span>
              <h3>{card.title}</h3>
              <p>{card.desc}</p>
            </Link>
          ))}
        </div>

        <div className={`portal-stats-bar ${animClass} portal-stagger-5`}>
          {STATS.map((stat) => (
            <div key={stat.label} className="portal-stats-bar-item">
              <span className="portal-stats-bar-value">{stat.value}</span>
              <span className="portal-stats-bar-label">{stat.label}</span>
            </div>
          ))}
        </div>

        <footer style={{
          marginTop: 40, paddingTop: 20, paddingBottom: 16,
          borderTop: '1px solid rgba(0,0,0,0.06)',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <img src={ukvisacompassLogoMark} alt="" style={{ width: 24, height: 24 }} />
            <strong style={{ color: 'var(--ink)', fontSize: 14, fontWeight: 700 }}>UKVisaCompass</strong>
            <span style={{
              fontSize: 10, fontWeight: 600, color: 'var(--muted)',
              background: 'rgba(0,0,0,0.04)', padding: '3px 8px', borderRadius: 999,
            }}>Independent Information Service</span>
          </div>
          <nav style={{ display: 'flex', gap: 24 }}>
            <Link to="/about" className="portal-footer-link">About</Link>
            <Link to="/services" className="portal-footer-link">Visa Routes</Link>
            <Link to="/workspace/policies" className="portal-footer-link">Policies</Link>
          </nav>
          <p style={{ color: 'var(--muted)', fontSize: 11, margin: 0, opacity: 0.6 }}>© 2026 UKVisaCompass</p>
        </footer>
      </div>
    </section>
  )
}

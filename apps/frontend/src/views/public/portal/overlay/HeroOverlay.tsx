import { usePortalStore } from '../portal.store'
import { Link } from 'react-router-dom'
import { useActAnimation } from '../hooks/useActAnimation'

function FloatingEmoji({ emoji, x, y, delay, size, progress }: { emoji: string; x: number; y: number; delay: number; size: number; progress: number }) {
  return (
    <span style={{
      position: 'absolute', left: `${x}%`, top: `${y + progress * 8}%`,
      fontSize: size,
      animation: `portal-float ${3 + delay}s ease-in-out ${delay}s infinite`,
      opacity: 0.12 + progress * 0.1,
      pointerEvents: 'none', userSelect: 'none',
      transform: `rotate(${progress * 20}deg)`,
    }}>
      {emoji}
    </span>
  )
}

export function HeroOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const visible = progress < 0.16
  const { shouldRender, phase, animClass } = useActAnimation(visible)
  if (!shouldRender) return null

  const headlineClass = phase === 'exiting' ? 'portal-animate-out--hero' : `portal-animate-in portal-stagger-1`
  const heroProgress = Math.min(1, progress / 0.18)
  // Elements drift apart as user scrolls
  const driftX = heroProgress * 40
  const driftOpacity = 1 - heroProgress * 0.6

  return (
    <section className="portal-section portal-hero" style={{ overflow: 'hidden' }}>
      {/* Floating emojis */}
      <FloatingEmoji emoji="🇬🇧" x={8} y={15} delay={0} size={40} progress={heroProgress} />
      <FloatingEmoji emoji="✈️" x={85} y={12} delay={1.2} size={36} progress={heroProgress} />
      <FloatingEmoji emoji="🎓" x={12} y={68} delay={2.4} size={32} progress={heroProgress} />
      <FloatingEmoji emoji="🏰" x={80} y={72} delay={0.8} size={38} progress={heroProgress} />
      <FloatingEmoji emoji="📋" x={92} y={42} delay={1.8} size={28} progress={heroProgress} />
      <FloatingEmoji emoji="💂" x={5} y={40} delay={3.0} size={34} progress={heroProgress} />
      <FloatingEmoji emoji="☂️" x={70} y={82} delay={2.0} size={30} progress={heroProgress} />

      <div className="portal-section-inner">
        {/* Eyebrow — drifts left */}
        <p className={`portal-eyebrow ${animClass}`}
          style={{ transform: `translateX(${-driftX * 0.3}px)`, opacity: driftOpacity }}>
          UK Visa & Immigration AI Assistant
        </p>

        {/* Headline — drifts left with dissolve on exit */}
        <h1 className={`portal-headline ${headlineClass}`}
          style={{ marginTop: 14, marginBottom: 0, transform: `translateX(${-driftX * 0.5}px)`, opacity: driftOpacity }}>
          你的英国签证之路<br /><span className="portal-headline-light">从这里开始</span>
        </h1>

        {/* Subtitle — drifts right */}
        <p className={`portal-subtitle ${animClass} portal-stagger-2`}
          style={{ transform: `translateX(${driftX * 0.3}px)`, opacity: driftOpacity }}>
          基于 GOV.UK 官方来源的 AI 签证准备工具<br />
          从政策理解到材料准备，全程辅助
        </p>

        {/* CTA buttons — slight upward drift */}
        <div className={`portal-hero-actions ${animClass} portal-stagger-3`}
          style={{ transform: `translateY(${-heroProgress * 15}px)`, opacity: driftOpacity }}>
          <Link to="/workspace/application" className="portal-btn portal-btn--primary"
            style={{
              animation: heroProgress < 0.3 ? 'portal-pulse-btn 2s ease-in-out 3' : undefined,
            }}>
            开始免费评估
          </Link>
          <Link to="/workspace/assistant" className="portal-btn portal-btn--secondary">
            先问一个政策问题
          </Link>
        </div>

        {/* Decorative visa journey mini timeline */}
        <div className={animClass} style={{
          display: 'flex', gap: 24, justifyContent: 'center', marginTop: 16,
          opacity: driftOpacity * 0.8,
        }}>
          {[
            { icon: '💬', label: 'AI 对话' },
            { icon: '📋', label: '自动填表' },
            { icon: '📄', label: '材料验证' },
            { icon: '✈️', label: '提交申请' },
          ].map((item, i) => (
            <div key={item.label} style={{
              display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6,
              opacity: heroProgress > i * 0.15 ? 0.7 : 0.2,
              transition: 'opacity 500ms ease',
            }}>
              <span style={{ fontSize: 22 }}>{item.icon}</span>
              <span style={{ fontSize: 11, color: 'var(--muted)', fontWeight: 600 }}>{item.label}</span>
            </div>
          ))}
        </div>

        {/* Scroll hint */}
        <div className={animClass} style={{
          marginTop: 10,
          opacity: heroProgress < 0.15 ? 0.7 : Math.max(0, 0.7 - heroProgress * 3),
          transition: 'opacity 300ms ease',
        }}>
          <p style={{ fontSize: 12, color: 'var(--muted)', margin: '0 0 4px', fontWeight: 600 }}>
            向下滚动，开启你的签证之旅
          </p>
          <span style={{
            display: 'inline-block', fontSize: 18,
            animation: 'portal-bounce-down 1.5s ease-in-out infinite',
          }}>↓</span>
        </div>
      </div>
    </section>
  )
}

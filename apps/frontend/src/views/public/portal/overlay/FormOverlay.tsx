import { usePortalStore } from '../portal.store'
import { INITIAL_FORM_FIELDS } from '../data/form-fields'
import { useActAnimation } from '../hooks/useActAnimation'

const COLORS = ['#4dabf7', '#f06595', '#ffd43b', '#69db7c', '#da77f2', '#ff922b']
const PLACEHOLDERS: Record<string, string> = {
  fullName: 'Wang Xiao Ming', dob: '15/03/1998', nationality: 'Chinese',
  passportNumber: 'E12345678', passportExpiry: '20/06/2028',
  visaType: 'Student (Tier 4)', casNumber: 'E20-XXXX-XXXX',
  courseTitle: 'MSc Computer Science', institution: 'University of Manchester',
  courseStartDate: '22/09/2026', courseEndDate: '21/09/2027',
  intendedArrival: '10/09/2026', maintenanceFunds: '£12,006',
  tuitionPaid: '£26,500', sponsorName: 'Self-funded',
  hasEnglishTest: 'IELTS 7.0', hasTbTest: 'Not required', hasAtas: 'Not applicable',
}

/** Progress bar component — colorful animated bar */
function ProgressBar({ pct }: { pct: number }) {
  return (
    <div style={{ width: '100%', height: 12, borderRadius: 6, background: '#e8ecf2', overflow: 'hidden', marginTop: 16 }}>
      <div style={{
        height: '100%', borderRadius: 6,
        background: `linear-gradient(90deg, #4dabf7, #da77f2, #ffd43b)`,
        backgroundSize: '200% 100%',
        animation: 'shimmer 2s linear infinite',
        width: `${pct}%`,
        transition: 'width 600ms cubic-bezier(0.16, 1, 0.3, 1)',
      }} />
    </div>
  )
}

export function FormOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const visible = progress >= 0.38 && progress < 0.58
  const { shouldRender, animClass } = useActAnimation(visible)
  if (!shouldRender) return null

  const visibleFields = INITIAL_FORM_FIELDS.slice(0, 12) // show first 12 fields
  const total = visibleFields.length
  const actProgress = Math.max(0, Math.min(1, (progress - 0.38) / 0.14)) // fill faster: 0.38→0.52
  const filledCount = Math.min(total, Math.floor(actProgress * total))
  const percent = Math.round((filledCount / total) * 100)

  return (
    <section className="portal-section">
      <div className="portal-section-inner">
        {/* Fun header */}
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <span style={{ fontSize: 48, display: 'block', marginBottom: 8 }}>🤖✍️</span>
          <p className={`portal-eyebrow ${animClass}`} style={{ color: '#da77f2' }}>Magic Form Filling</p>
          <h2 className={`${animClass} portal-stagger-1`}
            style={{ color: 'var(--ink)', fontSize: 'clamp(26px, 4vw, 42px)', fontWeight: 800, margin: '4px 0 0' }}>
            AI 正在帮你填表
          </h2>
        </div>

        {/* Progress bar */}
        <div className={animClass} style={{ maxWidth: 500, margin: '0 auto 28px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, fontWeight: 700, color: 'var(--muted)' }}>
            <span>{percent}% 完成</span>
            <span>{filledCount}/{total} 字段</span>
          </div>
          <ProgressBar pct={percent} />
        </div>

        {/* Form fields grid — colorful cards */}
        <div className={animClass} style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: 10,
          maxWidth: 800,
          margin: '0 auto',
        }}>
          {visibleFields.map((field, i) => {
            const isFilled = i < filledCount
            const color = COLORS[i % COLORS.length]
            return (
              <div key={field.id} style={{
                padding: '12px 14px',
                borderRadius: 12,
                background: isFilled ? `${color}15` : '#f8f9fb',
                border: isFilled ? `1.5px solid ${color}40` : '1.5px solid #e8ecf2',
                opacity: i <= filledCount ? 1 : i <= filledCount + 2 ? 0.5 : 0.2,
                transform: isFilled ? 'scale(1)' : 'scale(0.97)',
                transition: 'all 400ms ease',
                position: 'relative',
                overflow: 'hidden',
              }}>
                {/* Colorful left accent when filled */}
                {isFilled && (
                  <div style={{
                    position: 'absolute', left: 0, top: 0, bottom: 0, width: 3,
                    background: color, borderRadius: '0 2px 2px 0',
                  }} />
                )}
                <div style={{
                  fontSize: 9, fontWeight: 800, textTransform: 'uppercase',
                  color: isFilled ? color : '#c0c8d4',
                  marginBottom: 4, letterSpacing: '0.03em',
                }}>
                  {field.label}
                </div>
                <div style={{
                  fontSize: 13, fontWeight: 700, minHeight: 18,
                  color: isFilled ? '#172033' : '#d4d8e0',
                }}>
                  {isFilled ? (
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                      {field.value || PLACEHOLDERS[field.id] || '—'}
                      <span style={{ fontSize: 10, color }}>✓</span>
                    </span>
                  ) : (
                    <span style={{
                      display: 'inline-block', width: '60%', height: 10,
                      borderRadius: 3, background: '#e8ecf2',
                    }} />
                  )}
                </div>
              </div>
            )
          })}
        </div>

        {/* Bottom fun note */}
        <p className={`${animClass} portal-stagger-3`} style={{
          textAlign: 'center', marginTop: 24,
          color: 'var(--muted)', fontSize: 13, fontWeight: 600,
        }}>
          🪄 AI 从你的对话中提取信息，自动填入表格
        </p>
      </div>
    </section>
  )
}

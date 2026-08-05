import { usePortalStore } from '../portal.store'
import { DIALOGUE_SEQUENCE } from '../data/dialogue-turns'
import { useActAnimation } from '../hooks/useActAnimation'

export function DialogueOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const visible = progress >= 0.18 && progress < 0.36
  const { shouldRender, animClass } = useActAnimation(visible)
  if (!shouldRender) return null

  const actProgress = Math.max(0, Math.min(1, (progress - 0.18) / 0.20))
  const turnIndex = Math.min(DIALOGUE_SEQUENCE.length - 1, Math.floor(actProgress * DIALOGUE_SEQUENCE.length))
  const turnFraction = (actProgress * DIALOGUE_SEQUENCE.length) % 1
  const charProgress = Math.min(1, turnFraction * 3)
  const turn = DIALOGUE_SEQUENCE[turnIndex]
  const stepNumber = Math.min(3, Math.floor(actProgress * 3.5) + 1)

  return (
    <section className="portal-section">
      <div className="portal-section-inner" style={{ maxWidth: 'min(960px, calc(100% - 48px))' }}>
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <p className={`portal-eyebrow ${animClass}`}>How It Works</p>
          <h2 className={`${animClass} portal-stagger-1`}
            style={{ color: 'var(--ink)', fontSize: 'clamp(26px, 3.5vw, 40px)', fontWeight: 700, margin: '6px 0 0' }}>
            AI 对话式签证准备
          </h2>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr', gap: 40, alignItems: 'center' }}>
          {/* Left: Step indicator */}
          <div className={animClass}>
            {[
              { num: '01', label: '了解你的情况', desc: 'AI 通过对话了解你的国籍、目的和时间安排' },
              { num: '02', label: '检索政策依据', desc: '系统检索 GOV.UK 页面，标注关键条件与例外' },
              { num: '03', label: '生成材料清单', desc: '把结论转成申请事实、材料任务和准备进度' },
            ].map((step, i) => {
              const isActive = i + 1 === stepNumber
              const isDone = i + 1 < stepNumber
              return (
                <div key={step.num} style={{
                  display: 'flex', gap: 16, alignItems: 'flex-start', padding: '16px 0',
                  opacity: isActive || isDone ? 1 : 0.35, transition: 'opacity 400ms ease',
                }}>
                  <div style={{
                    width: 44, height: 44, borderRadius: '50%', display: 'grid', placeItems: 'center',
                    flexShrink: 0, fontSize: 15, fontWeight: 800,
                    background: isDone ? 'linear-gradient(135deg, #22c55e, #4ade80)'
                      : isActive ? 'linear-gradient(135deg, #0b63ce, #4dabf7)' : '#e8ecf2',
                    color: isDone || isActive ? '#fff' : '#94a3b8',
                    boxShadow: isActive ? '0 0 0 4px rgba(11,99,206,0.12)' : undefined,
                    transition: 'all 500ms ease',
                  }}>{isDone ? '✓' : step.num}</div>
                  <div>
                    <p style={{ margin: 0, fontSize: 17, fontWeight: 700,
                      color: isActive ? '#0b63ce' : isDone ? '#15803d' : '#5c6878', transition: 'color 400ms ease' }}>
                      {step.label}
                    </p>
                    <p style={{ margin: '4px 0 0', color: '#94a3b8', fontSize: 13, lineHeight: 1.5 }}>{step.desc}</p>
                  </div>
                </div>
              )
            })}
          </div>

          {/* Right: Safari browser window */}
          <div className={`${animClass} portal-stagger-1`}>
            <div style={{
              borderRadius: 10, overflow: 'hidden', border: '1px solid rgba(0,0,0,0.08)',
              boxShadow: '0 8px 40px rgba(0,0,0,0.08)', background: '#fff',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 14px', background: '#f0f0f2', borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
                <span style={{ width: 11, height: 11, borderRadius: '50%', background: '#ee5a5a' }} />
                <span style={{ width: 11, height: 11, borderRadius: '50%', background: '#f0bd4a' }} />
                <span style={{ width: 11, height: 11, borderRadius: '50%', background: '#5eca45' }} />
                <div style={{ flex: 1, margin: '0 8px', height: 24, borderRadius: 5, background: '#e4e4e6', display: 'flex', alignItems: 'center', padding: '0 10px', fontSize: 11, color: '#8e8e93' }}>
                  <span style={{ marginRight: 4 }}>🔒</span> app.ukvisacompass.com/assistant
                </div>
              </div>
              <div style={{ padding: '16px 18px', minHeight: 280 }}>
                {turn.speaker === 'ai' && (
                  <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <div style={{ width: 30, height: 30, borderRadius: '50%', background: 'linear-gradient(135deg, #0b63ce, #4dabf7)', display: 'grid', placeItems: 'center', flexShrink: 0, color: '#fff', fontSize: 12, fontWeight: 700 }}>AI</div>
                    <div style={{ background: '#f2f4f7', borderRadius: '12px 12px 12px 3px', padding: '10px 14px', maxWidth: '82%' }}>
                      <p style={{ margin: 0, color: '#172033', fontSize: 13.5, lineHeight: 1.55 }}>
                        {turn.text.slice(0, Math.floor(turn.text.length * charProgress))}
                        {charProgress < 1 && <span style={{ animation: 'blink 1s step-end infinite', color: '#0b63ce' }}>|</span>}
                      </p>
                    </div>
                  </div>
                )}
                {turn.speaker === 'user' && (
                  <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start', justifyContent: 'flex-end' }}>
                    <div style={{ background: '#0b63ce', borderRadius: '12px 12px 3px 12px', padding: '10px 14px', maxWidth: '70%' }}>
                      <p style={{ margin: 0, color: '#fff', fontSize: 13.5, lineHeight: 1.5 }}>{turn.text}</p>
                    </div>
                    <div style={{ width: 30, height: 30, borderRadius: '50%', background: '#e4e6ea', display: 'grid', placeItems: 'center', flexShrink: 0, color: '#5c6878', fontSize: 12, fontWeight: 700 }}>U</div>
                  </div>
                )}
                {turn.options && charProgress > 0.7 && (
                  <div style={{ marginTop: 14, marginLeft: 40, padding: '10px 14px', borderRadius: 10, background: '#f8f9fb', border: '1px solid #e8eaef' }}>
                    <p style={{ margin: '0 0 6px', fontSize: 11, color: '#94a3b8', fontWeight: 600 }}>Select an option:</p>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                      {turn.options.map((opt) => <span key={opt} style={{ padding: '6px 12px', borderRadius: 6, border: '1px solid #d2dce7', background: '#fff', color: '#172033', fontSize: 12.5, fontWeight: 600 }}>{opt}</span>)}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

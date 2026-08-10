import { usePortalStore } from '../portal.store'
import { useActAnimation } from '../hooks/useActAnimation'

const CHECK_ITEMS = ['个人信息确认', '签证类别确认', '支持材料确认', '费用信息确认']

export function SubmitOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const isSubmitted = usePortalStore((s) => s.isSubmitted)
  const triggerSubmit = usePortalStore((s) => s.triggerSubmit)

  const visible = progress >= 0.75 && progress < 0.92
  const { shouldRender, phase, animClass } = useActAnimation(visible)
  if (!shouldRender) return null

  const actProgress = Math.max(0, Math.min(1, (progress - 0.75) / 0.07)) // checklist fills in first 0.07
  const isExiting = phase === 'exiting'

  if (visible && progress >= 0.80 && !isSubmitted) {
    setTimeout(() => triggerSubmit(), 0)
  }

  // Vignette flight: 0.80→0.92 (0.12 range, slow)
  const flightProgress = isSubmitted
    ? Math.min(1, Math.max(0, (progress - 0.80) / 0.12))
    : 0

  return (
    <section className="portal-section" style={{ overflow: 'hidden', ...(isExiting ? { transition: 'opacity 400ms ease', opacity: 0 } : {}) }}>
      {/* Corner watermarks — larger, more visible */}
      <div style={{
        position: 'absolute', top: '6%', right: '4%',
        width: 90, height: 90, borderRadius: '50%',
        border: '2.5px solid rgba(11,46,89,0.15)',
        opacity: 0.5, pointerEvents: 'none',
      }}>
        <div style={{
          position: 'absolute', inset: 8, borderRadius: '50%',
          border: '2px solid rgba(11,46,89,0.1)',
        }} />
        <span style={{
          position: 'absolute', top: '50%', left: '50%',
          transform: 'translate(-50%, -50%) rotate(-15deg)',
          fontSize: 12, fontWeight: 900, color: 'rgba(11,46,89,0.18)',
          letterSpacing: '0.1em', whiteSpace: 'nowrap',
        }}>APPROVED</span>
      </div>
      <div style={{
        position: 'absolute', bottom: '8%', left: '3%',
        width: 70, height: 70, borderRadius: '50%',
        border: '2.5px solid rgba(11,46,89,0.12)',
        opacity: 0.45, pointerEvents: 'none',
      }}>
        <span style={{
          position: 'absolute', top: '50%', left: '50%',
          transform: 'translate(-50%, -50%) rotate(10deg)',
          fontSize: 11, fontWeight: 900, color: 'rgba(11,46,89,0.15)',
          letterSpacing: '0.08em',
        }}>UKVI</span>
      </div>

      {/* Decorative edge accents */}
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: 'linear-gradient(90deg, transparent, rgba(11,99,206,0.12), rgba(34,197,94,0.12), transparent)', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: 3, background: 'linear-gradient(90deg, transparent, rgba(34,197,94,0.12), rgba(11,99,206,0.12), transparent)', pointerEvents: 'none' }} />

      {/* Visa-themed stamp decorations */}
      {[
        { text: 'ENTRY', x: 8, y: 12, color: 'rgba(34,197,94,0.2)', rotate: -8, size: 12 },
        { text: 'UK 2026', x: 85, y: 15, color: 'rgba(11,99,206,0.18)', rotate: 6, size: 11 },
        { text: 'VISIT', x: 5, y: 55, color: 'rgba(218,119,242,0.18)', rotate: -12, size: 11 },
        { text: 'STUDY', x: 90, y: 50, color: 'rgba(11,99,206,0.16)', rotate: 8, size: 11 },
        { text: 'VALID', x: 10, y: 80, color: 'rgba(34,197,94,0.2)', rotate: -5, size: 12 },
        { text: 'APPROVED', x: 86, y: 78, color: 'rgba(34,197,94,0.22)', rotate: 10, size: 10 },
      ].map((stamp, i) => (
        <div key={i} style={{
          position: 'absolute', left: `${stamp.x}%`, top: `${stamp.y}%`,
          transform: `rotate(${stamp.rotate}deg)`,
          border: `2px solid ${stamp.color}`,
          borderRadius: 6, padding: '4px 10px',
          opacity: 0.5,
          pointerEvents: 'none', userSelect: 'none',
          animation: `portal-float ${3 + i * 0.5}s ease-in-out ${i * 0.3}s infinite`,
        }}>
          <span style={{
            fontSize: stamp.size, fontWeight: 900, color: stamp.color,
            letterSpacing: '0.12em', whiteSpace: 'nowrap',
          }}>{stamp.text}</span>
        </div>
      ))}

      {/* Floating emojis */}
      {[
        ['🇬🇧', 18, 5, 32], ['👑', 78, 6, 28], ['📜', 55, 85, 26], ['✈️', 25, 88, 28],
        ['🏛️', 70, 90, 24], ['🎓', 42, 4, 22], ['🔒', 90, 35, 24], ['✅', 6, 38, 26],
      ].map(([emoji, x, y, size], i) => (
        <span key={i} style={{
          position: 'absolute', left: `${x}%`, top: `${y}%`,
          fontSize: `${size}px`,
          opacity: 0.3,
          animation: `portal-float ${3 + i * 0.6}s ease-in-out ${i * 0.3}s infinite`,
          pointerEvents: 'none', userSelect: 'none',
        }}>{emoji}</span>
      ))}

      <div className="portal-section-inner" style={{ textAlign: 'center', maxWidth: 'min(900px, calc(100% - 48px))' }}>
        {!isSubmitted ? (
          <>
            <p className={`portal-eyebrow ${animClass}`}>Final Review</p>
            <h2 className={`${animClass} portal-stagger-1`}
              style={{ color: 'var(--ink)', fontSize: 'clamp(26px, 4vw, 42px)', fontWeight: 700, margin: '6px 0 28px' }}>
              确认无误，提交申请
            </h2>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 36, alignItems: 'center' }}>
              {/* Checklist with pulse animation */}
              <div>
                <div className={`portal-submit-check ${animClass} portal-stagger-2`}
                  style={{
                    background: actProgress > 0.5 ? 'rgba(240,253,244,0.4)' : 'transparent',
                    border: actProgress > 0.5 ? '1.5px solid rgba(34,197,94,0.2)' : '1.5px solid transparent',
                    borderRadius: 14, padding: '18px 22px', transition: 'all 600ms ease',
                  }}>
                  {CHECK_ITEMS.map((item, i) => {
                    const checked = i <= Math.floor(actProgress * 5)
                    return (
                      <div key={item} className="portal-submit-item"
                        style={{
                          opacity: checked ? 1 : 0.3,
                          color: checked ? '#15803d' : 'var(--ink)',
                          transition: 'all 500ms ease',
                          padding: '8px 0',
                        }}>
                        <span className="portal-submit-check-mark"
                          style={{
                            background: checked ? 'rgba(34,197,94,0.2)' : 'rgba(0,0,0,0.04)',
                            color: checked ? '#15803d' : 'var(--muted)',
                            boxShadow: checked ? '0 0 0 3px rgba(34,197,94,0.15)' : undefined,
                            transform: checked ? 'scale(1.1)' : 'scale(1)',
                            transition: 'all 400ms cubic-bezier(0.16, 1, 0.3, 1)',
                            animation: checked ? 'portal-pulse-check 0.6s cubic-bezier(0.16, 1, 0.3, 1)' : undefined,
                          }}>
                          {checked ? '✓' : ''}
                        </span>
                        {item}
                      </div>
                    )
                  })}
                </div>

                <div className={`${animClass} portal-stagger-3`} style={{ marginTop: 22 }}>
                  <button className="portal-btn portal-btn--primary"
                    onClick={triggerSubmit}
                    style={{
                      fontSize: 17, padding: '14px 44px', minHeight: 54,
                      animation: actProgress > 0.8 ? 'portal-pulse-btn 1.5s ease-in-out infinite' : undefined,
                    }}>
                    提交申请
                  </button>
                </div>
              </div>

              {/* Pre-submit mini passport preview */}
              <div className={`${animClass} portal-stagger-2`}
                style={{
                  background: 'rgba(255,255,255,0.6)',
                  border: '1.5px solid rgba(0,0,0,0.06)',
                  borderRadius: 16, padding: 28,
                  display: 'flex', flexDirection: 'column', alignItems: 'center',
                  opacity: actProgress > 0.4 ? 0.7 : 0.3,
                  transition: 'opacity 600ms ease',
                }}>
                <span style={{ fontSize: 48, marginBottom: 8 }}>📋</span>
                <p style={{ color: 'var(--muted)', fontSize: 13, fontWeight: 600, margin: 0 }}>
                  {actProgress < 0.5 ? '检查申请信息...' : actProgress < 0.9 ? '所有项目已确认 ✓' : '准备提交中...'}
                </p>
              </div>
            </div>
          </>
        ) : (
          <>
            <p className={animClass} style={{ color: '#15803d', fontSize: 16, fontWeight: 700, margin: 0 }}>
              ✓ 申请已提交
            </p>
            <h2 className={`${animClass} portal-stagger-1`}
              style={{ color: 'var(--ink)', fontSize: 'clamp(26px, 4vw, 40px)', fontWeight: 700, margin: '4px 0 8px' }}>
              签证正在签发中
            </h2>

            <div className={`${animClass} portal-stagger-2`} style={{ maxWidth: 600, margin: '0 auto' }}>
              <PassportVisaSVG flightProgress={flightProgress} />
            </div>

            <p className={`${animClass} portal-stagger-3`}
              style={{ color: 'var(--muted)', fontSize: 13, maxWidth: 420, margin: '8px auto 0' }}>
              签证已贴入护照 — 滚动查看后续步骤
            </p>
          </>
        )}
      </div>
    </section>
  )
}

/** SVG: UK visa vignette being affixed into an open red passport */
function PassportVisaSVG({ flightProgress }: { flightProgress: number }) {
  // Vignette arrives fast, then stays for the STAMP and HOLD
  const vignetteArrive = Math.min(1, flightProgress * 2.5) // arrives by 0.4
  const vignetteY = -90 + vignetteArrive * 90
  const vignetteOpacity = Math.min(1, flightProgress * 3)
  const glowOpacity = flightProgress > 0.4 ? Math.min(1, (flightProgress - 0.4) / 0.15) : 0
  const stampProgress = flightProgress > 0.55 ? Math.min(1, (flightProgress - 0.55) / 0.15) : 0
  const holdComplete = flightProgress > 0.7 // Everything visible, just holding

  return (
    <svg viewBox="0 0 420 250" style={{ width: '100%', height: 'auto' }} xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="glow"><feGaussianBlur stdDeviation="4" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        <filter id="shadow"><feDropShadow dx="0" dy="3" stdDeviation="5" floodColor="#00000025" /></filter>
        <filter id="stampGlow"><feGaussianBlur stdDeviation="2" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
      </defs>

      <rect x="0" y="0" width="420" height="250" fill="#f4f6f9" />

      {/* Open red passport */}
      <g transform="translate(210, 130)" filter="url(#shadow)">
        <rect x="-128" y="-78" width="256" height="156" fill="#8b1a1a" rx="8" />
        <rect x="-126" y="-76" width="252" height="152" fill="none" stroke="#a02020" strokeWidth="0.5" rx="7" />
        <circle cx="-65" cy="-15" r="10" fill="none" stroke="#c8a84a" strokeWidth="0.8" opacity="0.25" />
        <text x="-65" y="-12" textAnchor="middle" fontSize="4" fill="#c8a84a" opacity="0.25">PASSPORT</text>
        <rect x="-4" y="-78" width="8" height="156" fill="#6e1515" rx="3" />

        {/* Left page */}
        <rect x="-124" y="-74" width="120" height="148" fill="#f5f6f8" rx="3" />
        <rect x="-124" y="-74" width="120" height="148" fill="none" stroke="#e0e4ea" strokeWidth="0.8" rx="3" />
        {[-50, -30, -10, 10, 30, 50].map((yy, i) => (
          <rect key={i} x={-104} y={yy} width={45 + i * 5} height={7} fill="#e8ecf2" rx="2" />
        ))}
        <circle cx="-70" cy="15" r="15" fill="none" stroke="#e4e8ee" strokeWidth="1.5" />
        <text x="-70" y="18" textAnchor="middle" fontSize="6" fill="#d4d8e0">ENTRY</text>

        {/* Right page */}
        <rect x="4" y="-74" width="120" height="148" fill="#fdfeff" rx="3" />
        <rect x="4" y="-74" width="120" height="148" fill="none" stroke="#e0e4ea" strokeWidth="0.8" rx="3" />

        {/* UK visa vignette sliding down */}
        <g transform={`translate(18, ${vignetteY})`} opacity={vignetteOpacity} filter={glowOpacity > 0.5 ? 'url(#glow)' : undefined}>
          <rect x="0" y="0" width="92" height="70" fill="#fafcfe" rx="2" />
          <rect x="0" y="0" width="92" height="70" fill="none" stroke="#a8bcd8" strokeWidth="1.2" rx="2" />
          <rect x="0" y="0" width="92" height="15" fill="#0b2e59" rx="2" />
          <rect x="0" y="13" width="92" height="4" fill="#0b2e59" />
          <text x="46" y="11" textAnchor="middle" fontSize="8.5" fill="#fff" fontWeight="800">UK</text>
          <circle cx="16" cy="25" r="6.5" fill="none" stroke="#7a8aa0" strokeWidth="0.8" />
          <circle cx="16" cy="25" r="3.5" fill="none" stroke="#7a8aa0" strokeWidth="0.6" />
          <text x="16" y="26.5" textAnchor="middle" fontSize="3.5" fill="#6a7a90">UK</text>
          <text x="46" y="24" textAnchor="middle" fontSize="5.5" fill="#0b2e59" fontWeight="700">UNITED KINGDOM</text>
          <text x="46" y="31" textAnchor="middle" fontSize="4" fill="#5c6878">ENTRY CLEARANCE</text>
          <line x1="10" y1="35" x2="82" y2="35" stroke="#dce0e8" strokeWidth="0.5" />
          <text x="13" y="42" fontSize="3.5" fill="#94a3b8">Surname:</text>
          <text x="44" y="42" fontSize="3.5" fill="#172033" fontWeight="600">WANG</text>
          <text x="13" y="48" fontSize="3.5" fill="#94a3b8">Given names:</text>
          <text x="44" y="48" fontSize="3.5" fill="#172033" fontWeight="600">XIAO MING</text>
          <text x="13" y="54" fontSize="3.5" fill="#94a3b8">Valid from:</text>
          <text x="44" y="54" fontSize="3.5" fill="#172033" fontWeight="600">15/09/2026</text>
          <text x="13" y="60" fontSize="3.5" fill="#94a3b8">Type:</text>
          <text x="44" y="60" fontSize="3.5" fill="#172033" fontWeight="600">D — STUDENT</text>
          <rect x="72" y="37" width="16" height="20" fill="#eef1f5" rx="1" />
          <text x="80" y="49" textAnchor="middle" fontSize="5" fill="#c0c8d4">📷</text>
          <rect x="0" y="64" width="92" height="6" fill="#eef1f5" rx="0" />
          <text x="46" y="68.5" textAnchor="middle" fontSize="3" fill="#94a3b8">UK Visas & Immigration</text>
        </g>

        {/* Green glow around vignette */}
        {glowOpacity > 0 && (
          <rect x="17" y="-1" width="94" height="72" fill="none" stroke="#22c55e"
            strokeWidth={1.5 + glowOpacity} rx="3" opacity={glowOpacity * 0.6} />
        )}
      </g>

      {/* Sparkles */}
      {glowOpacity > 0.6 && (
        <g opacity={Math.min(1, (glowOpacity - 0.6) / 0.4)}>
          {[[195, 75], [250, 60], [180, 100], [260, 95], [220, 55], [240, 110]].map(([sx, sy], i) => (
            <circle key={i} cx={sx} cy={sy} r={1.5 + i * 0.3} fill="#ffd700" opacity={0.6}>
              <animate attributeName="opacity" values="0.3;0.8;0.3" dur={`${1 + i * 0.2}s`} repeatCount="indefinite" />
            </circle>
          ))}
        </g>
      )}

      {/* GRANTED stamp */}
      {stampProgress > 0 && (
        <g transform="translate(135, 105)" filter="url(#stampGlow)" opacity={stampProgress}
          style={{
            transform: stampProgress < 1
              ? `scale(${2.5 - stampProgress * 1.5}) rotate(${-20 + stampProgress * 8}deg)`
              : 'scale(1) rotate(-12deg)',
            transformOrigin: '135px 105px',
          }}>
          <rect x="-38" y="-15" width="76" height="30" fill="none" stroke="#22c55e" strokeWidth="3" rx="4" />
          <text x="0" y="4" textAnchor="middle" fontSize="11" fill="#22c55e" fontWeight="900">GRANTED</text>
        </g>
      )}

      {/* Light rays */}
      {holdComplete && (
        <g opacity={0.2}>
          {[0, 45, 90, 135, 180].map((angle) => (
            <line key={angle} x1="260" y1="130" x2={260 + Math.cos(angle * Math.PI / 180) * 60}
              y2={130 + Math.sin(angle * Math.PI / 180) * 60} stroke="#22c55e" strokeWidth="0.5" opacity="0.3" />
          ))}
        </g>
      )}
    </svg>
  )
}

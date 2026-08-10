import { usePortalStore } from '../portal.store'
import { REQUIRED_DOCUMENTS } from '../data/documents'
import { useActAnimation } from '../hooks/useActAnimation'

const STATUS_MAP: Record<string, { cls: string; label: string }> = {
  verified: { cls: 'portal-doc-status--verified', label: '✓ 已验证' },
  warning: { cls: 'portal-doc-status--warning', label: '⚠ 需确认' },
  missing: { cls: 'portal-doc-status--missing', label: '○ 待上传' },
  uploading: { cls: 'portal-doc-status--uploading', label: '↻ 上传中' },
}

export function DocumentsOverlay() {
  const progress = usePortalStore((s) => s.progress)
  const visible = progress >= 0.60 && progress < 0.73
  const { shouldRender, animClass } = useActAnimation(visible)
  if (!shouldRender) return null

  const actProgress = Math.max(0, Math.min(1, (progress - 0.60) / 0.15))
  const verifiedCount = Math.floor(actProgress * REQUIRED_DOCUMENTS.length)
  const total = REQUIRED_DOCUMENTS.length

  return (
    <section className="portal-section">
      <div className="portal-section-inner">
        <p className={`portal-eyebrow ${animClass}`}>Document Checklist</p>
        <h2 className={`${animClass} portal-stagger-1`}
          style={{ color: 'var(--ink)', fontSize: 'clamp(26px, 3vw, 38px)', fontWeight: 700, margin: '6px 0 28px' }}>
          材料清单 — AI 逐份验证
        </h2>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 36, alignItems: 'start' }}>
          {/* Document list */}
          <div style={{ display: 'grid', gap: 6 }}>
            {REQUIRED_DOCUMENTS.map((doc, i) => {
              const verified = i < verifiedCount
              const info = STATUS_MAP[verified ? 'verified' : doc.status] || STATUS_MAP.missing
              return (
                <div key={doc.id}
                  className={`portal-doc-item ${animClass} portal-stagger-${Math.min(i + 2, 5)}`}
                  style={{
                    borderColor: verified ? 'rgba(34,197,94,0.35)' : undefined,
                    background: verified ? 'rgba(240,253,244,0.7)' : undefined,
                    transition: 'all 500ms ease',
                  }}>
                  <span className="portal-doc-icon">{doc.icon}</span>
                  <span className="portal-doc-name">
                    {doc.nameZh}
                    <small style={{ color: 'var(--muted)', fontSize: 11, display: 'block' }}>{doc.name}</small>
                  </span>
                  <span className={`portal-doc-status ${info.cls}`}>{info.label}</span>
                </div>
              )
            })}
            {/* Progress */}
            <div className={`${animClass} portal-stagger-4`}
              style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 14 }}>
              <svg width="36" height="36" viewBox="0 0 36 36">
                <circle cx="18" cy="18" r="15" fill="none" stroke="rgba(0,0,0,0.06)" strokeWidth="3" />
                <circle cx="18" cy="18" r="15" fill="none" stroke="#22c55e" strokeWidth="3" strokeLinecap="round"
                  strokeDasharray={`${(verifiedCount / total) * 94.2} 94.2`} transform="rotate(-90 18 18)" />
              </svg>
              <span style={{ color: 'var(--ink)', fontSize: 14, fontWeight: 600 }}>{verifiedCount}/{total} 材料就绪</span>
            </div>
          </div>

          {/* Visual preview */}
          <div className={`${animClass} portal-stagger-2`} style={{
            background: verifiedCount >= total ? 'rgba(240,253,244,0.65)' : 'rgba(255,255,255,0.6)',
            border: verifiedCount >= total ? '1.5px solid rgba(34,197,94,0.25)' : '1.5px solid rgba(0,0,0,0.06)',
            borderRadius: 16, padding: 32,
            display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
            textAlign: 'center', minHeight: 300, transition: 'all 600ms ease',
          }}>
            {/* Floating docs */}
            <div style={{ position: 'relative', width: 120, height: 150, marginBottom: 20 }}>
              <div style={{ position: 'absolute', inset: 0, background: '#e8ecf2', borderRadius: 8, border: '1.5px solid rgba(0,0,0,0.06)', transform: 'rotate(-5deg) translateX(-6px)', display: 'grid', placeItems: 'center', fontSize: 28 }}>📄</div>
              <div style={{ position: 'absolute', inset: 0, background: '#eef1f5', borderRadius: 8, border: '1.5px solid rgba(0,0,0,0.06)', transform: 'rotate(2deg) translateX(0)', display: 'grid', placeItems: 'center', fontSize: 28 }}>📋</div>
              <div style={{ position: 'absolute', inset: 0, background: '#f4f5f8', borderRadius: 8, border: '1.5px solid rgba(0,0,0,0.06)', transform: 'rotate(-2deg) translateX(6px)', display: 'grid', placeItems: 'center', fontSize: 28 }}>📑</div>
            </div>
            <p style={{ color: 'var(--ink)', fontSize: 16, fontWeight: 700, margin: 0 }}>AI 扫描验证中</p>
            <p style={{ color: 'var(--muted)', fontSize: 13, lineHeight: 1.5, margin: '4px 0 0' }}>检查格式与内容完整性</p>
            <div style={{ marginTop: 16, width: 160, height: 4, borderRadius: 2, background: 'rgba(0,0,0,0.06)', overflow: 'hidden' }}>
              <div style={{ height: '100%', borderRadius: 2, background: 'linear-gradient(90deg, #22c55e, #4ade80)', width: `${(verifiedCount / total) * 100}%`, transition: 'width 500ms ease' }} />
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

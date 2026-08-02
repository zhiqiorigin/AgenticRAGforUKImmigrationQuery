import './OverviewHeader.css'

function HeaderStatusIcon({ type }: { type: 'applications' | 'attention' | 'updated' }) {
  if (type === 'applications') {
    return <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="4" y="4.5" width="12" height="12" rx="2" /><path d="M6.5 2.8v3.4M13.5 2.8v3.4M4 8h12" /></svg>
  }
  if (type === 'attention') {
    return <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" /><path d="M10 6.2v4.6M10 13.7h.01" /></svg>
  }
  return <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" /><path d="M10 6v4.2l2.8 1.7" /></svg>
}

type OverviewHeaderProps = {
  title: string
  applicationsLabel: string
  attentionLabel: string
  updatedLabel: string
  hasAttention: boolean
}

export function OverviewHeader({
  title,
  applicationsLabel,
  attentionLabel,
  updatedLabel,
  hasAttention,
}: OverviewHeaderProps) {
  return (
    <header className="overview-header">
      <div className="overview-heading">
        <h1>{title}</h1>
        <i className="overview-title-divider" aria-hidden="true" />
        <p>
          <strong className="overview-header-stat"><HeaderStatusIcon type="applications" />{applicationsLabel}</strong>
          <i className="overview-stat-separator">·</i>
          <strong className={`overview-header-stat${hasAttention ? ' attention-text' : ''}`}><HeaderStatusIcon type="attention" />{attentionLabel}</strong>
          <i className="overview-stat-separator">·</i>
          <span className="overview-header-stat"><HeaderStatusIcon type="updated" />{updatedLabel}</span>
        </p>
      </div>
    </header>
  )
}

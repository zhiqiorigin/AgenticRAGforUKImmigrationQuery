import './OverviewApplicationCard.css'

type OverviewApplicationCardProps = {
  title: string
  route: string
  stage: string
  readiness?: number
  readinessLabel: string
  actionLabel: string
  hasAction: boolean
  selected: boolean
  selectedLabel: string
  routeKind: 'student' | 'visitor'
  onSelect: () => void
}

function RouteIcon({ kind }: { kind: OverviewApplicationCardProps['routeKind'] }) {
  if (kind === 'student') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="m3.5 8.5 8.5-5 8.5 5-8.5 5-8.5-5Z" />
        <path d="M6.5 10.5v5.2c2.8 2.4 8.2 2.4 11 0v-5.2M20.5 8.5v6" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="7.5" r="3.5" />
      <path d="M5.5 20v-2.2c0-3.6 2.9-6.3 6.5-6.3s6.5 2.7 6.5 6.3V20h-13Z" />
    </svg>
  )
}

export function OverviewApplicationCard({
  title,
  route,
  stage,
  readiness,
  readinessLabel,
  actionLabel,
  hasAction,
  selected,
  selectedLabel,
  routeKind,
  onSelect,
}: OverviewApplicationCardProps) {
  return (
    <button
      type="button"
      className={`overview-glass-application-card${selected ? ' is-selected' : ''}`}
      aria-current={selected ? 'true' : undefined}
      onClick={onSelect}
    >
      <span className="overview-route-icon"><RouteIcon kind={routeKind} /></span>
      <div className="overview-glass-card-copy">
        <strong>{title}</strong>
        <span><i />{route}<b>·</b>{stage}</span>
      </div>
      {selected ? <span className="overview-card-selected">{selectedLabel}</span> : null}
      <div className="overview-glass-card-foot">
        <strong>{readiness === undefined ? '—' : `${readiness}%`}</strong>
        <span>{readinessLabel}</span>
        <em className={hasAction ? '' : 'is-clear'}>{actionLabel}</em>
      </div>
      <span className="overview-card-progress" aria-hidden="true">
        <span style={{ width: `${readiness ?? 0}%` }} />
      </span>
    </button>
  )
}

type NewApplicationCardProps = {
  label: string
  onClick: () => void
}

export function NewApplicationCard({ label, onClick }: NewApplicationCardProps) {
  return (
    <button type="button" className="overview-glass-application-card overview-new-card" onClick={onClick}>
      <span className="overview-new-card-content">
        <span className="overview-new-card-icon" aria-hidden="true">＋</span>
        <strong>{label}</strong>
      </span>
    </button>
  )
}

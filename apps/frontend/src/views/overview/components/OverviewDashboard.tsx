import { useEffect, useRef, useState } from 'react'
import './OverviewDashboard.css'

type AttentionPanelProps = {
  contextLabel: string
  itemTitle: string
  actionLabel: string
  estimateLabel: string
  onAction: () => void
}

function AttentionIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8v5" /><path d="M12 17h.01" /><path d="M10.2 3.8 2.8 17a2 2 0 0 0 1.8 3h14.8a2 2 0 0 0 1.8-3L13.8 3.8a2 2 0 0 0-3.6 0Z" /></svg>
}

function ClockIcon() {
  return <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" /><path d="M10 6v4.2l2.8 1.7" /></svg>
}

export function AttentionPanel({ contextLabel, itemTitle, actionLabel, estimateLabel, onAction }: AttentionPanelProps) {
  return (
    <article className="overview-glass-panel overview-attention-panel">
      <header>
        <div className="overview-attention-heading">
          <div className="overview-panel-icon attention-icon"><AttentionIcon /></div>
          <div>
            <span>{contextLabel}</span>
          </div>
        </div>
      </header>
      <h3>{itemTitle}</h3>
      <div className="overview-attention-actions">
        <button type="button" className="primary-action" onClick={onAction}><span>{actionLabel}</span><b aria-hidden="true">→</b></button>
        <span><ClockIcon />{estimateLabel}</span>
      </div>
    </article>
  )
}

type ProgressPanelProps = {
  title: string
  readiness: number
  readinessLabel: string
  stepsLabel: string
  stepsValue: string
  evidenceLabel: string
  evidenceValue: string
  missingLabel: string
  missingValue: number
  onOpen: () => void
}

export function ProgressPanel(props: ProgressPanelProps) {
  return (
    <article className="overview-glass-panel overview-progress-panel">
      <header><h2>{props.title}</h2><button type="button" aria-label={props.title} onClick={props.onOpen}>→</button></header>
      <div className="overview-progress-main">
        <div className="overview-progress-ring">
          <svg viewBox="0 0 100 100" aria-hidden="true">
            <circle className="overview-progress-ring-track" cx="50" cy="50" r="43" pathLength="100" />
            <circle
              className="overview-progress-ring-value"
              cx="50"
              cy="50"
              r="43"
              pathLength="100"
              strokeDasharray={`${props.readiness} 100`}
            />
          </svg>
          <div><strong>{props.readiness}%</strong><span>{props.readinessLabel}</span></div>
        </div>
        <div className="overview-progress-list">
          <div><span>✓</span><label>{props.stepsLabel}</label><strong>{props.stepsValue}</strong></div>
          <div><span>▤</span><label>{props.evidenceLabel}</label><strong>{props.evidenceValue}</strong></div>
          <div><span>!</span><label>{props.missingLabel}</label><strong>{props.missingValue}</strong></div>
        </div>
      </div>
    </article>
  )
}

type UsagePanelProps = {
  title: string
  period: '7d' | '30d' | 'all'
  periodAriaLabel: string
  periodOptions: Array<{ value: '7d' | '30d' | 'all'; label: string }>
  tokenLabel: string
  value: string
  samples: number[]
  onPeriodChange: (period: '7d' | '30d' | 'all') => void
}

function usageChartGeometry(samples: number[]) {
  const maximum = Math.max(...samples, 1)
  const points = samples.map((sample, index) => ({
    x: index / Math.max(samples.length - 1, 1) * 180,
    y: 50 - sample / maximum * 38,
    value: sample,
  }))
  const line = points.reduce((path, point, index) => {
    if (index === 0) return `M ${point.x} ${point.y}`
    const previous = points[index - 1]
    const controlX = (previous.x + point.x) / 2
    return `${path} C ${controlX} ${previous.y}, ${controlX} ${point.y}, ${point.x} ${point.y}`
  }, '')
  return { points, line, area: `${line} L 180 58 L 0 58 Z` }
}

export function UsagePanel({ title, period, periodAriaLabel, periodOptions, tokenLabel, value, samples, onPeriodChange }: UsagePanelProps) {
  const [isPeriodMenuOpen, setIsPeriodMenuOpen] = useState(false)
  const periodMenuRef = useRef<HTMLDivElement>(null)
  const hasTrend = samples.some((sample) => sample > 0)
  const chartSamples = hasTrend ? samples : [samples[0] ?? 0, samples[0] ?? 0]
  const chart = usageChartGeometry(chartSamples)
  const latestPoint = chart.points[chart.points.length - 1]
  const selectedPeriod = periodOptions.find((option) => option.value === period)

  useEffect(() => {
    if (!isPeriodMenuOpen) return
    const closeMenu = (event: PointerEvent) => {
      if (!periodMenuRef.current?.contains(event.target as Node)) setIsPeriodMenuOpen(false)
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setIsPeriodMenuOpen(false)
    }
    window.addEventListener('pointerdown', closeMenu)
    window.addEventListener('keydown', closeOnEscape)
    return () => {
      window.removeEventListener('pointerdown', closeMenu)
      window.removeEventListener('keydown', closeOnEscape)
    }
  }, [isPeriodMenuOpen])

  return (
    <article className="overview-glass-panel overview-usage-panel">
      <header>
        <h2>{title}</h2>
        <div className={`overview-usage-period${isPeriodMenuOpen ? ' is-open' : ''}`} ref={periodMenuRef}>
          <button
            type="button"
            aria-label={periodAriaLabel}
            aria-haspopup="listbox"
            aria-expanded={isPeriodMenuOpen}
            onClick={() => setIsPeriodMenuOpen((open) => !open)}
          >
            <span>{selectedPeriod?.label}</span>
            <svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg>
          </button>
          {isPeriodMenuOpen ? (
            <div className="overview-usage-period-menu" role="listbox" aria-label={periodAriaLabel}>
              {periodOptions.map((option) => (
                <button
                  type="button"
                  role="option"
                  aria-selected={option.value === period}
                  className={option.value === period ? 'is-selected' : ''}
                  key={option.value}
                  onClick={() => {
                    onPeriodChange(option.value)
                    setIsPeriodMenuOpen(false)
                  }}
                >
                  <span>{option.label}</span>
                  {option.value === period ? <b aria-hidden="true">✓</b> : null}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      </header>
      <div className="overview-usage-body">
        <div className="overview-usage-copy">
          <div className="overview-usage-number">{value}</div>
          <p>{tokenLabel}</p>
        </div>
        <div className="overview-usage-sparkline" aria-hidden="true">
          <svg viewBox="0 0 180 58" preserveAspectRatio="none">
            <defs>
              <linearGradient id="overview-usage-fill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#7564e7" stopOpacity="0.18" />
                <stop offset="1" stopColor="#7564e7" stopOpacity="0" />
              </linearGradient>
            </defs>
            {hasTrend ? (
              <>
                <path className="overview-usage-area" d={chart.area} fill="url(#overview-usage-fill)" />
                <path className="overview-usage-line" d={chart.line} pathLength="1" />
                {chart.points.map((point, index) => (
                  <circle className="overview-usage-point" key={`${point.value}-${index}`} cx={point.x} cy={point.y} r="5">
                    <title>{`${point.value.toLocaleString()} tokens`}</title>
                  </circle>
                ))}
                <circle className="overview-usage-endpoint-halo" cx={latestPoint.x} cy={latestPoint.y} r="5" />
                <circle className="overview-usage-endpoint" cx={latestPoint.x} cy={latestPoint.y} r="2.5" />
              </>
            ) : (
              <path className="overview-usage-empty-line" d="M 0 40 C 45 40, 65 40, 90 40 S 135 40, 180 40" pathLength="1" />
            )}
          </svg>
        </div>
      </div>
    </article>
  )
}

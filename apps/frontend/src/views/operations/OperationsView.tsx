import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import {
  getFrontendTelemetry,
  getOperationsErrors,
  getOperationsOverview,
  getOperationsRun,
  getOperationsRuns,
  getOperationsTimeseries,
  getProductFunnel,
  getTokenUsageBreakdown,
  type OperationsErrors,
  type FrontendTelemetrySummary,
  type OperationsOverview,
  type OperationsRangeHours,
  type OperationsRun,
  type OperationsTimeseries,
  type ProductFunnel,
  type TokenUsageBreakdown,
} from '../../api/endpoints/operations.api'
import { EventActivityChart, MetricSparkline, RequestTrendChart, RunHealthChart, TokenDistributionChart } from './OperationsCharts'
import { FrontendTelemetryView } from './FrontendTelemetryView'
import { useTranslation } from '../../i18n/useTranslation'

const RANGE_OPTIONS: Array<{ label: string; value: OperationsRangeHours }> = [
  { label: '24 hours', value: 24 }, { label: '7 days', value: 168 }, { label: '30 days', value: 720 },
]

type MetricIcon = 'requests' | 'success' | 'latency' | 'tokens'
const ICON_PATHS: Record<MetricIcon, ReactNode> = {
  requests: <><path d="M5 8h14M5 12h9M5 16h11" /><path d="M4 4h16v16H4z" /></>,
  success: <><circle cx="12" cy="12" r="8" /><path d="m8.5 12 2.3 2.3 4.8-5" /></>,
  latency: <><circle cx="12" cy="12" r="8" /><path d="M12 8v5l3 2" /></>,
  tokens: <><ellipse cx="12" cy="7" rx="7" ry="3" /><path d="M5 7v5c0 1.7 3.1 3 7 3s7-1.3 7-3V7M5 12v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5" /></>,
}

const STATUS_LABELS: Record<string, string> = {
  completed: 'operations.status.completed', started: 'operations.status.started', failed: 'operations.status.failed', timeout: 'operations.status.timeout', cancelled: 'operations.status.cancelled', client_disconnect: 'operations.status.client_disconnect', upstream_error: 'operations.status.upstream_error',
}
function MetricMark({ name }: { name: MetricIcon }) {
  return <span className={`operations-metric-icon metric-${name}`} aria-hidden="true"><svg viewBox="0 0 24 24">{ICON_PATHS[name]}</svg></span>
}
function formatNumber(value: number) { return new Intl.NumberFormat().format(value) }
function formatCompact(value: number) { return new Intl.NumberFormat(undefined, { notation: 'compact', maximumFractionDigits: 2 }).format(value) }
function formatPercent(value: number) { return `${(value * 100).toFixed(value > 0.1 ? 1 : 2)}%` }
function OperationsRangeSelect({ value, onChange, t }: { value: OperationsRangeHours; onChange: (value: OperationsRangeHours) => void; t: (key: string) => string }) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const selected = RANGE_OPTIONS.find((option) => option.value === value) ?? RANGE_OPTIONS[0]
  const rangeLabel = (hours: OperationsRangeHours) => t(hours === 24 ? 'operations.range24h' : hours === 168 ? 'operations.range7d' : 'operations.range30d')

  useEffect(() => {
    if (!open) return
    const closeOnOutsidePress = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', closeOnOutsidePress)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsidePress)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [open])

  return <div className="operations-range-select" ref={rootRef}>
    <button type="button" className="operations-range-trigger" aria-label={t('operations.range')} aria-haspopup="listbox" aria-expanded={open} onClick={() => setOpen((current) => !current)}>
      <span>{rangeLabel(selected.value)}</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 6 4.5 4 4.5-4" /></svg>
    </button>
    {open ? <div className="operations-range-menu" role="listbox" aria-label={t('operations.range')}>
      {RANGE_OPTIONS.map((option) => <button type="button" role="option" aria-selected={option.value === value} key={option.value} onClick={() => { onChange(option.value); setOpen(false) }}><span>{rangeLabel(option.value)}</span>{option.value === value ? <svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3 8 3 3 7-7" /></svg> : null}</button>)}
    </div> : null}
  </div>
}

export function OperationsView() {
  const { t } = useTranslation()
  const enabled = import.meta.env.VITE_OPERATIONS_ENABLED === 'true'
  const [activeView, setActiveView] = useState<'system' | 'frontend'>('system')
  const [rangeHours, setRangeHours] = useState<OperationsRangeHours>(24)
  const [overview, setOverview] = useState<OperationsOverview | null>(null)
  const [runs, setRuns] = useState<OperationsRun[]>([])
  const [nextRunCursor, setNextRunCursor] = useState<string | null>(null)
  const [funnel, setFunnel] = useState<ProductFunnel | null>(null)
  const [timeseries, setTimeseries] = useState<OperationsTimeseries | null>(null)
  const [tokenUsage, setTokenUsage] = useState<TokenUsageBreakdown | null>(null)
  const [errors, setErrors] = useState<OperationsErrors | null>(null)
  const [frontendTelemetry, setFrontendTelemetry] = useState<FrontendTelemetrySummary | null>(null)
  const [selected, setSelected] = useState<(OperationsRun & { calls?: Array<Record<string, unknown>> }) | null>(null)
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async (background = false) => {
    if (!enabled) return
    const controller = new AbortController()
    if (background) {
      setRefreshing(true)
    } else {
      setLoading(true)
    }
    setError(null)
    try {
      const [nextOverview, nextRuns, nextFunnel, nextTimeseries, nextTokenUsage, nextErrors, nextFrontendTelemetry] = await Promise.all([
        getOperationsOverview(rangeHours, controller.signal),
        getOperationsRuns(rangeHours, controller.signal),
        getProductFunnel(rangeHours, controller.signal),
        getOperationsTimeseries(rangeHours, controller.signal),
        getTokenUsageBreakdown(rangeHours, controller.signal),
        getOperationsErrors(rangeHours, controller.signal),
        getFrontendTelemetry(rangeHours, controller.signal),
      ])
      setOverview(nextOverview); setRuns(nextRuns.items); setNextRunCursor(nextRuns.nextCursor); setFunnel(nextFunnel)
      setTimeseries(nextTimeseries); setTokenUsage(nextTokenUsage); setErrors(nextErrors)
      setFrontendTelemetry(nextFrontendTelemetry)
    } catch (reason) {
      setError(reason && typeof reason === 'object' && 'message' in reason ? String(reason.message) : 'Monitoring data is unavailable.')
    } finally {
      setLoading(false); setRefreshing(false)
    }
    return () => controller.abort()
  }, [enabled, rangeHours])

  useEffect(() => { void load(Boolean(overview)) }, [rangeHours]) // eslint-disable-line react-hooks/exhaustive-deps

  const chartItems = useMemo(() => timeseries?.items ?? [], [timeseries])
  if (!enabled) return <main className="operations-access-state"><span aria-hidden="true">&#128274;</span><h1>Operations is protected</h1><p>Set <code>VITE_OPERATIONS_ENABLED=true</code> and enable the matching BFF development gate for an operator session.</p></main>
  if (loading && !overview) return <main className="operations-page"><div className="operations-skeleton" aria-label="Loading monitoring data"><span /><span /><span /><span /></div></main>
  if (!overview) return <main className="operations-access-state"><h1>Monitoring unavailable</h1><p>{error ?? 'No monitoring data is available.'}</p><button className="secondary-action" onClick={() => void load()}>Try again</button></main>

  const reliability = overview.requests.total ? Math.max(0, 1 - overview.requests.errorRate) : 1
  const requestTrend = chartItems.map((item) => item.requests)
  const successTrend = chartItems.map((item) => item.requests ? (item.requests - item.requestErrors) / item.requests * 100 : 100)
  const latencyTrend = chartItems.map((item) => item.agentP95LatencyMs)
  const tokenTrend = chartItems.map((item) => item.tokens)
  const productEvents = funnel?.events.reduce((sum, item) => sum + item.count, 0) ?? 0
  const metrics: Array<{ label: string; value: string; detail: string; icon: MetricIcon; color: string; values: number[] }> = [
    { label: t('operations.requestVolume'), value: formatNumber(overview.requests.total), detail: `${formatNumber(overview.requests.errors)} ${t('operations.clientErrors')}`, icon: 'requests', color: '#176fe5', values: requestTrend },
    { label: t('operations.requestSuccess'), value: formatPercent(reliability), detail: t('operations.workspaceCalls'), icon: 'success', color: '#12a978', values: successTrend },
    { label: t('operations.agentDuration'), value: `${formatNumber(overview.agents.p95LatencyMs)} ms`, detail: t('operations.agentTrend'), icon: 'latency', color: '#24a9db', values: latencyTrend },
    { label: t('operations.tokenUsage'), value: formatCompact(overview.usage.totalTokens), detail: `${formatNumber(overview.usage.verifiedRuns)} ${t('operations.verifiedRuns')}`, icon: 'tokens', color: '#6f72c9', values: tokenTrend },
  ]
  const updatedAt = activeView === 'frontend' && frontendTelemetry ? frontendTelemetry.generatedAt : overview.generatedAt

  return <main className="operations-page"><div className="operations-shell">
    <header className="operations-page-header">
      <div className="operations-header-summary"><h1>{t('operations.title')}</h1><div className={`operations-live-status is-${overview.freshness.status}`} role="status"><strong><span />{t(`operations.${overview.freshness.status === 'fresh' ? 'live' : overview.freshness.status}`)}</strong><i /><span className="operations-updated-at">{t('operations.updated')} {new Date(updatedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span></div></div>
      <div className="operations-controls"><OperationsRangeSelect value={rangeHours} onChange={setRangeHours} t={t} /><button className="operations-refresh" disabled={refreshing} onClick={() => void load(true)}><span aria-hidden="true">↻</span>{refreshing ? t('operations.refreshing') : t('operations.refresh')}</button></div>
    </header>
    <nav className="operations-view-switch" aria-label="Operations data view">
      <button type="button" aria-current={activeView === 'system' ? 'page' : undefined} onClick={() => { setActiveView('system'); setSelected(null) }}><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 15V9m5 6V5m5 10v-3m4 3V7" /></svg><span><strong>{t('operations.system')}</strong><small>{t('operations.systemMeta')}</small></span></button>
      <button type="button" aria-current={activeView === 'frontend' ? 'page' : undefined} onClick={() => { setActiveView('frontend'); setSelected(null) }}><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4h14v10H3zM7 17h6M10 14v3" /></svg><span><strong>{t('operations.frontend')}</strong><small>{t('operations.frontendMeta')}</small></span></button>
    </nav>
    {error ? <div className="operations-stale">Showing cached data · {error}</div> : null}

    {activeView === 'frontend' && frontendTelemetry ? <FrontendTelemetryView telemetry={frontendTelemetry} /> : <>
      <section className="operations-metric-grid operations-metric-grid-four" aria-label={t('operations.title')}>{metrics.map((metric) => <article key={metric.label}><div className="operations-metric-copy"><div><MetricMark name={metric.icon} /><span>{metric.label}</span></div><strong>{metric.value}</strong><small>{metric.detail}</small></div><MetricSparkline values={metric.values} color={metric.color} label={`${metric.label} trend`} /></article>)}</section>

      <section className="operations-dashboard-grid">
      <article className="operations-panel operations-trend-panel"><header><div><span className="page-kicker">{t('operations.traffic')}</span><h2>{t('operations.requestTrend')}</h2></div><span>{timeseries?.interval === 'day' ? t('operations.bucketsDaily') : t('operations.bucketsHourly')}</span></header>{chartItems.length ? <RequestTrendChart items={chartItems} interval={timeseries?.interval ?? 'hour'} /> : <div className="operations-empty">{t('operations.noTrend')}</div>}</article>
      <article className="operations-panel operations-status-panel"><header><div><span className="page-kicker">{t('operations.agents')}</span><h2>{t('operations.runStatus')}</h2></div><span>{overview.agents.totalRuns} {t('operations.total')}</span></header>{overview.lifecycle.some((item) => item.count > 0) ? <><RunHealthChart lifecycle={overview.lifecycle} /><div className="operations-status-legend">{overview.lifecycle.filter((item) => item.count > 0).map((item) => <span key={item.status}><i className={`status-${item.status}`} />{t(STATUS_LABELS[item.status] ?? item.status)}<strong>{item.count}</strong></span>)}</div></> : <div className="operations-empty"><span className="operations-empty-mark" aria-hidden="true">◎</span><strong>{t('operations.noRuns')}</strong><small>{t('operations.noRunsDetail')}</small></div>}</article>

      <article className="operations-panel operations-events-panel"><header><div><span className="page-kicker">{t('operations.activity')}</span><h2>{t('operations.recentRuns')}</h2></div><span>{runs.length} {t('operations.loaded')}</span></header>{runs.length ? <><div className="operations-event-table" role="table" aria-label={t('operations.recentRuns')}>{runs.slice(0, 8).map((run) => <button role="row" key={run.runId} onClick={async () => { setSelected(run); try { setSelected(await getOperationsRun(run.runId)) } catch { /* retain sanitized summary */ } }}><time>{new Date(run.startedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</time><span><i className={`status-${run.status}`} />Agent {run.handler ?? run.route ?? 'run'}</span><code title={run.runId}>{run.runId.slice(0, 8)}</code><em data-status={run.status}>{t(STATUS_LABELS[run.status] ?? run.status)}</em><small>{run.durationMs ? `${formatNumber(run.durationMs)} ms` : '—'}</small></button>)}</div>{nextRunCursor ? <button className="operations-load-more" onClick={async () => { const page = await getOperationsRuns(rangeHours, undefined, nextRunCursor); setRuns((current) => [...current, ...page.items]); setNextRunCursor(page.nextCursor) }}>{t('operations.loadMore')}</button> : null}</> : <div className="operations-empty operations-events-empty">{t('operations.noRunsRange')}</div>}</article>

      <article className="operations-panel operations-token-panel"><header><div><span className="page-kicker">{t('operations.usage')}</span><h2>{t('operations.tokenUsage')}</h2></div><span>{formatNumber(overview.usage.verifiedRuns)} {t('operations.verifiedRuns')}</span></header>{tokenUsage?.items.some((item) => item.totalTokens > 0) ? <TokenDistributionChart items={tokenUsage.items} /> : <div className="operations-token-empty">{t('operations.noTokenUsage')}</div>}</article>
      </section>

      <div className={`operations-footer-grid${errors?.items.length ? ' has-errors' : ''}`}>
      <section className="operations-panel operations-product-panel"><header><div><span className="page-kicker">{t('operations.productTelemetry')}</span><h2>{t('operations.productActivity')}</h2></div><span>{formatNumber(productEvents)} {t('operations.events')} · {formatNumber(funnel?.sessions ?? 0)} {t('operations.sessions')}</span></header>{funnel?.events.length ? <EventActivityChart events={funnel.events} /> : <div className="operations-empty">{t('operations.noActivity')}</div>}</section>
      {errors?.items.length ? <section className="operations-panel operations-error-strip"><header><div><span className="page-kicker">{t('operations.reliability')}</span><h2>{t('operations.groupedErrors')}</h2></div><span>{errors.items.reduce((sum, item) => sum + item.count, 0)} {t('operations.issues')}</span></header><div>{errors.items.map((item) => <article key={`${item.source}-${item.code}-${item.operation}`}><strong>{item.count}</strong><span>{item.code.replaceAll('_', ' ')}</span><small>{item.source} · {item.operation} · Last {new Date(item.lastAt).toLocaleString()}</small></article>)}</div></section> : null}
      </div>
    </>}

    {selected ? <div className="operations-drawer-backdrop" onMouseDown={(event) => { if (event.currentTarget === event.target) setSelected(null) }}><aside className="operations-drawer" role="dialog" aria-modal="true" aria-label={`Agent run ${selected.runId}`}><header><div><span className="page-kicker">Sanitized run detail</span><h2>{selected.runId.slice(0, 12)}</h2></div><button aria-label="Close run detail" onClick={() => setSelected(null)}>×</button></header><dl><div><dt>Status</dt><dd>{selected.status}</dd></div><div><dt>Handler</dt><dd>{selected.handler ?? 'Unknown'}</dd></div><div><dt>Duration</dt><dd>{selected.durationMs ?? 0} ms</dd></div><div><dt>Tokens</dt><dd>{formatNumber(selected.totalTokens)}</dd></div><div><dt>Usage quality</dt><dd>{selected.usageVerified ? 'Provider verified' : 'Missing or estimated'}</dd></div></dl><h3>Model calls</h3>{selected.calls?.length ? <ol>{selected.calls.map((call, index) => <li key={String(call.callId ?? index)}><strong>{String(call.operation ?? 'model call')}</strong><span>{String(call.provider ?? '')} · {String(call.model ?? '')}</span></li>)}</ol> : <p>No per-call usage was reported.</p>}<small>Prompts, answers, form values and raw traces are intentionally excluded.</small></aside></div> : null}
  </div></main>
}

import type { ReactNode } from 'react'
import type { FrontendTelemetrySummary } from '../../api/endpoints/operations.api'
import { FrontendTelemetryTrendChart, MetricSparkline } from './OperationsCharts'
import { useTranslation } from '../../i18n/useTranslation'

const ACTION_LABELS: Record<string, string> = {
  'chat.message.sent': 'Messages sent',
  'conversation.created': 'Conversations created',
  'conversation.selected': 'Conversations opened',
  'application.saved': 'Application saves',
  'application.step.completed': 'Steps completed',
  'application.proposal.reviewed': 'Proposals reviewed',
  'attachment.added': 'Attachments added',
  'citation.opened': 'Citations opened',
}

const EVENT_LABELS: Record<string, string> = {
  'api.request.completed': 'API completed', 'api.request.failed': 'API failed',
  'sse.started': 'Stream started', 'sse.completed': 'Stream completed',
  'sse.failed': 'Stream failed', 'sse.cancelled': 'Stream cancelled',
  'chat.message.sent': 'Message sent', 'conversation.created': 'Conversation created',
  'conversation.selected': 'Conversation opened', 'application.saved': 'Application saved',
  'application.step.completed': 'Application step completed',
  'application.proposal.reviewed': 'Proposal reviewed', 'attachment.added': 'Attachment added',
  'citation.opened': 'Citation opened', 'route.error': 'Route error', 'web_vital': 'Web Vital',
}

type MetricTone = 'blue' | 'green' | 'cyan' | 'violet'
function MetricIcon({ tone, children }: { tone: MetricTone; children: ReactNode }) {
  return <span className={`frontend-telemetry-metric-mark tone-${tone}`} aria-hidden="true">{children}</span>
}

function percent(value: number, hasSamples: boolean) {
  return hasSamples ? `${(value * 100).toFixed(1)}%` : '—'
}

function compact(value: number) {
  return new Intl.NumberFormat(undefined, { notation: 'compact', maximumFractionDigits: 1 }).format(value)
}

function dimensionSummary(dimensions: Record<string, string | number | boolean>) {
  const keys = ['operation', 'status', 'route', 'mode', 'errorType', 'metricName']
  const entries = keys.flatMap((key) => dimensions[key] === undefined ? [] : [`${key}: ${String(dimensions[key])}`])
  return entries.slice(0, 2).join(' · ') || 'No dimensions'
}

function failureReason(dimensions: Record<string, string | number | boolean>) {
  const reason = dimensions.errorType ?? dimensions.status ?? dimensions.operation
  return reason ? String(reason).slice(0, 120) : 'Unknown failure'
}

function performanceQuality(metric: string, value: number) {
  const thresholds: Record<string, [number, number]> = {
    LCP: [2500, 4000], INP: [200, 500], CLS: [.1, .25], FCP: [1800, 3000], TTFB: [800, 1800], LongTask: [50, 200],
  }
  const [good, poor] = thresholds[metric] ?? [1000, 2500]
  return value <= good ? 'good' : value > poor ? 'poor' : 'needs-improvement'
}

export function FrontendTelemetryView({ telemetry }: { telemetry: FrontendTelemetrySummary }) {
  const { t } = useTranslation()
  const trend = telemetry.timeseries.items
  const apiSamples = telemetry.api.completed + telemetry.api.failed
  const sseSamples = telemetry.sse.completed + telemetry.sse.failed + telemetry.sse.cancelled
  const metricCards = [
    {
      label: t('operations.frontendEvents'), value: compact(telemetry.totals.events), detail: `${telemetry.actions.reduce((sum, item) => sum + item.count, 0).toLocaleString()} ${t('operations.userActions')}`, color: '#176fe5', tone: 'blue' as const,
      values: trend.map((item) => item.events), icon: <svg viewBox="0 0 24 24"><path d="M5 5h14v14H5zM8 9h8M8 13h5" /></svg>,
    },
    {
      label: t('operations.observedSessions'), value: compact(telemetry.totals.sessions), detail: t('operations.sessionsSeen'), color: '#6f72c9', tone: 'violet' as const,
      values: trend.map((item) => item.userActions), icon: <svg viewBox="0 0 24 24"><circle cx="9" cy="9" r="3" /><path d="M3.5 19c.6-3 2.4-4.5 5.5-4.5s4.9 1.5 5.5 4.5M16 8h4M18 6v4" /></svg>,
    },
    {
      label: t('operations.apiSuccess'), value: percent(telemetry.api.successRate, apiSamples > 0), detail: `${telemetry.api.failed.toLocaleString()} ${t('operations.failed')} · P95 ${telemetry.api.p95DurationMs.toLocaleString()} ms`, color: '#12a978', tone: 'green' as const,
      values: trend.map((item) => item.apiCompleted + item.apiFailed ? item.apiCompleted / (item.apiCompleted + item.apiFailed) * 100 : 0), icon: <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" /><path d="m8.5 12 2.3 2.3 4.8-5" /></svg>,
    },
    {
      label: t('operations.streamCompletion'), value: percent(telemetry.sse.completionRate, sseSamples > 0), detail: `${telemetry.sse.failed.toLocaleString()} ${t('operations.failed')} · ${telemetry.sse.cancelled.toLocaleString()} ${t('operations.cancelled')}`, color: '#24a9db', tone: 'cyan' as const,
      values: trend.map((item) => { const total = item.sseCompleted + item.sseFailed + item.sseCancelled; return total ? item.sseCompleted / total * 100 : 0 }), icon: <svg viewBox="0 0 24 24"><path d="M4 15c2.2-5 4.5 5 7 0s4.7 5 9 0M4 9c2.2-5 4.5 5 7 0s4.7 5 9 0" /></svg>,
    },
  ]

  return <div className="frontend-telemetry-view">
    <section className="operations-metric-grid operations-metric-grid-four" aria-label="Frontend telemetry overview">
      {metricCards.map((metric) => <article key={metric.label}><div className="operations-metric-copy"><div><MetricIcon tone={metric.tone}>{metric.icon}</MetricIcon><span>{metric.label}</span></div><strong>{metric.value}</strong><small>{metric.detail}</small></div><MetricSparkline values={metric.values} color={metric.color} label={`${metric.label} trend`} /></article>)}
    </section>

    <section className="frontend-telemetry-grid">
      <article className="operations-panel frontend-telemetry-trend"><header><div><span className="page-kicker">{t('operations.frontend')}</span><h2>{t('operations.productActivity')}</h2></div><span>{telemetry.timeseries.interval === 'day' ? t('operations.bucketsDaily') : t('operations.bucketsHourly')}</span></header><FrontendTelemetryTrendChart items={trend} interval={telemetry.timeseries.interval} /></article>

      <article className="operations-panel frontend-delivery-panel"><header><div><span className="page-kicker">{t('operations.delivery')}</span><h2>{t('operations.apiStreamingHealth')}</h2></div><span>{t('operations.clientObserved')}</span></header>
        <div className="frontend-delivery-block"><div><strong>API requests</strong><em className={telemetry.api.successRate >= .98 ? 'is-good' : 'is-watch'}>{percent(telemetry.api.successRate, apiSamples > 0)}</em></div><dl><div><dt>Completed</dt><dd>{telemetry.api.completed.toLocaleString()}</dd></div><div><dt>Failed</dt><dd>{telemetry.api.failed.toLocaleString()}</dd></div><div><dt>P95</dt><dd>{telemetry.api.p95DurationMs.toLocaleString()} ms</dd></div></dl></div>
        <div className="frontend-delivery-block"><div><strong>Agent streams</strong><em className={telemetry.sse.completionRate >= .95 ? 'is-good' : 'is-watch'}>{percent(telemetry.sse.completionRate, sseSamples > 0)}</em></div><dl><div><dt>Started</dt><dd>{telemetry.sse.started.toLocaleString()}</dd></div><div><dt>Completed</dt><dd>{telemetry.sse.completed.toLocaleString()}</dd></div><div><dt>Failed / cancelled</dt><dd>{telemetry.sse.failed + telemetry.sse.cancelled}</dd></div><div><dt>P95 duration</dt><dd>{telemetry.sse.p95DurationMs.toLocaleString()} ms</dd></div></dl></div>
      </article>

      <article className="operations-panel frontend-api-routes-panel"><header><div><h2>API requests by route</h2></div><span>Top {telemetry.apiRoutes.length} · excludes operations monitoring</span></header>
        {telemetry.apiRoutes.length ? <div className="frontend-api-route-table" role="table" aria-label="API requests aggregated by route and method">
          <div role="row" className="frontend-api-route-head"><span>Route</span><span>Requests</span><span>Failed</span><span>Success</span><span>P95</span></div>
          {telemetry.apiRoutes.map((item) => <div role="row" key={`${item.method}:${item.route}`}>
            <code><b>{item.method}</b>{item.route}</code><span>{item.total.toLocaleString()}</span><span className={item.failed ? 'is-failed' : ''}>{item.failed.toLocaleString()}</span><span>{percent(item.successRate, item.total > 0)}</span><span>{item.p95DurationMs.toLocaleString()} ms</span>
          </div>)}
        </div> : <div className="operations-empty"><strong>No API request samples</strong><small>Route-level results appear after frontend requests are observed.</small></div>}
      </article>

      <article className="operations-panel frontend-actions-panel"><header><div><span className="page-kicker">{t('operations.userActions')}</span><h2>{t('operations.trackedActivity')}</h2></div><span>{telemetry.actions.length} {t('operations.eventTypes')}</span></header>
        {telemetry.actions.length ? <div className="frontend-action-list" role="list">{telemetry.actions.map((action, index) => <div role="listitem" key={action.name}><i>{index + 1}</i><span><strong>{ACTION_LABELS[action.name] ?? action.name}</strong><small>{action.name}</small></span><b>{action.count.toLocaleString()}</b></div>)}</div> : <div className="operations-empty">User actions will appear after workspace activity.</div>}
      </article>

      <article className="operations-panel frontend-vitals-panel"><header><div><span className="page-kicker">{t('operations.experience')}</span><h2>{t('operations.performance')}</h2></div><span>p75</span></header>
        {telemetry.webVitals.length ? <div className="frontend-vitals-list">{telemetry.webVitals.map((vital) => { const quality = performanceQuality(vital.metricName, vital.p75Value); return <div key={`${vital.metricName}-${vital.unit}`}><span>{vital.metricName}<em data-quality={quality}>{quality.replace('-', ' ')}</em></span><strong>{vital.p75Value.toLocaleString()}{vital.unit === 'ms' ? ' ms' : ''}</strong><small>{vital.count.toLocaleString()} samples</small></div> })}</div> : <div className="operations-empty"><span className="operations-empty-mark" aria-hidden="true">⌁</span><strong>No performance samples</strong><small>LCP, INP, CLS, FCP and TTFB appear after supported browsers render and interact with a page.</small></div>}
      </article>

      <article className="operations-panel frontend-vital-routes-panel"><header><div><span className="page-kicker">{t('operations.experience')}</span><h2>Web Vitals by page</h2></div><span>p75 · test progress</span></header>
        {telemetry.webVitalRoutes.length ? <div className="frontend-vital-route-table" role="table" aria-label="Web Vitals aggregated by page route">
          <div role="row" className="frontend-vital-route-head"><span>Page route</span><span>Metric</span><span>P75</span><span>Samples</span></div>
          {telemetry.webVitalRoutes.map((item) => { const quality = performanceQuality(item.metricName, item.p75Value); return <div role="row" key={`${item.route}:${item.metricName}:${item.unit}`}>
            <code>{item.route}</code><span><b data-quality={quality}>{item.metricName}</b></span><span>{item.p75Value.toLocaleString()}{item.unit === 'ms' ? ' ms' : ''}</span><span className={item.count < 10 ? 'is-pending' : 'is-ready'}>{item.count.toLocaleString()} / 10</span>
          </div> })}
        </div> : <div className="operations-empty"><strong>No page-level performance samples</strong><small>Directly refresh each route to begin route-by-route measurement.</small></div>}
      </article>

      <article className="operations-panel frontend-recent-panel"><header><div><span className="page-kicker">{t('operations.failureStream')}</span><h2>{t('operations.recentFailures')}</h2></div><span>Latest {telemetry.recentEvents.length}</span></header>
        {telemetry.recentEvents.length ? <div className="frontend-event-table" role="table" aria-label="Recent privacy-safe frontend failures">{telemetry.recentEvents.map((event) => <div role="row" key={event.eventId}><time>{new Date(event.occurredAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</time><span><i data-event="error" />{EVENT_LABELS[event.name] ?? event.name}</span><small><strong>{failureReason(event.dimensions)}</strong> · {dimensionSummary(event.dimensions)}</small><code title={event.sessionId}>session {event.sessionId.slice(0, 6)}</code><em>{event.runId ? `run ${event.runId.slice(0, 6)}` : event.requestId ? `req ${event.requestId.slice(0, 6)}` : '—'}</em></div>)}</div> : <div className="operations-empty"><strong>No frontend failures</strong><small>API, streaming and route failures will appear here.</small></div>}
      </article>
    </section>
  </div>
}

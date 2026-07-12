import { useEffect, useState } from 'react'
import {
  getBffHealth,
  getBffMonitoring,
  getPolicySourceStatus,
  getPythonHealth,
  type ApiError,
} from '../../api'
import type { BffHealth, MonitoringSnapshot, PolicySourceStatus, PythonHealth } from '../../types/api'

type OperationsSnapshot = {
  monitoring: MonitoringSnapshot | null
  bffHealth: BffHealth | null
  pythonHealth: PythonHealth | null
  policySource: PolicySourceStatus | null
}

const emptySnapshot: OperationsSnapshot = {
  monitoring: null,
  bffHealth: null,
  pythonHealth: null,
  policySource: null,
}

function statusLabel(value?: string | null) {
  return value ?? 'unknown'
}

export function OperationsView() {
  const [snapshot, setSnapshot] = useState<OperationsSnapshot>(emptySnapshot)
  const [isLoading, setIsLoading] = useState(true)
  const [isAutoRefreshEnabled, setIsAutoRefreshEnabled] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function refresh(signal?: AbortSignal) {
    setIsLoading(true)
    setError(null)
    try {
      const [monitoring, bffHealth, pythonHealth, policySource] = await Promise.all([
        getBffMonitoring(signal),
        getBffHealth(signal),
        getPythonHealth(signal),
        getPolicySourceStatus(signal),
      ])
      setSnapshot({ monitoring, bffHealth, pythonHealth, policySource })
    } catch (cause) {
      setError((cause as ApiError).message ?? 'Failed to load operations data')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    void refresh(controller.signal)
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!isAutoRefreshEnabled) return

    const timer = window.setInterval(() => void refresh(), 15000)
    return () => window.clearInterval(timer)
  }, [isAutoRefreshEnabled])

  const { monitoring, bffHealth, pythonHealth, policySource } = snapshot

  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">BFF layer</p>
          <h1>Traffic and reliability</h1>
          <p className="header-copy">Inspect BFF health, Python upstream health, GOV.UK source status, and route traffic.</p>
        </div>
      </section>

      <section className="dashboard-card wide">
        <div className="section-heading">
          <h2>Runtime checks</h2>
          <div className="button-row">
            <button type="button" onClick={() => setIsAutoRefreshEnabled((value) => !value)}>
              Auto refresh {isAutoRefreshEnabled ? 'on' : 'off'}
            </button>
            <button type="button" onClick={() => void refresh()}>
              Refresh
            </button>
          </div>
        </div>
        {error ? <div className="error-banner">{error}</div> : null}
        {isLoading ? <p className="muted">Loading operations snapshot...</p> : null}
      </section>

      <section className="dashboard-card">
        <h2>BFF health</h2>
        <strong className="large-number">{statusLabel(bffHealth?.status)}</strong>
        <p className="muted">{bffHealth ? `${bffHealth.service} · ${bffHealth.uptimeSeconds}s uptime` : 'No BFF health yet.'}</p>
      </section>

      <section className="dashboard-card">
        <h2>Python health</h2>
        <strong className="large-number">{statusLabel(pythonHealth?.status)}</strong>
        <p className="muted">
          {pythonHealth ? `${pythonHealth.reachable ? 'reachable' : 'unreachable'} · ${pythonHealth.latencyMs}ms` : 'No Python health yet.'}
        </p>
      </section>

      <section className="dashboard-card">
        <h2>Policy source</h2>
        <strong className="large-number">{statusLabel(policySource?.status)}</strong>
        <p className="muted">{policySource ? `${policySource.pageCount} pages · ${policySource.source}` : 'No policy source status yet.'}</p>
      </section>

      <section className="dashboard-card">
        <h2>Error rate</h2>
        <strong className="large-number">{monitoring ? `${Math.round(monitoring.errorRate * 100)}%` : 'n/a'}</strong>
        <p className="muted">{monitoring ? `${monitoring.totalRequests} requests · ${monitoring.totalErrors} errors` : 'No monitoring data yet.'}</p>
      </section>

      <section className="dashboard-card wide">
        <h2>Chat lifecycle</h2>
        <div className="metric-strip">
          {(monitoring?.chat ?? []).map((item) => (
            <div key={item.status}>
              <span>{item.status}</span>
              <strong>{item.count}</strong>
            </div>
          ))}
          {!monitoring?.chat?.length ? <p className="muted">No chat lifecycle events recorded yet.</p> : null}
        </div>
      </section>

      <section className="dashboard-card wide">
        <h2>Upstream</h2>
        <div className="operations-table upstream-table">
          {(monitoring?.upstream ?? []).map((item) => (
            <div key={`${item.service}-${item.operation}`}>
              <span>{item.service}</span>
              <strong>{item.operation}</strong>
              <em>{item.avgDurationMs}ms avg</em>
              <em>{Math.round(item.errorRate * 100)}% errors</em>
              <em>{item.timeoutCount} timeouts</em>
            </div>
          ))}
          {!monitoring?.upstream?.length ? <p className="muted">No upstream calls have been recorded yet.</p> : null}
        </div>
      </section>

      <section className="dashboard-card wide">
        <h2>Routes</h2>
        <div className="operations-table route-table">
          {(monitoring?.routes ?? []).map((route) => (
            <div key={`${route.method}-${route.path}`}>
              <span>{route.method}</span>
              <strong>{route.path}</strong>
              <em>{route.count} calls</em>
              <em>{route.avgDurationMs}ms avg</em>
              <em>{route.lastStatusCode ?? 'n/a'}</em>
            </div>
          ))}
          {!monitoring?.routes.length ? <p className="muted">No BFF traffic has been recorded yet.</p> : null}
        </div>
      </section>

      <section className="dashboard-card wide">
        <h2>Recent requests</h2>
        <div className="operations-table request-table">
          {(monitoring?.recentRequests ?? []).slice(0, 12).map((request) => (
            <div key={`${request.method}-${request.path}-${request.timestamp}`}>
              <span>{request.method}</span>
              <strong>{request.path}</strong>
              <em>{request.statusCode}</em>
              <em>{request.durationMs}ms</em>
              <em>{request.ok ? 'ok' : 'failed'}</em>
            </div>
          ))}
          {!monitoring?.recentRequests?.length ? <p className="muted">No recent requests yet.</p> : null}
        </div>
      </section>
    </div>
  )
}

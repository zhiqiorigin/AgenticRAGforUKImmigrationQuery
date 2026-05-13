import { useEffect } from 'react'
import { useChatStore } from '../../store/useChatStore'

export function OperationsView() {
  const metrics = useChatStore((state) => state.metrics)
  const refreshMetrics = useChatStore((state) => state.refreshMetrics)

  useEffect(() => {
    void refreshMetrics()
    const timer = window.setInterval(() => void refreshMetrics(), 15000)
    return () => window.clearInterval(timer)
  }, [refreshMetrics])

  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">BFF layer</p>
          <h1>Traffic and reliability</h1>
          <p className="header-copy">Watch proxy traffic, route latency, and backend error pressure.</p>
        </div>
      </section>
      <section className="dashboard-card">
        <h2>Request Volume</h2>
        <strong className="large-number">{metrics?.totalRequests ?? 0}</strong>
      </section>
      <section className="dashboard-card">
        <h2>Error Rate</h2>
        <strong className="large-number">{metrics ? `${Math.round(metrics.errorRate * 100)}%` : 'n/a'}</strong>
      </section>
      <section className="dashboard-card wide">
        <div className="section-heading">
          <h2>Routes</h2>
          <button type="button" onClick={() => void refreshMetrics()}>
            Refresh
          </button>
        </div>
        <div className="operations-table">
          {(metrics?.routes ?? []).map((route) => (
            <div key={`${route.method}-${route.path}`}>
              <span>{route.method}</span>
              <strong>{route.path}</strong>
              <em>{route.avgDurationMs}ms avg</em>
              <em>{route.errorCount} errors</em>
            </div>
          ))}
          {!metrics?.routes.length ? <p className="muted">No BFF traffic has been recorded yet.</p> : null}
        </div>
      </section>
    </div>
  )
}

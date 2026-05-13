import type { MetricsSnapshot, QueryResponse } from '../../../types/api'

export function AssistantActivityCard({
  latestResponse,
  metrics,
  messageCount,
}: {
  latestResponse?: QueryResponse
  metrics: MetricsSnapshot | null
  messageCount: number
}) {
  return (
    <section className="dashboard-card">
      <h2>Assistant Activity</h2>
      <div className="metric-strip">
        <div>
          <span>Messages</span>
          <strong>{messageCount}</strong>
        </div>
        <div>
          <span>Citations</span>
          <strong>{latestResponse?.citations.length ?? 0}</strong>
        </div>
        <div>
          <span>BFF errors</span>
          <strong>{metrics?.totalErrors ?? 0}</strong>
        </div>
      </div>
    </section>
  )
}

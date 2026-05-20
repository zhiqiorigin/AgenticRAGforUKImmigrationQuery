import { KeyValue } from '../../../components/KeyValue'
import type { ChatMode, ConversationContext, MetricsSnapshot, WorkspaceView } from '../../../types/api'
import { WORKSPACE_NAV_ITEMS } from '../constants'

export function Sidebar({
  activeView,
  mode,
  metrics,
  context,
  onViewChange,
  onModeChange,
  onReset,
}: {
  activeView: WorkspaceView
  mode: ChatMode
  metrics: MetricsSnapshot | null
  context: ConversationContext
  onViewChange: (view: WorkspaceView) => void
  onModeChange: (mode: ChatMode) => void
  onReset: () => void
}) {
  return (
    <aside className="sidebar">
      <div className="brand-block">
        <div className="brand-mark">UK</div>
        <div>
          <strong>UKVisaCompass</strong>
          <span>Policy assistant</span>
        </div>
      </div>

      <div className="side-nav" aria-label="Workspace sections">
        {WORKSPACE_NAV_ITEMS.map((item) => (
          <button
            className={activeView === item.id ? 'active' : ''}
            key={item.id}
            onClick={() => onViewChange(item.id)}
            type="button"
          >
            <span>{item.label}</span>
            <em>{item.meta}</em>
          </button>
        ))}
      </div>

      <section className="panel-section">
        <h2>Mode</h2>
        <div className="segmented-control">
          <button
            className={mode === 'agentic' ? 'active' : ''}
            onClick={() => onModeChange('agentic')}
            type="button"
          >
            Agentic
          </button>
          <button
            className={mode === 'rag' ? 'active' : ''}
            onClick={() => onModeChange('rag')}
            type="button"
          >
            RAG
          </button>
        </div>
      </section>

      <section className="panel-section">
        <div className="section-heading">
          <h2>Context</h2>
          <button className="ghost-button" type="button" onClick={onReset}>
            Reset
          </button>
        </div>
        <KeyValue label="Category" value={context.category ?? 'none'} />
        <KeyValue label="Intent" value={context.prior_intent ?? 'none'} />
        <pre className="facts-box">{JSON.stringify(context.known_facts, null, 2)}</pre>
      </section>

      <section className="panel-section">
        <h2>BFF Traffic</h2>
        <div className="metric-grid">
          <div className="metric-card">
            <span>Requests</span>
            <strong>{metrics?.totalRequests ?? 0}</strong>
          </div>
          <div className="metric-card">
            <span>Errors</span>
            <strong>{metrics?.totalErrors ?? 0}</strong>
          </div>
          <div className="metric-card wide">
            <span>Error rate</span>
            <strong>{metrics ? `${Math.round(metrics.errorRate * 100)}%` : 'n/a'}</strong>
          </div>
        </div>
        <div className="route-list">
          {metrics?.routes.slice(0, 4).map((route) => (
            <div className="route-row" key={`${route.method}-${route.path}`}>
              <span>{route.method}</span>
              <strong>{route.path}</strong>
              <em>{route.avgDurationMs}ms</em>
            </div>
          ))}
        </div>
      </section>
    </aside>
  )
}

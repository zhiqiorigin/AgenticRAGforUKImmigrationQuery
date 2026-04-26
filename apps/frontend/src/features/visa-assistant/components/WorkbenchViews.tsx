import { StatusPill } from '../../../components/StatusPill'
import type { Message, MetricsSnapshot, QueryResponse } from '../../../types/api'
import { MATERIAL_GROUPS, POLICY_AREAS, REVIEW_CHECKS } from '../constants'
import { Composer } from './Composer'
import { MessageList } from './MessageList'
import { QuestionRail } from './QuestionRail'

export function OverviewView({
  latestResponse,
  metrics,
  messageCount,
  onOpenAssistant,
}: {
  latestResponse?: QueryResponse
  metrics: MetricsSnapshot | null
  messageCount: number
  onOpenAssistant: () => void
}) {
  const citations = latestResponse?.citations.length ?? 0
  const status = latestResponse?.agent_state.verification_status ?? 'not_applicable'

  return (
    <div className="workspace-grid">
      <section className="hero-workspace">
        <div>
          <p className="eyebrow">UK Visa Helper</p>
          <h1>英国签证理解小助手</h1>
          <p className="header-copy">
            One workspace for policy Q&A, material planning, evidence review, and BFF traffic monitoring.
          </p>
        </div>
        <div className="passport-card" aria-hidden="true">
          <span>ENTRY CLEARANCE</span>
          <strong>UK</strong>
          <em>Policy checked</em>
        </div>
      </section>

      <section className="command-board">
        <button type="button" onClick={onOpenAssistant}>
          <span>Ask policy question</span>
          <strong>Open assistant</strong>
        </button>
        <button type="button">
          <span>Build application pack</span>
          <strong>Prepare materials</strong>
        </button>
        <button type="button">
          <span>Inspect answer quality</span>
          <strong>Run review</strong>
        </button>
      </section>

      <section className="dashboard-card case-card">
        <div className="section-heading">
          <h2>Case Snapshot</h2>
          <StatusPill status={status} />
        </div>
        <div className="case-timeline">
          <span className="done">Route detected</span>
          <span className={latestResponse?.agent_state.needs_clarification ? 'pending' : 'done'}>Facts checked</span>
          <span className={citations > 0 ? 'done' : 'pending'}>Evidence attached</span>
          <span>Final answer review</span>
        </div>
      </section>

      <section className="dashboard-card">
        <h2>Assistant Activity</h2>
        <div className="metric-strip">
          <div>
            <span>Messages</span>
            <strong>{messageCount}</strong>
          </div>
          <div>
            <span>Citations</span>
            <strong>{citations}</strong>
          </div>
          <div>
            <span>BFF errors</span>
            <strong>{metrics?.totalErrors ?? 0}</strong>
          </div>
        </div>
      </section>

      <section className="dashboard-card wide">
        <h2>Next Actions</h2>
        <div className="action-list">
          <span>Confirm visa route and applicant location.</span>
          <span>Generate material checklist for the selected route.</span>
          <span>Ask the Q&A agent for policy-sensitive requirements.</span>
          <span>Review unsupported claims before presenting the final answer.</span>
        </div>
      </section>
    </div>
  )
}

export function AssistantView({
  questions,
  messages,
  isLoading,
  error,
  question,
  onPick,
  onChange,
  onSubmit,
}: {
  questions: string[]
  messages: Message[]
  isLoading: boolean
  error: string | null
  question: string
  onPick: (question: string) => void
  onChange: (question: string) => void
  onSubmit: () => void
}) {
  return (
    <>
      <section className="assistant-focus">
        <div>
          <p className="eyebrow">Policy Q&A</p>
          <h1>Ask with evidence</h1>
          <p className="header-copy">
            The Q&A agent should rely on policy documents, ask clarifying questions, and expose citations.
          </p>
        </div>
      </section>
      <QuestionRail questions={questions} onPick={onPick} />
      <MessageList messages={messages} isLoading={isLoading} />
      {error ? <div className="error-banner">{error}</div> : null}
      <Composer value={question} isLoading={isLoading} onChange={onChange} onSubmit={onSubmit} />
    </>
  )
}

export function MaterialsView() {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Content generation agent</p>
          <h1>Material preparation planner</h1>
          <p className="header-copy">
            Use this area for non-policy document preparation, checklist drafting, and applicant progress tracking.
          </p>
        </div>
      </section>
      {MATERIAL_GROUPS.map((group) => (
        <section className="dashboard-card" key={group.title}>
          <div className="section-heading">
            <h2>{group.title}</h2>
            <strong className="progress-label">{group.progress}%</strong>
          </div>
          <div className="progress-track">
            <span style={{ width: `${group.progress}%` }} />
          </div>
          <ul className="compact-list">
            {group.items.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}

export function PolicyLibraryView() {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">RAG namespace</p>
          <h1>Policy knowledge library</h1>
          <p className="header-copy">
            Monitor which policy namespaces are available for retrieval and citation-grounded answers.
          </p>
        </div>
      </section>
      {POLICY_AREAS.map((area) => (
        <section className="policy-card" key={area.namespace}>
          <span>{area.namespace}</span>
          <strong>{area.name}</strong>
          <p>{area.documents} indexed documents</p>
          <em>{area.freshness}</em>
        </section>
      ))}
    </div>
  )
}

export function ReviewView({ latestResponse }: { latestResponse?: QueryResponse }) {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Evaluation agent</p>
          <h1>Reliability review</h1>
          <p className="header-copy">
            The final agent checks whether the answer is supported enough to show to the user.
          </p>
        </div>
      </section>
      {REVIEW_CHECKS.map((check) => (
        <section className="review-card" key={check.label}>
          <span>{check.status}</span>
          <strong>{check.label}</strong>
          <div className="progress-track">
            <span style={{ width: `${check.score}%` }} />
          </div>
          <em>{check.score}/100</em>
        </section>
      ))}
      <section className="dashboard-card wide">
        <h2>Latest Review Notes</h2>
        <ul className="compact-list">
          {(latestResponse?.agent_state.verification_checks ?? ['No answer has been reviewed yet.']).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(latestResponse?.agent_state.unsupported_claims ?? []).map((claim) => (
            <li className="danger" key={claim}>{claim}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}

export function OperationsView({ metrics }: { metrics: MetricsSnapshot | null }) {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">BFF layer</p>
          <h1>Traffic and reliability</h1>
          <p className="header-copy">
            Watch proxy traffic, route latency, and backend error pressure from the NestJS BFF.
          </p>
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
        <h2>Routes</h2>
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

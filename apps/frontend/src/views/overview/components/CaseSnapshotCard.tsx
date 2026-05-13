import { StatusPill } from '../../../components/StatusPill'
import type { QueryResponse } from '../../../types/api'

export function CaseSnapshotCard({ latestResponse }: { latestResponse?: QueryResponse }) {
  const citations = latestResponse?.citations.length ?? 0
  const status = latestResponse?.agent_state.verification_status ?? 'not_applicable'

  return (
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
  )
}

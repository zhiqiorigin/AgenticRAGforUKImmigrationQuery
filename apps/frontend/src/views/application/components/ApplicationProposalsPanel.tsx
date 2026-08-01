import { WorkflowProposalReview } from '../../../components/workflow/WorkflowProposalReview'
import type { WorkflowProposal } from '../../../features/application/types'

type ApplicationProposalsPanelProps = {
  proposals: WorkflowProposal[]
  selectedId?: string
}

export function ApplicationProposalsPanel({
  proposals,
  selectedId,
}: ApplicationProposalsPanelProps) {
  const orderedProposals = selectedId
    ? [...proposals].sort(
        (left, right) => Number(right.id === selectedId) - Number(left.id === selectedId),
      )
    : proposals

  return (
    <section className="tab-panel proposal-tab">
      <header className="tab-section-header">
        <div>
          <span className="page-kicker">AI 建议</span>
          <h2>确认后再更改申请</h2>
          <p>在你确认之前，建议不会影响正式申请信息。</p>
        </div>
      </header>
      {orderedProposals.map((proposal) => (
        <WorkflowProposalReview proposal={proposal} variant="full" key={proposal.id} />
      ))}
      {!orderedProposals.length ? (
        <div className="large-empty">
          <strong>当前没有需要确认的变更</strong>
          <p>AI 对话发现可能影响申请的信息后，会在这里生成待确认建议。</p>
        </div>
      ) : null}
    </section>
  )
}

import { WorkflowProposalReview } from '../../../components/workflow/WorkflowProposalReview'
import {
  isActionableWorkflowProposal,
  type WorkflowProposal,
} from '../../../features/application/types'

type ApplicationProposalsPanelProps = {
  proposals: WorkflowProposal[]
  selectedId?: string
}

export function ApplicationProposalsPanel({
  proposals,
  selectedId,
}: ApplicationProposalsPanelProps) {
  const actionableProposals = proposals.filter(isActionableWorkflowProposal)
  const orderedProposals = selectedId
    ? [...actionableProposals].sort(
        (left, right) => Number(right.id === selectedId) - Number(left.id === selectedId),
      )
    : actionableProposals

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
          <strong>当前没有需要比较的 AI 建议</strong>
          <p>只有新的 AI 修改建议需要你确认时，这里才会显示比较内容。</p>
        </div>
      ) : null}
    </section>
  )
}

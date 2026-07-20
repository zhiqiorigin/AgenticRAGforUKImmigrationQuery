import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { WorkflowChange, WorkflowProposal } from '../../features/application/types'
import { useApplicationStore } from '../../store/useApplicationStore'

function changeLabel(change: WorkflowChange) {
  if (change.severity === 'conflict') return 'Conflict'
  if (change.operation === 'add') return 'New'
  if (change.operation === 'remove') return 'Remove'
  return 'Update'
}

export function WorkflowProposalReview({ proposal, variant }: { proposal: WorkflowProposal; variant: 'compact' | 'full' }) {
  const navigate = useNavigate()
  const applicationVersion = useApplicationStore((state) => state.application?.version)
  const decide = useApplicationStore((state) => state.decideProposalChange)
  const apply = useApplicationStore((state) => state.applyProposal)
  const reject = useApplicationStore((state) => state.rejectProposal)
  const [isExpanded, setIsExpanded] = useState(variant === 'full')
  const isClosed = proposal.status === 'accepted' || proposal.status === 'rejected'
  const isStale = !isClosed && (proposal.status === 'stale' || applicationVersion !== proposal.baseWorkflowVersion)
  const pendingCount = proposal.changes.filter((change) => change.decision === 'pending').length
  const acceptedCount = proposal.changes.filter((change) => change.decision === 'accept' || change.decision === 'edited').length
  const conflictCount = proposal.changes.filter((change) => change.severity === 'conflict').length
  const canApply = !isStale && pendingCount === 0 && proposal.status !== 'accepted' && proposal.status !== 'rejected'

  const summary = useMemo(() => {
    const update = proposal.changes.filter((change) => change.operation === 'update').length
    const add = proposal.changes.filter((change) => change.operation === 'add').length
    return [conflictCount ? `${conflictCount} conflict${conflictCount === 1 ? '' : 's'}` : '', update ? `${update} update${update === 1 ? '' : 's'}` : '', add ? `${add} new` : '']
      .filter(Boolean)
      .join(' · ')
  }, [conflictCount, proposal.changes])

  return (
    <section className={`workflow-proposal-review ${variant}`} aria-label="AI application changes">
      <div className="proposal-summary-row">
        <div>
          <span className="proposal-kicker">AI application suggestion</span>
          <strong>{proposal.changes.length} possible changes</strong>
          <p>{summary || 'Review suggested application changes'} · based on version {proposal.baseWorkflowVersion}</p>
        </div>
        {proposal.status === 'accepted' ? <span className="proposal-status accepted">Applied</span> : null}
        {proposal.status === 'rejected' ? <span className="proposal-status rejected">Rejected</span> : null}
        {isStale ? <span className="proposal-status stale">Needs comparison</span> : null}
      </div>

      {proposal.status !== 'accepted' && proposal.status !== 'rejected' ? (
        <div className="proposal-summary-actions">
          <button className="primary-action" type="button" onClick={() => setIsExpanded((value) => !value)} aria-expanded={isExpanded}>
            {isExpanded ? 'Collapse review' : 'Expand and review'}
          </button>
          {variant === 'compact' ? (
            <button
              className="secondary-action"
              type="button"
              onClick={() => void navigate(`/workspace/application?tab=proposals&proposal=${proposal.id}`)}
            >
              Continue in My application
            </button>
          ) : null}
        </div>
      ) : null}

      {isExpanded ? (
        <div className="proposal-change-list">
          {isStale ? (
            <div className="proposal-warning">
              Your application is now version {applicationVersion}. This suggestion was created from version {proposal.baseWorkflowVersion} and cannot be applied without comparing again.
            </div>
          ) : null}
          {proposal.changes.map((change) => (
            <article className="proposal-change-card" data-severity={change.severity} key={change.id}>
              <header>
                <span>{changeLabel(change)}</span>
                <strong>{change.title}</strong>
              </header>
              <div className="proposal-values">
                <div>
                  <span>Current application</span>
                  <strong>{change.currentValue ?? 'Not present'}</strong>
                </div>
                <div>
                  <span>AI suggestion</span>
                  <strong>{change.proposedValue ?? 'Remove'}</strong>
                </div>
              </div>
              <p>{change.reason}</p>
              {change.impact ? <p className="proposal-impact"><strong>Impact:</strong> {change.impact}</p> : null}
              {change.decision === 'edited' ? (
                <label className="proposal-edit-field">
                  <span>Edited value</span>
                  <input
                    value={change.editedValue ?? ''}
                    onChange={(event) => decide(proposal.id, change.id, 'edited', event.target.value)}
                  />
                </label>
              ) : null}
              <div className="proposal-decision-row" role="group" aria-label={`Decision for ${change.title}`}>
                <button
                  type="button"
                  className={change.decision === 'reject' ? 'selected' : ''}
                  onClick={() => decide(proposal.id, change.id, 'reject')}
                  disabled={isStale}
                >
                  Keep current
                </button>
                <button
                  type="button"
                  className={change.decision === 'accept' ? 'selected' : ''}
                  onClick={() => decide(proposal.id, change.id, 'accept')}
                  disabled={isStale}
                >
                  Use suggestion
                </button>
                <button
                  type="button"
                  className={change.decision === 'edited' ? 'selected' : ''}
                  onClick={() => decide(proposal.id, change.id, 'edited', change.editedValue ?? change.proposedValue ?? '')}
                  disabled={isStale}
                >
                  Edit first
                </button>
              </div>
            </article>
          ))}
          <div className="proposal-review-footer">
            <span>{pendingCount ? `${pendingCount} decisions remaining` : `${acceptedCount} changes selected`}</span>
            <div>
              <button type="button" className="secondary-action" onClick={() => reject(proposal.id)} disabled={isStale}>
                Reject proposal
              </button>
              <button type="button" className="primary-action" onClick={() => apply(proposal.id)} disabled={!canApply}>
                Confirm selected changes
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  )
}

import type { ApplicationActionReceipt } from '../../types/api'
import type { WorkflowProposal } from '../../features/application/types'

export function ApplicationActionReceiptCard({
  receipt,
  proposal,
}: {
  receipt: ApplicationActionReceipt
  proposal?: WorkflowProposal
}) {
  const applied = receipt.type === 'changes_applied'
  const title = applied
    ? 'Changes applied'
    : receipt.type === 'changes_rejected'
      ? 'Suggestions rejected'
      : receipt.type === 'proposal_conflict'
        ? 'Application changed'
        : receipt.type === 'proposal_stale'
          ? 'Suggestion is out of date'
          : 'Changes were not applied'
  const appliedChanges = applied && proposal
    ? proposal.changes.filter(
        (change) => change.decision === 'accept' || change.decision === 'edited',
      )
    : []

  return (
    <section
      className={`application-action-receipt ${applied ? 'success' : 'warning'}`}
      aria-label="Application change result"
      aria-live="polite"
    >
      <header className="application-action-receipt-header">
        <span className="application-action-receipt-icon" aria-hidden="true">
          {applied ? (
            <svg viewBox="0 0 20 20">
              <path d="m5.2 10.2 3 3.1 6.7-7" />
            </svg>
          ) : (
            <svg viewBox="0 0 20 20">
              <path d="M10 5.5v5" />
              <path d="M10 14.2h.01" />
            </svg>
          )}
        </span>
        <span className="application-action-receipt-heading">
          <small>Application update</small>
          <strong>{title}</strong>
        </span>
      </header>
      <p className="application-action-receipt-summary">
        {applied
          ? `${receipt.affectedFieldCount} change${receipt.affectedFieldCount === 1 ? '' : 's'} applied to ${receipt.applicationTitle}.`
          : `No changes were applied to ${receipt.applicationTitle}.`}
      </p>
      {appliedChanges.length ? (
        <ul className="application-action-receipt-changes">
          {appliedChanges.map((change) => (
            <li key={change.id}>
              <span>{change.title}</span>
              <span className="application-action-receipt-diff">
                <del>{change.currentValue || 'Not provided'}</del>
                <svg aria-hidden="true" viewBox="0 0 16 16">
                  <path d="M3 8h9" />
                  <path d="m9 5 3 3-3 3" />
                </svg>
                <ins>
                  {change.decision === 'edited'
                    ? change.editedValue || 'Cleared'
                    : change.proposedValue || 'Cleared'}
                </ins>
              </span>
            </li>
          ))}
        </ul>
      ) : null}
      <small className="application-action-receipt-meta">
        Application version {receipt.applicationVersion} · revision {receipt.applicationRevision}
      </small>
    </section>
  )
}

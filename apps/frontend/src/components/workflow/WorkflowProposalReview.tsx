import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { WorkflowChange, WorkflowProposal } from '../../features/application/types'
import { useApplicationStore } from '../../store/useApplicationStore'

function changeLabel(change: WorkflowChange) {
  if (change.severity === 'conflict') return '信息冲突'
  if (change.operation === 'add') return '新增'
  if (change.operation === 'remove') return '移除'
  return '更新'
}

export function WorkflowProposalReview({ proposal, variant }: { proposal: WorkflowProposal; variant: 'compact' | 'full' }) {
  const navigate = useNavigate()
  const applicationRevision = useApplicationStore((state) => state.application?.applicationRevision)
  const actionStatus = useApplicationStore((state) => state.proposalActionStatus[proposal.id] ?? 'idle')
  const decide = useApplicationStore((state) => state.decideProposalChange)
  const apply = useApplicationStore((state) => state.applyProposal)
  const reject = useApplicationStore((state) => state.rejectProposal)
  const [isExpanded, setIsExpanded] = useState(variant === 'full')
  const [editedDrafts, setEditedDrafts] = useState<Record<string, string>>({})
  const isStale = proposal.status === 'stale' || proposal.status === 'expired'
  const isClosed = proposal.status === 'accepted'
    || proposal.status === 'rejected'
    || proposal.status === 'conflicted'
    || isStale
  const pendingCount = proposal.changes.filter((change) => change.decision === 'pending').length
  const acceptedCount = proposal.changes.filter((change) => change.decision === 'accept' || change.decision === 'edited').length
  const conflictCount = proposal.changes.filter((change) => change.severity === 'conflict').length
  const canApply = proposal.status === 'ready_to_apply' && actionStatus === 'idle'

  const summary = useMemo(() => {
    const update = proposal.changes.filter((change) => change.operation === 'update').length
    const add = proposal.changes.filter((change) => change.operation === 'add').length
    return [conflictCount ? `${conflictCount} 项冲突` : '', update ? `${update} 项更新` : '', add ? `${add} 项新增` : '']
      .filter(Boolean)
      .join(' · ')
  }, [conflictCount, proposal.changes])

  return (
    <section className={`workflow-proposal-review ${variant}`} aria-label="AI 申请变更建议">
      <div className="proposal-summary-row">
        <div>
          <span className="proposal-kicker">AI 申请建议</span>
          <strong>{proposal.changes.length} 项可能的变更</strong>
          <p>{summary || '检查申请变更建议'} · 基于 revision {proposal.baseApplicationRevision}</p>
        </div>
        {proposal.status === 'accepted' ? <span className="proposal-status accepted">已应用</span> : null}
        {proposal.status === 'rejected' ? <span className="proposal-status rejected">已拒绝</span> : null}
        {proposal.status === 'conflicted' ? <span className="proposal-status stale">发生冲突</span> : null}
        {isStale ? <span className="proposal-status stale">需要重新比较</span> : null}
      </div>

      {!isClosed ? (
        <div className="proposal-summary-actions">
          <button className="primary-action" type="button" onClick={() => setIsExpanded((value) => !value)} aria-expanded={isExpanded}>
            {isExpanded ? '收起检查' : '展开并检查'}
          </button>
          {variant === 'compact' ? (
            <button
              className="secondary-action"
              type="button"
              onClick={() => void navigate(`/workspace/application?tab=proposals&proposal=${proposal.id}`)}
            >
              前往“我的申请”继续处理
            </button>
          ) : null}
        </div>
      ) : null}

      {isExpanded && !isClosed ? (
        <div className="proposal-change-list">
          {isStale ? (
            <div className="proposal-warning">
              这条建议的模板或依据已经失效。当前 revision 为 {applicationRevision}，正式表单未被修改。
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
                  <span>当前申请信息</span>
                  <strong>{change.currentValue ?? '当前没有此内容'}</strong>
                </div>
                <div>
                  <span>AI 建议</span>
                  <strong>{change.proposedValue ?? '移除此内容'}</strong>
                </div>
              </div>
              <p>{change.reason}</p>
              {change.impact ? <p className="proposal-impact"><strong>影响：</strong> {change.impact}</p> : null}
              {change.decision === 'edited' ? (
                <label className="proposal-edit-field">
                  <span>编辑后的内容</span>
                  <input
                    value={editedDrafts[change.id] ?? change.editedValue ?? ''}
                    onChange={(event) =>
                      setEditedDrafts((current) => ({
                        ...current,
                        [change.id]: event.target.value,
                      }))
                    }
                    onBlur={(event) =>
                      void decide(proposal.id, change.id, 'edited', event.target.value)
                    }
                  />
                </label>
              ) : null}
              <div className="proposal-decision-row" role="group" aria-label={`${change.title}的处理决定`}>
                <button
                  type="button"
                  className={change.decision === 'reject' ? 'selected' : ''}
                  onClick={() => void decide(proposal.id, change.id, 'reject')}
                  disabled={isStale || actionStatus !== 'idle'}
                >
                  保留当前内容
                </button>
                <button
                  type="button"
                  className={change.decision === 'accept' ? 'selected' : ''}
                  onClick={() => void decide(proposal.id, change.id, 'accept')}
                  disabled={isStale || actionStatus !== 'idle'}
                >
                  使用建议
                </button>
                <button
                  type="button"
                  className={change.decision === 'edited' ? 'selected' : ''}
                  onClick={() => void decide(proposal.id, change.id, 'edited', change.editedValue ?? change.proposedValue ?? '')}
                  disabled={isStale || actionStatus !== 'idle'}
                >
                  编辑后使用
                </button>
              </div>
            </article>
          ))}
          <div className="proposal-review-footer">
            <span>{pendingCount ? `还有 ${pendingCount} 项需要决定` : `已选择 ${acceptedCount} 项变更`}</span>
            <div>
              <button type="button" className="secondary-action" onClick={() => void reject(proposal.id)} disabled={isStale || actionStatus !== 'idle'}>
                拒绝全部建议
              </button>
              <button type="button" className="primary-action" onClick={() => void apply(proposal.id)} disabled={!canApply}>
                {actionStatus === 'applying' ? '正在应用…' : '确认所选变更'}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  )
}

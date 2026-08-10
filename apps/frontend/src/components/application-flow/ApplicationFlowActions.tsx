type ApplicationReviewActionProps = {
  label: string
  description: string
  complete: boolean
  workflowStepId?: string
  missingRequiredFields: number
  missingRequiredMaterials: number
  pendingProposals: number
  onOpenFirstMissingField: () => void
  onOpenFirstMissingMaterial: () => void
  onOpenProposals: () => void
  onOpenOfficialGuidance: () => void
  onComplete: (stepId: string) => void
}

export function ApplicationReviewAction({
  label,
  description,
  complete,
  workflowStepId,
  missingRequiredFields,
  missingRequiredMaterials,
  pendingProposals,
  onOpenFirstMissingField,
  onOpenFirstMissingMaterial,
  onOpenProposals,
  onOpenOfficialGuidance,
  onComplete,
}: ApplicationReviewActionProps) {
  const hasBlockers = Boolean(
    missingRequiredFields
    || missingRequiredMaterials
    || pendingProposals,
  )

  return (
    <section className="guided-review-card" data-flow-step-action>
      <h3>{label}</h3>
      <p>{description}</p>
      <div className="guided-review-grid">
        <button type="button" onClick={onOpenFirstMissingField}>
          <span>缺失必填信息</span>
          <strong>{missingRequiredFields}</strong>
        </button>
        <button type="button" onClick={onOpenFirstMissingMaterial}>
          <span>未就绪的必需材料</span>
          <strong>{missingRequiredMaterials}</strong>
        </button>
        {pendingProposals > 0 ? (
          <button type="button" onClick={onOpenProposals}>
            <span>待确认变更</span>
            <strong>{pendingProposals}</strong>
          </button>
        ) : null}
      </div>
      {complete ? (
        <div className="guided-completion-result" role="status">
          <div>
            <span aria-hidden="true">✓</span>
            <div>
              <strong>申请准备清单已完成</strong>
              <p>可使用页面上方“导出”下载准备包；正式填写、支付和提交仍在 GOV.UK 完成。</p>
            </div>
          </div>
          <button
            type="button"
            className="primary-action"
            onClick={onOpenOfficialGuidance}
          >
            查看 GOV.UK 官方申请入口
          </button>
        </div>
      ) : (
        <button
          type="button"
          className="primary-action"
          disabled={hasBlockers || !workflowStepId}
          onClick={() => workflowStepId && onComplete(workflowStepId)}
        >
          生成申请准备结果
        </button>
      )}
    </section>
  )
}

type ApplicationOfficialGuidanceActionProps = {
  label: string
  description: string
  disabled: boolean
  onOpen: () => void
}

export function ApplicationOfficialGuidanceAction({
  label,
  description,
  disabled,
  onOpen,
}: ApplicationOfficialGuidanceActionProps) {
  return (
    <section className="guided-submit-card" data-flow-step-action>
      <span>正式提交</span>
      <h3>{label}</h3>
      <p>{description}</p>
      <button
        type="button"
        className="primary-action"
        disabled={disabled}
        onClick={onOpen}
      >
        打开政策导航并确认官方入口
      </button>
    </section>
  )
}

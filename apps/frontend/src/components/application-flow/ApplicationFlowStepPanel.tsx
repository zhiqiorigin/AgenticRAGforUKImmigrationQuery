import { useEffect, useRef, useState } from 'react'
import type { ApplicationFlowStepConfig } from '../../features/application/workflow-schema'
import { isWorkflowFieldComplete } from '../../features/application/types'
import { ApplicationFieldEditor } from './ApplicationFieldEditor'
import {
  ApplicationOfficialGuidanceAction,
  ApplicationReviewAction,
} from './ApplicationFlowActions'
import { ApplicationFlowFooter } from './ApplicationFlowFooter'
import { ApplicationMaterialUploader } from './ApplicationMaterialUploader'
import type {
  ApplicationFlowRendererProps,
  ResolvedFlowField,
  ResolvedFlowMaterial,
} from './types'
import './ApplicationFlowStepPanel.css'

type ApplicationFlowStepPanelProps = {
  caseId: string
  step: ApplicationFlowStepConfig
  stepIndex: number
  stepCount: number
  complete: boolean
  missingReferences: string[]
  fields: ResolvedFlowField[]
  materials: ResolvedFlowMaterial[]
  missingRequiredFields: number
  missingRequiredMaterials: number
  pendingProposals: number
  canGoBack: boolean
  canGoForward: boolean
  resolveText: ApplicationFlowRendererProps['resolveText']
  materialStatusLabels: ApplicationFlowRendererProps['materialStatusLabels']
  onSaveField: ApplicationFlowRendererProps['onSaveField']
  onMaterialFileSelect: ApplicationFlowRendererProps['onMaterialFileSelect']
  onMaterialFilesCleared: ApplicationFlowRendererProps['onMaterialFilesCleared']
  onStepStatusChange: ApplicationFlowRendererProps['onStepStatusChange']
  onOpenFirstMissingField: () => void
  onOpenFirstMissingMaterial: () => void
  onOpenProposals: ApplicationFlowRendererProps['onOpenProposals']
  onOpenOfficialGuidance: ApplicationFlowRendererProps['onOpenOfficialGuidance']
  onPrevious: () => void
  onNext: () => Promise<boolean>
}

export function ApplicationFlowStepPanel({
  caseId,
  step,
  stepIndex,
  stepCount,
  complete,
  missingReferences,
  fields,
  materials,
  missingRequiredFields,
  missingRequiredMaterials,
  pendingProposals,
  canGoBack,
  canGoForward,
  resolveText,
  materialStatusLabels,
  onSaveField,
  onMaterialFileSelect,
  onMaterialFilesCleared,
  onStepStatusChange,
  onOpenFirstMissingField,
  onOpenFirstMissingMaterial,
  onOpenProposals,
  onOpenOfficialGuidance,
  onPrevious,
  onNext,
}: ApplicationFlowStepPanelProps) {
  const stageRef = useRef<HTMLElement>(null)
  const [advanceAttempted, setAdvanceAttempted] = useState(false)
  const [isSavingProgress, setIsSavingProgress] = useState(false)
  const [saveFailed, setSaveFailed] = useState(false)
  const missingFields = fields.filter(({ field, required }) =>
    required && !isWorkflowFieldComplete(field),
  )
  const missingMaterials = materials.filter(({ material, required }) =>
    required
    && material.status !== 'ready'
    && material.status !== 'not_applicable',
  )
  const hasNextStep = stepIndex < stepCount - 1

  useEffect(() => {
    setAdvanceAttempted(false)
  }, [step.id])

  useEffect(() => {
    if (complete) setAdvanceAttempted(false)
  }, [complete])

  const focusMissingTarget = () => {
    const root = stageRef.current
    if (!root) return

    const firstMissingField = missingFields[0]
    const firstMissingMaterial = missingMaterials[0]
    const target = firstMissingField
      ? root.querySelector<HTMLElement>(`[data-field-id="${firstMissingField.field.id}"]`)
      : firstMissingMaterial
        ? root.querySelector<HTMLElement>(`[data-material-id="${firstMissingMaterial.material.id}"]`)
        : root.querySelector<HTMLElement>('[data-flow-step-action]')

    if (!target) return
    target.scrollIntoView({ behavior: 'smooth', block: 'center' })
    target.classList.add('flow-missing-target')
    window.setTimeout(() => target.classList.remove('flow-missing-target'), 2200)
    window.setTimeout(() => {
      target.querySelector<HTMLElement>(
        'input:not([type="hidden"]), textarea, select, button:not(:disabled)',
      )?.focus({ preventScroll: true })
    }, 250)
  }

  const handleNextAttempt = async () => {
    if (canGoForward) {
      setIsSavingProgress(true)
      setSaveFailed(false)
      try {
        const saved = await onNext()
        setSaveFailed(!saved)
      } catch {
        setSaveFailed(true)
      } finally {
        setIsSavingProgress(false)
      }
      return
    }
    if (!hasNextStep) return
    setAdvanceAttempted(true)
    focusMissingTarget()
  }

  const missingParts = [
    missingFields.length ? `${missingFields.length} 项必填信息` : '',
    missingMaterials.length ? `${missingMaterials.length} 项必需材料` : '',
  ].filter(Boolean)
  const statusMessage = isSavingProgress
    ? '正在保存当前申请进度…'
    : saveFailed
      ? '保存失败，已停留在当前步骤。请检查页面顶部提示后重试。'
      : complete
        ? hasNextStep
      ? '本步骤已经完成，可以继续'
      : '申请准备流程已完成，可导出准备包或前往 GOV.UK'
        : missingParts.length
          ? `${advanceAttempted ? '尚未完成：' : '还需完成：'}${missingParts.join('、')}${advanceAttempted ? '。已定位第一项' : '；点击“下一步”查看'}`
          : advanceAttempted
            ? '请先完成本步骤中的确认操作'
            : '完成本步骤中的确认操作后继续'

  return (
    <section
      ref={stageRef}
      className="guided-flow-stage"
      aria-labelledby={`flow-stage-${step.id}`}
    >
      <div className="guided-flow-stage-content">
        {missingReferences.length ? (
          <div className="flow-config-warning" role="alert">
            流程配置引用了不存在的数据项：{missingReferences.join('、')}
          </div>
        ) : null}

        <header className="guided-flow-stage-header">
          <div>
            <span>第 {stepIndex + 1} 步，共 {stepCount} 步</span>
            <h2 id={`flow-stage-${step.id}`}>{step.title}</h2>
            <p>{step.description}</p>
          </div>
          <span className="guided-stage-status" data-complete={complete}>
            {complete ? '已完成' : '待完成'}
          </span>
        </header>

        {fields.length ? (
          <section className="guided-stage-section">
            <div className="guided-section-heading">
              <div>
                <span>需要填写</span>
                <h3>申请信息</h3>
              </div>
              <strong>
                {fields.filter(({ field }) => isWorkflowFieldComplete(field)).length}/{fields.length}
              </strong>
            </div>
            <div className="field-list">
              {fields.map(({ config, field, required }) => (
                <ApplicationFieldEditor
                  config={config}
                  field={field}
                  required={required}
                  resolveText={resolveText}
                  onSave={onSaveField}
                  key={field.id}
                />
              ))}
            </div>
          </section>
        ) : null}

        {materials.length ? (
          <section className="guided-stage-section">
            <div className="guided-section-heading">
              <div>
                <span>需要提供</span>
                <h3>证明材料</h3>
              </div>
              <strong>{materials.length} 项</strong>
            </div>
            <div className="flow-material-list">
              {materials.map(({ config, material, required }) => (
                <ApplicationMaterialUploader
                  caseId={caseId}
                  config={config}
                  material={material}
                  required={required}
                  statusLabels={materialStatusLabels}
                  resolveText={resolveText}
                  onFileSelect={onMaterialFileSelect}
                  onFilesCleared={onMaterialFilesCleared}
                  key={material.id}
                />
              ))}
            </div>
          </section>
        ) : null}

        {step.action?.type === 'review' ? (
          <ApplicationReviewAction
            label={step.action.label}
            description={step.action.description}
            complete={complete}
            workflowStepId={step.workflowStepId}
            missingRequiredFields={missingRequiredFields}
            missingRequiredMaterials={missingRequiredMaterials}
            pendingProposals={pendingProposals}
            onOpenFirstMissingField={onOpenFirstMissingField}
            onOpenFirstMissingMaterial={onOpenFirstMissingMaterial}
            onOpenProposals={onOpenProposals}
            onOpenOfficialGuidance={onOpenOfficialGuidance}
            onComplete={(stepId) => onStepStatusChange(stepId, 'completed')}
          />
        ) : null}

        {step.action?.type === 'official-guidance' ? (
          <ApplicationOfficialGuidanceAction
            label={step.action.label}
            description={step.action.description}
            disabled={missingRequiredFields > 0 || missingRequiredMaterials > 0}
            onOpen={onOpenOfficialGuidance}
          />
        ) : null}
      </div>

      <ApplicationFlowFooter
        complete={complete}
        hasNextStep={hasNextStep}
        canGoBack={canGoBack}
        canGoForward={canGoForward}
        statusMessage={statusMessage}
        showMissingStatus={advanceAttempted && !complete}
        isSaving={isSavingProgress}
        saveFailed={saveFailed}
        onPrevious={onPrevious}
        onNextAttempt={handleNextAttempt}
      />
    </section>
  )
}

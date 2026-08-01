import { useState, type ComponentType, type FormEvent } from 'react'
import type {
  ApplicationFlowFieldConfig,
  ApplicationFlowMaterialConfig,
  ApplicationFlowStepConfig,
  ApplicationFlowTemplate,
} from '../../../features/application/workflow-schema'
import type {
  CaseWorkflow,
  WorkflowField,
  WorkflowMaterial,
  WorkflowMaterialStatus,
} from '../../../features/application/types'

type FieldControlProps = {
  config: ApplicationFlowFieldConfig
  field: WorkflowField
  inputId: string
  value: string
  onChange: (value: string) => void
}

const FIELD_CONTROL_REGISTRY: Record<ApplicationFlowFieldConfig['component'], ComponentType<FieldControlProps>> = {
  input: ({ config, inputId, value, onChange }) => (
    <input
      id={inputId}
      type={config.inputType ?? 'text'}
      value={value}
      placeholder={config.placeholder}
      required={config.required}
      onChange={(event) => onChange(event.target.value)}
    />
  ),
  textarea: ({ config, inputId, value, onChange }) => (
    <textarea
      id={inputId}
      value={value}
      placeholder={config.placeholder}
      required={config.required}
      rows={4}
      onChange={(event) => onChange(event.target.value)}
    />
  ),
  select: ({ config, inputId, value, onChange }) => (
    <select id={inputId} value={value} required={config.required} onChange={(event) => onChange(event.target.value)}>
      <option value="">{config.placeholder ?? '请选择'}</option>
      {config.options?.map((option) => <option value={option.value} key={option.value}>{option.label}</option>)}
    </select>
  ),
  radio: ({ config, inputId, value, onChange }) => (
    <fieldset className="schema-radio-group" aria-describedby={config.help ? `${inputId}-help` : undefined}>
      <legend className="sr-only">{config.label}</legend>
      {config.options?.map((option, index) => (
        <label data-selected={value === option.value} key={option.value}>
          <input
            id={index === 0 ? inputId : undefined}
            type="radio"
            name={inputId}
            value={option.value}
            checked={value === option.value}
            required={config.required}
            onChange={() => onChange(option.value)}
          />
          <span><strong>{option.label}</strong>{option.description ? <small>{option.description}</small> : null}</span>
        </label>
      ))}
    </fieldset>
  ),
}

type ApplicationFlowRendererProps = {
  application: CaseWorkflow
  template: ApplicationFlowTemplate
  materialStatusLabels: Record<WorkflowMaterialStatus, string>
  resolveText: (value: string | undefined | null) => string
  formatDate: (value: string) => string
  onSaveField: (fieldId: string, value: string) => void
  onMaterialStatusChange: (materialId: string, status: WorkflowMaterialStatus) => void
  onMaterialFileSelect: (materialId: string, fileName: string) => void
  onStepStatusChange: (stepId: string, status: 'completed') => void
  onOpenProposals: () => void
  onOpenOfficialGuidance: () => void
}

function SchemaFieldEditor({
  config,
  field,
  resolveText,
  formatDate,
  onSave,
}: {
  config: ApplicationFlowFieldConfig
  field: WorkflowField
  resolveText: ApplicationFlowRendererProps['resolveText']
  formatDate: ApplicationFlowRendererProps['formatDate']
  onSave: ApplicationFlowRendererProps['onSaveField']
}) {
  const [value, setValue] = useState(field.value)
  const [savedValue, setSavedValue] = useState(field.value)
  const hasChanges = value !== savedValue
  const inputId = `schema-field-${field.id}`
  const Control = FIELD_CONTROL_REGISTRY[config.component]

  const save = (event: FormEvent) => {
    event.preventDefault()
    const normalizedValue = value.trim()
    onSave(field.id, normalizedValue)
    setSavedValue(normalizedValue)
  }

  return (
    <form className="application-field schema-application-field" onSubmit={save} data-status={field.status}>
      <div className="field-heading">
        <label htmlFor={inputId}>{config.label}</label>
        <span>{config.required ? '必填' : '选填'} · {field.status === 'confirmed' ? '已确认' : '缺少信息'}</span>
      </div>
      <Control config={config} field={field} inputId={inputId} value={value} onChange={setValue} />
      {config.help || field.help ? <p id={`${inputId}-help`}>{config.help ?? resolveText(field.help)}</p> : null}
      <div className="field-footer">
        <span>来源：{resolveText(field.source)} · {formatDate(field.updatedAt)}</span>
        {hasChanges ? (
          <div>
            <button type="button" className="text-action" onClick={() => setValue(savedValue)}>取消</button>
            <button type="submit" className="small-primary">保存</button>
          </div>
        ) : null}
      </div>
    </form>
  )
}

function SchemaMaterialUploader({
  config,
  material,
  statusLabels,
  resolveText,
  onStatusChange,
  onFileSelect,
}: {
  config: ApplicationFlowMaterialConfig
  material: WorkflowMaterial
  statusLabels: ApplicationFlowRendererProps['materialStatusLabels']
  resolveText: ApplicationFlowRendererProps['resolveText']
  onStatusChange: ApplicationFlowRendererProps['onMaterialStatusChange']
  onFileSelect: ApplicationFlowRendererProps['onMaterialFileSelect']
}) {
  const inputId = `material-file-${material.id}`
  return (
    <article className="flow-material-card" data-status={material.status}>
      <div className="flow-material-heading">
        <div>
          <span>{resolveText(material.category)} · {config.required ? '必需' : '视情况提供'}</span>
          <h4>{resolveText(material.title)}</h4>
        </div>
        <span className="flow-status-pill">{statusLabels[material.status]}</span>
      </div>
      <p>{resolveText(material.reason)}</p>
      <div className="flow-material-actions">
        <input
          className="sr-only"
          id={inputId}
          type="file"
          accept={config.accept.join(',')}
          multiple={config.multiple}
          onChange={(event) => {
            const files = Array.from(event.target.files ?? [])
            if (files.length) onFileSelect(material.id, files.map((file) => file.name).join('、'))
            event.target.value = ''
          }}
        />
        <label className="flow-upload-action" htmlFor={inputId}>{config.uploadLabel}</label>
        <select value={material.status} onChange={(event) => onStatusChange(material.id, event.target.value as WorkflowMaterialStatus)} aria-label={`${resolveText(material.title)}的准备状态`}>
          {Object.entries(statusLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select>
      </div>
      {material.note ? <p className="flow-selected-file">{material.note}</p> : null}
      <p className="flow-upload-notice">当前试点仅记录所选文件名和准备状态，文件内容尚未上传到服务器。</p>
    </article>
  )
}

function isStepComplete(application: CaseWorkflow, step: ApplicationFlowStepConfig) {
  const fieldsComplete = step.fields.filter((field) => field.required).every((config) =>
    application.fields.some((field) => field.id === config.fieldId && field.status === 'confirmed' && field.value.trim()),
  )
  const materialsComplete = step.materials.filter((material) => material.required).every((config) =>
    application.materials.some((material) => material.id === config.materialId && (material.status === 'ready' || material.status === 'not_applicable')),
  )
  if (step.action) return application.steps.find((item) => item.id === step.workflowStepId)?.status === 'completed'
  return fieldsComplete && materialsComplete
}

export function ApplicationFlowRenderer({
  application,
  template,
  materialStatusLabels,
  resolveText,
  formatDate,
  onSaveField,
  onMaterialStatusChange,
  onMaterialFileSelect,
  onStepStatusChange,
  onOpenProposals,
  onOpenOfficialGuidance,
}: ApplicationFlowRendererProps) {
  const [selectedStepId, setSelectedStepId] = useState(template.steps[0]?.id ?? '')
  const selectedIndex = Math.max(0, template.steps.findIndex((step) => step.id === selectedStepId))
  const selectedStep = template.steps[selectedIndex] ?? template.steps[0]
  if (!selectedStep) return null

  const configuredFieldIds = template.steps.flatMap((step) => step.fields.map((field) => field.fieldId))
  const configuredMaterialIds = template.steps.flatMap((step) => step.materials.map((material) => material.materialId))
  const missingReferences = [
    ...configuredFieldIds.filter((id) => !application.fields.some((field) => field.id === id)),
    ...configuredMaterialIds.filter((id) => !application.materials.some((material) => material.id === id)),
  ]
  const selectedFields = selectedStep.fields.flatMap((config) => {
    const field = application.fields.find((item) => item.id === config.fieldId)
    return field ? [{ config, field }] : []
  })
  const selectedMaterials = selectedStep.materials.flatMap((config) => {
    const material = application.materials.find((item) => item.id === config.materialId)
    return material ? [{ config, material }] : []
  })
  const completedSteps = template.steps.filter((step) => isStepComplete(application, step)).length
  const requiredFields = template.steps.flatMap((step) => step.fields.filter((field) => field.required))
  const requiredMaterials = template.steps.flatMap((step) => step.materials.filter((material) => material.required))
  const missingRequiredFields = requiredFields.filter((config) => application.fields.find((field) => field.id === config.fieldId)?.status !== 'confirmed').length
  const missingRequiredMaterials = requiredMaterials.filter((config) => {
    const status = application.materials.find((material) => material.id === config.materialId)?.status
    return status !== 'ready' && status !== 'not_applicable'
  }).length
  const pendingProposals = application.proposals.filter((proposal) => proposal.status === 'pending_review' || proposal.status === 'partially_reviewed').length
  const selectedComplete = isStepComplete(application, selectedStep)

  const goToStep = (index: number) => {
    const step = template.steps[index]
    if (step) setSelectedStepId(step.id)
  }

  const openFirstMissingField = () => {
    const step = template.steps.find((item) => item.fields.some((config) => config.required && application.fields.find((field) => field.id === config.fieldId)?.status !== 'confirmed'))
    if (step) setSelectedStepId(step.id)
  }

  const openFirstMissingMaterial = () => {
    const step = template.steps.find((item) => item.materials.some((config) => {
      if (!config.required) return false
      const status = application.materials.find((material) => material.id === config.materialId)?.status
      return status !== 'ready' && status !== 'not_applicable'
    }))
    if (step) setSelectedStepId(step.id)
  }

  return (
    <div className="guided-flow-layout">
      <aside className="guided-flow-nav" aria-label={`${template.title}步骤`}>
        <div className="guided-flow-progress">
          <span>申请完成度</span><strong>{completedSteps}/{template.steps.length}</strong>
          <div><span style={{ width: `${(completedSteps / template.steps.length) * 100}%` }} /></div>
        </div>
        <ol>
          {template.steps.map((step, index) => {
            const complete = isStepComplete(application, step)
            return <li key={step.id}><button type="button" data-active={step.id === selectedStep.id} data-complete={complete} onClick={() => setSelectedStepId(step.id)}><span>{complete ? '✓' : index + 1}</span><div><strong>{step.title}</strong><small>{complete ? '已完成' : '待处理'}</small></div></button></li>
          })}
        </ol>
      </aside>

      <section className="guided-flow-stage" aria-labelledby={`flow-stage-${selectedStep.id}`}>
        {missingReferences.length ? <div className="flow-config-warning" role="alert">流程配置引用了不存在的数据项：{missingReferences.join('、')}</div> : null}
        <header className="guided-flow-stage-header">
          <div><span>第 {selectedIndex + 1} 步，共 {template.steps.length} 步</span><h2 id={`flow-stage-${selectedStep.id}`}>{selectedStep.title}</h2><p>{selectedStep.description}</p></div>
          <span className="guided-stage-status" data-complete={selectedComplete}>{selectedComplete ? '已完成' : '待完成'}</span>
        </header>

        {selectedFields.length ? <section className="guided-stage-section"><div className="guided-section-heading"><div><span>需要填写</span><h3>申请信息</h3></div><strong>{selectedFields.filter(({ field }) => field.status === 'confirmed').length}/{selectedFields.length}</strong></div><div className="field-list">{selectedFields.map(({ config, field }) => <SchemaFieldEditor config={config} field={field} resolveText={resolveText} formatDate={formatDate} onSave={onSaveField} key={`${field.id}-${field.updatedAt}`} />)}</div></section> : null}
        {selectedMaterials.length ? <section className="guided-stage-section"><div className="guided-section-heading"><div><span>需要提供</span><h3>证明材料</h3></div><strong>{selectedMaterials.length} 项</strong></div><div className="flow-material-list">{selectedMaterials.map(({ config, material }) => <SchemaMaterialUploader config={config} material={material} statusLabels={materialStatusLabels} resolveText={resolveText} onStatusChange={onMaterialStatusChange} onFileSelect={onMaterialFileSelect} key={material.id} />)}</div></section> : null}

        {selectedStep.action?.type === 'review' ? <section className="guided-review-card"><h3>{selectedStep.action.label}</h3><p>{selectedStep.action.description}</p><div className="guided-review-grid"><button type="button" onClick={openFirstMissingField}><span>缺失必填信息</span><strong>{missingRequiredFields}</strong></button><button type="button" onClick={openFirstMissingMaterial}><span>未就绪的必需材料</span><strong>{missingRequiredMaterials}</strong></button><button type="button" onClick={onOpenProposals}><span>待确认变更</span><strong>{pendingProposals}</strong></button></div><button type="button" className="primary-action" disabled={Boolean(missingRequiredFields || missingRequiredMaterials || pendingProposals)} onClick={() => selectedStep.workflowStepId && onStepStatusChange(selectedStep.workflowStepId, 'completed')}>确认检查完成</button></section> : null}
        {selectedStep.action?.type === 'official-guidance' ? <section className="guided-submit-card"><span>正式提交</span><h3>{selectedStep.action.label}</h3><p>{selectedStep.action.description}</p><button type="button" className="primary-action" disabled={missingRequiredFields > 0 || missingRequiredMaterials > 0} onClick={onOpenOfficialGuidance}>打开政策导航并确认官方入口</button></section> : null}

        <footer className="guided-flow-footer"><button type="button" className="secondary-action" disabled={selectedIndex === 0} onClick={() => goToStep(selectedIndex - 1)}>上一步</button><span>{selectedComplete ? '本步骤已经完成' : '完成本步骤中的必填信息和材料后继续'}</span><button type="button" className="primary-action" disabled={selectedIndex === template.steps.length - 1} onClick={() => goToStep(selectedIndex + 1)}>下一步</button></footer>
      </section>
    </div>
  )
}

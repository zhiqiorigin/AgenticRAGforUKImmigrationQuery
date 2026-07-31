export type ApplicationFlowConditionOperator = 'equals' | 'notEquals' | 'in' | 'notEmpty'

export type ApplicationFlowCondition = {
  fieldId: string
  operator: ApplicationFlowConditionOperator
  value?: string | string[]
}

export type ApplicationFlowPolicySource = {
  id: string
  title: string
  url: string
  publisher: 'GOV.UK'
  updatedAt?: string
}

export type ApplicationFlowOption = {
  value: string
  label: string
  description?: string
}

export type ApplicationFlowValidation = {
  minLength?: number
  maxLength?: number
  min?: number
  max?: number
  pattern?: string
  message?: string
}

export type ApplicationFlowFieldConfig = {
  fieldId: string
  component: 'input' | 'textarea' | 'select' | 'radio'
  dataType: 'text' | 'date' | 'number' | 'money' | 'country' | 'email' | 'tel'
  label: string
  placeholder?: string
  help?: string
  required: boolean
  options?: ApplicationFlowOption[]
  validation?: ApplicationFlowValidation
  visibleWhen?: ApplicationFlowCondition[]
  requiredWhen?: ApplicationFlowCondition[]
  sourceIds?: string[]
}

export type ApplicationFlowMaterialConfig = {
  materialId: string
  component: 'file'
  uploadLabel: string
  accept: string[]
  multiple: boolean
  required: boolean
  visibleWhen?: ApplicationFlowCondition[]
  requiredWhen?: ApplicationFlowCondition[]
  sourceIds?: string[]
}

export type ApplicationFlowAction = {
  type: 'review' | 'official-guidance'
  label: string
  description: string
  sourceIds?: string[]
}

export type ApplicationFlowStepConfig = {
  id: string
  workflowStepId?: string
  title: string
  description: string
  fields: ApplicationFlowFieldConfig[]
  materials: ApplicationFlowMaterialConfig[]
  action?: ApplicationFlowAction
  dependsOn?: string[]
  visibleWhen?: ApplicationFlowCondition[]
  sourceIds?: string[]
}

export type ApplicationFlowTemplate = {
  schemaVersion: 2
  id: string
  route: string
  locale: string
  version: number
  title: string
  description: string
  policySources: ApplicationFlowPolicySource[]
  steps: ApplicationFlowStepConfig[]
}

type UnknownRecord = Record<string, unknown>

function isRecord(value: unknown): value is UnknownRecord {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === 'string' && item.length > 0)
}

function isOption(value: unknown): value is ApplicationFlowOption {
  if (!isRecord(value)) return false
  return typeof value.value === 'string'
    && typeof value.label === 'string'
    && (value.description === undefined || typeof value.description === 'string')
}

function isCondition(value: unknown): value is ApplicationFlowCondition {
  if (!isRecord(value)) return false
  if (typeof value.fieldId !== 'string') return false
  if (value.operator !== 'equals' && value.operator !== 'notEquals' && value.operator !== 'in' && value.operator !== 'notEmpty') return false
  if (value.operator === 'notEmpty') return value.value === undefined
  if (value.operator === 'in') return isStringArray(value.value)
  return typeof value.value === 'string'
}

function areConditions(value: unknown) {
  return value === undefined || (Array.isArray(value) && value.every(isCondition))
}

function isValidation(value: unknown): value is ApplicationFlowValidation {
  if (!isRecord(value)) return false
  return ['minLength', 'maxLength', 'min', 'max'].every((key) => value[key] === undefined || typeof value[key] === 'number')
    && (value.pattern === undefined || typeof value.pattern === 'string')
    && (value.message === undefined || typeof value.message === 'string')
}

function isPolicySource(value: unknown): value is ApplicationFlowPolicySource {
  if (!isRecord(value)) return false
  return typeof value.id === 'string'
    && typeof value.title === 'string'
    && typeof value.url === 'string'
    && value.publisher === 'GOV.UK'
    && (value.updatedAt === undefined || typeof value.updatedAt === 'string')
}

function isFieldConfig(value: unknown): value is ApplicationFlowFieldConfig {
  if (!isRecord(value)) return false
  const componentIsValid = value.component === 'input' || value.component === 'textarea' || value.component === 'select' || value.component === 'radio'
  const dataTypeIsValid = value.dataType === 'text'
    || value.dataType === 'date'
    || value.dataType === 'number'
    || value.dataType === 'money'
    || value.dataType === 'country'
    || value.dataType === 'email'
    || value.dataType === 'tel'
  const optionsAreValid = value.options === undefined || (Array.isArray(value.options) && value.options.every(isOption))
  const optionsArePresentWhenRequired = (value.component !== 'select' && value.component !== 'radio')
    || (Array.isArray(value.options) && value.options.length > 0)

  return typeof value.fieldId === 'string'
    && componentIsValid
    && dataTypeIsValid
    && typeof value.label === 'string'
    && typeof value.required === 'boolean'
    && optionsAreValid
    && optionsArePresentWhenRequired
    && (value.validation === undefined || isValidation(value.validation))
    && areConditions(value.visibleWhen)
    && areConditions(value.requiredWhen)
    && (value.sourceIds === undefined || isStringArray(value.sourceIds))
}

function isMaterialConfig(value: unknown): value is ApplicationFlowMaterialConfig {
  if (!isRecord(value)) return false
  return typeof value.materialId === 'string'
    && value.component === 'file'
    && typeof value.uploadLabel === 'string'
    && isStringArray(value.accept)
    && typeof value.multiple === 'boolean'
    && typeof value.required === 'boolean'
    && areConditions(value.visibleWhen)
    && areConditions(value.requiredWhen)
    && (value.sourceIds === undefined || isStringArray(value.sourceIds))
}

function isAction(value: unknown): value is ApplicationFlowAction {
  if (!isRecord(value)) return false
  return (value.type === 'review' || value.type === 'official-guidance')
    && typeof value.label === 'string'
    && typeof value.description === 'string'
    && (value.sourceIds === undefined || isStringArray(value.sourceIds))
}

function assertUnique(values: string[], label: string) {
  if (new Set(values).size !== values.length) {
    throw new Error(`Application flow template contains duplicate ${label}.`)
  }
}

function referencedSourceIds(step: ApplicationFlowStepConfig) {
  return [
    ...(step.sourceIds ?? []),
    ...(step.action?.sourceIds ?? []),
    ...step.fields.flatMap((field) => field.sourceIds ?? []),
    ...step.materials.flatMap((material) => material.sourceIds ?? []),
  ]
}

function referencedConditionFieldIds(step: ApplicationFlowStepConfig) {
  return [
    ...(step.visibleWhen ?? []),
    ...step.fields.flatMap((field) => [...(field.visibleWhen ?? []), ...(field.requiredWhen ?? [])]),
    ...step.materials.flatMap((material) => [...(material.visibleWhen ?? []), ...(material.requiredWhen ?? [])]),
  ].map((condition) => condition.fieldId)
}

export function parseApplicationFlowTemplate(source: unknown): ApplicationFlowTemplate {
  if (!isRecord(source)) throw new Error('Application flow template must be an object.')
  if (
    source.schemaVersion !== 2
    || typeof source.id !== 'string'
    || typeof source.route !== 'string'
    || typeof source.locale !== 'string'
    || typeof source.version !== 'number'
    || typeof source.title !== 'string'
    || typeof source.description !== 'string'
    || !Array.isArray(source.policySources)
    || !source.policySources.every(isPolicySource)
    || !Array.isArray(source.steps)
  ) {
    throw new Error('Application flow template is missing required v2 metadata.')
  }

  const steps = source.steps.map((rawStep) => {
    if (!isRecord(rawStep)) throw new Error('Application flow step must be an object.')
    if (
      typeof rawStep.id !== 'string'
      || typeof rawStep.title !== 'string'
      || typeof rawStep.description !== 'string'
      || !Array.isArray(rawStep.fields)
      || !rawStep.fields.every(isFieldConfig)
      || !Array.isArray(rawStep.materials)
      || !rawStep.materials.every(isMaterialConfig)
      || (rawStep.action !== undefined && !isAction(rawStep.action))
      || (rawStep.dependsOn !== undefined && !isStringArray(rawStep.dependsOn))
      || !areConditions(rawStep.visibleWhen)
      || (rawStep.sourceIds !== undefined && !isStringArray(rawStep.sourceIds))
    ) {
      throw new Error(`Application flow step ${String(rawStep.id)} is invalid.`)
    }
    return rawStep as ApplicationFlowStepConfig
  })

  const template = { ...source, steps } as ApplicationFlowTemplate
  const sourceIds = template.policySources.map((item) => item.id)
  const stepIds = template.steps.map((step) => step.id)
  const fieldIds = template.steps.flatMap((step) => step.fields.map((field) => field.fieldId))
  const materialIds = template.steps.flatMap((step) => step.materials.map((material) => material.materialId))
  assertUnique(sourceIds, 'policy source ids')
  assertUnique(stepIds, 'step ids')
  assertUnique(fieldIds, 'field ids')
  assertUnique(materialIds, 'material ids')

  const unknownSources = template.steps.flatMap(referencedSourceIds).filter((id) => !sourceIds.includes(id))
  if (unknownSources.length) throw new Error(`Application flow template references unknown policy sources: ${unknownSources.join(', ')}.`)

  const unknownConditionFields = template.steps.flatMap(referencedConditionFieldIds).filter((id) => !fieldIds.includes(id))
  if (unknownConditionFields.length) throw new Error(`Application flow template conditions reference unknown fields: ${unknownConditionFields.join(', ')}.`)

  const unknownStepDependencies = template.steps.flatMap((step) => step.dependsOn ?? []).filter((id) => !stepIds.includes(id))
  if (unknownStepDependencies.length) throw new Error(`Application flow template references unknown step dependencies: ${unknownStepDependencies.join(', ')}.`)

  return template
}

export function evaluateApplicationFlowConditions(
  conditions: ApplicationFlowCondition[] | undefined,
  values: Record<string, string>,
) {
  if (!conditions?.length) return true
  return conditions.every((condition) => {
    const current = values[condition.fieldId]?.trim() ?? ''
    if (condition.operator === 'notEmpty') return Boolean(current)
    if (condition.operator === 'equals') return current === condition.value
    if (condition.operator === 'notEquals') return current !== condition.value
    return Array.isArray(condition.value) && condition.value.includes(current)
  })
}

export type ApplicationFlowOption = {
  value: string
  label: string
  description?: string
}

export type ApplicationFlowFieldConfig = {
  fieldId: string
  component: 'input' | 'textarea' | 'select' | 'radio'
  inputType?: 'text' | 'date' | 'number' | 'email' | 'tel'
  label: string
  placeholder?: string
  help?: string
  required: boolean
  options?: ApplicationFlowOption[]
}

export type ApplicationFlowMaterialConfig = {
  materialId: string
  component: 'file'
  uploadLabel: string
  accept: string[]
  multiple: boolean
  required: boolean
}

export type ApplicationFlowAction = {
  type: 'review' | 'official-guidance'
  label: string
  description: string
}

export type ApplicationFlowStepConfig = {
  id: string
  workflowStepId?: string
  title: string
  description: string
  fields: ApplicationFlowFieldConfig[]
  materials: ApplicationFlowMaterialConfig[]
  action?: ApplicationFlowAction
}

export type ApplicationFlowTemplate = {
  schemaVersion: 1
  id: string
  route: string
  locale: string
  version: number
  title: string
  description: string
  steps: ApplicationFlowStepConfig[]
}

function isOption(value: unknown): value is ApplicationFlowOption {
  if (!value || typeof value !== 'object') return false
  const option = value as Record<string, unknown>
  return typeof option.value === 'string' && typeof option.label === 'string'
}

function isFieldConfig(value: unknown): value is ApplicationFlowFieldConfig {
  if (!value || typeof value !== 'object') return false
  const field = value as Record<string, unknown>
  const componentIsValid = field.component === 'input' || field.component === 'textarea' || field.component === 'select' || field.component === 'radio'
  const optionsAreValid = field.options === undefined || (Array.isArray(field.options) && field.options.every(isOption))
  const optionsArePresentWhenRequired = (field.component !== 'select' && field.component !== 'radio') || (Array.isArray(field.options) && field.options.length > 0)
  return typeof field.fieldId === 'string'
    && componentIsValid
    && typeof field.label === 'string'
    && typeof field.required === 'boolean'
    && optionsAreValid
    && optionsArePresentWhenRequired
}

function isMaterialConfig(value: unknown): value is ApplicationFlowMaterialConfig {
  if (!value || typeof value !== 'object') return false
  const material = value as Record<string, unknown>
  return typeof material.materialId === 'string'
    && material.component === 'file'
    && typeof material.uploadLabel === 'string'
    && Array.isArray(material.accept)
    && material.accept.every((item) => typeof item === 'string')
    && typeof material.multiple === 'boolean'
    && typeof material.required === 'boolean'
}

function isAction(value: unknown): value is ApplicationFlowAction {
  if (!value || typeof value !== 'object') return false
  const action = value as Record<string, unknown>
  return (action.type === 'review' || action.type === 'official-guidance')
    && typeof action.label === 'string'
    && typeof action.description === 'string'
}

function parseFlowTemplate(source: unknown): ApplicationFlowTemplate {
  if (!source || typeof source !== 'object') throw new Error('Application flow template must be an object.')
  const template = source as Record<string, unknown>
  if (
    template.schemaVersion !== 1
    || typeof template.id !== 'string'
    || typeof template.route !== 'string'
    || typeof template.locale !== 'string'
    || typeof template.version !== 'number'
    || typeof template.title !== 'string'
    || typeof template.description !== 'string'
    || !Array.isArray(template.steps)
  ) {
    throw new Error('Application flow template is missing required metadata.')
  }

  const steps = template.steps.map((rawStep) => {
    if (!rawStep || typeof rawStep !== 'object') throw new Error('Application flow step must be an object.')
    const step = rawStep as Record<string, unknown>
    if (
      typeof step.id !== 'string'
      || typeof step.title !== 'string'
      || typeof step.description !== 'string'
      || !Array.isArray(step.fields)
      || !step.fields.every(isFieldConfig)
      || !Array.isArray(step.materials)
      || !step.materials.every(isMaterialConfig)
      || (step.action !== undefined && !isAction(step.action))
    ) {
      throw new Error(`Application flow step ${String(step.id)} is invalid.`)
    }
    return rawStep as ApplicationFlowStepConfig
  })

  return { ...template, steps } as ApplicationFlowTemplate
}

const templateSources = import.meta.glob<unknown>('./workflows/*.json', { eager: true, import: 'default' })
const templates = Object.values(templateSources).map(parseFlowTemplate)

export function getApplicationFlowTemplate(route: string) {
  return templates.find((template) => template.route === route)
}

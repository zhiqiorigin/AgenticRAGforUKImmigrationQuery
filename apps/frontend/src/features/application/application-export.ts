import {
  evaluateApplicationFlowConditions,
  type ApplicationFlowTemplate,
} from './workflow-schema'
import type { CaseWorkflow, WorkflowField } from './types'

export type ApplicationFormExportField = {
  id: string
  label: string
  value: string
  required: boolean
}

export type ApplicationFormExportSection = {
  id: string
  title: string
  fields: ApplicationFormExportField[]
}

export type ApplicationFormExportSnapshot = {
  title: string
  sections: ApplicationFormExportSection[]
}

function displayedFieldValue(
  value: string,
  options?: Array<{ value: string; label: string }>,
) {
  return options?.find((option) => option.value === value)?.label ?? value
}

function fieldIsRequired(
  required: boolean,
  requiredWhen: ApplicationFlowTemplate['steps'][number]['fields'][number]['requiredWhen'],
  values: Record<string, string>,
) {
  return required || (
    Boolean(requiredWhen?.length)
    && evaluateApplicationFlowConditions(requiredWhen, values)
  )
}

function legacySections(application: CaseWorkflow) {
  const sections = new Map<string, WorkflowField[]>()
  application.fields.forEach((field) => {
    const section = field.section.trim() || '申请信息'
    sections.set(section, [...(sections.get(section) ?? []), field])
  })

  return [...sections.entries()].map(([title, fields], index) => ({
    id: `section-${index + 1}`,
    title,
    fields: fields.map((field) => ({
      id: field.id,
      label: field.label || field.id,
      value: field.value,
      required: field.required,
    })),
  }))
}

export function buildApplicationFormExportSnapshot(
  application: CaseWorkflow,
  template?: ApplicationFlowTemplate,
): ApplicationFormExportSnapshot {
  if (!template) {
    return {
      title: application.title,
      sections: legacySections(application),
    }
  }

  const values = Object.fromEntries(
    application.fields.map((field) => [field.id, field.value]),
  )
  const fieldsById = new Map(application.fields.map((field) => [field.id, field]))
  const sections = template.steps
    .filter((step) => evaluateApplicationFlowConditions(step.visibleWhen, values))
    .map((step) => ({
      id: step.id,
      title: step.title,
      fields: step.fields
        .filter((config) =>
          evaluateApplicationFlowConditions(config.visibleWhen, values),
        )
        .flatMap((config) => {
        const field = fieldsById.get(config.fieldId)
        if (!field) return []
        return [{
          id: config.fieldId,
          label: config.label,
          value: displayedFieldValue(field.value, config.options),
          required: fieldIsRequired(config.required, config.requiredWhen, values),
        }]
      }),
    }))
    .filter((section) => section.fields.length > 0)

  return {
    title: template.title,
    sections,
  }
}

import {
  evaluateApplicationFlowConditions,
  type ApplicationFlowFieldConfig,
  type ApplicationFlowMaterialConfig,
  type ApplicationFlowStepConfig,
} from '../../features/application/workflow-schema'
import type { CaseWorkflow } from '../../features/application/types'

export function getApplicationFieldValues(application: CaseWorkflow) {
  return Object.fromEntries(application.fields.map((field) => [field.id, field.value]))
}

export function isFlowFieldRequired(
  config: ApplicationFlowFieldConfig,
  values: Record<string, string>,
) {
  return config.required || (
    Boolean(config.requiredWhen?.length)
    && evaluateApplicationFlowConditions(config.requiredWhen, values)
  )
}

export function isFlowMaterialRequired(
  config: ApplicationFlowMaterialConfig,
  values: Record<string, string>,
) {
  return config.required || (
    Boolean(config.requiredWhen?.length)
    && evaluateApplicationFlowConditions(config.requiredWhen, values)
  )
}

export function getVisibleFlowFields(
  step: ApplicationFlowStepConfig,
  values: Record<string, string>,
) {
  return step.fields.filter((field) =>
    evaluateApplicationFlowConditions(field.visibleWhen, values),
  )
}

export function getVisibleFlowMaterials(
  step: ApplicationFlowStepConfig,
  values: Record<string, string>,
) {
  return step.materials.filter((material) =>
    evaluateApplicationFlowConditions(material.visibleWhen, values),
  )
}

export function isFlowStepComplete(
  application: CaseWorkflow,
  step: ApplicationFlowStepConfig,
  values: Record<string, string>,
) {
  const fieldsComplete = getVisibleFlowFields(step, values)
    .filter((field) => isFlowFieldRequired(field, values))
    .every((config) =>
      application.fields.some((field) =>
        field.id === config.fieldId
        && field.status === 'confirmed'
        && Boolean(field.value.trim()),
      ),
    )

  const materialsComplete = getVisibleFlowMaterials(step, values)
    .filter((material) => isFlowMaterialRequired(material, values))
    .every((config) =>
      application.materials.some((material) =>
        material.id === config.materialId
        && (material.status === 'ready' || material.status === 'not_applicable'),
      ),
    )

  if (step.action) {
    return application.steps.find((item) => item.id === step.workflowStepId)?.status === 'completed'
  }

  return fieldsComplete && materialsComplete
}

export function areFlowStepDependenciesComplete(
  application: CaseWorkflow,
  step: ApplicationFlowStepConfig,
  applicableSteps: ApplicationFlowStepConfig[],
  values: Record<string, string>,
) {
  const dependencyIsComplete = (dependencyId: string, visiting: Set<string>): boolean => {
    const dependency = applicableSteps.find((item) => item.id === dependencyId)
    if (!dependency) return true
    if (visiting.has(dependency.id)) return false
    if (!isFlowStepComplete(application, dependency, values)) return false

    const nextVisiting = new Set(visiting).add(dependency.id)
    return (dependency.dependsOn ?? []).every((parentId) =>
      dependencyIsComplete(parentId, nextVisiting),
    )
  }

  return (step.dependsOn ?? []).every((dependencyId) =>
    dependencyIsComplete(dependencyId, new Set([step.id])),
  )
}

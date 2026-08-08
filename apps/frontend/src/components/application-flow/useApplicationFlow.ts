import { useRef, useState } from 'react'
import { evaluateApplicationFlowConditions } from '../../features/application/workflow-schema'
import type { ApplicationFlowTemplate } from '../../features/application/workflow-schema'
import {
  type ApplicationFlowProgressStep,
  isWorkflowFieldComplete,
  isActionableWorkflowProposal,
  type CaseWorkflow,
} from '../../features/application/types'
import {
  areFlowStepDependenciesComplete,
  getApplicationFieldValues,
  getVisibleFlowFields,
  getVisibleFlowMaterials,
  isFlowFieldRequired,
  isFlowMaterialRequired,
  isFlowStepComplete,
} from './applicationFlowLogic'
import type { ResolvedFlowField, ResolvedFlowMaterial } from './types'

type ApplicationFlowViewModel = {
  applicableSteps: ApplicationFlowTemplate['steps']
  selectedStep: ApplicationFlowTemplate['steps'][number]
  selectedIndex: number
  completedStepIds: Set<string>
  availableStepIds: Set<string>
  missingReferences: string[]
  selectedFields: ResolvedFlowField[]
  selectedMaterials: ResolvedFlowMaterial[]
  missingRequiredFields: number
  missingRequiredMaterials: number
  pendingProposals: number
  selectedComplete: boolean
  canGoForward: boolean
  progressSteps: ApplicationFlowProgressStep[]
  selectStep: (stepId: string) => void
  openFirstMissingField: () => void
  openFirstMissingMaterial: () => void
  goPrevious: () => void
  goNext: () => void
}

export function useApplicationFlow(
  application: CaseWorkflow,
  template: ApplicationFlowTemplate,
): ApplicationFlowViewModel | null {
  const values = getApplicationFieldValues(application)
  const applicableSteps = template.steps.filter((step) =>
    evaluateApplicationFlowConditions(step.visibleWhen, values),
  )
  const completedStepIds = new Set(
    applicableSteps
      .filter((step) =>
        isFlowStepComplete(application, step, values)
        && areFlowStepDependenciesComplete(application, step, applicableSteps, values),
      )
      .map((step) => step.id),
  )
  const availableStepIds = new Set(
    applicableSteps
      .filter((step) =>
        areFlowStepDependenciesComplete(application, step, applicableSteps, values),
      )
      .map((step) => step.id),
  )
  const resumeStepId = applicableSteps.find((step) =>
    availableStepIds.has(step.id) && !completedStepIds.has(step.id),
  )?.id ?? applicableSteps.at(-1)?.id ?? ''
  const [selectedStepId, setSelectedStepId] = useState(resumeStepId)
  const prevResumeStepIdRef = useRef(resumeStepId)

  // When the application or template identity changes, reset to the new
  // resume step. Render-phase sync avoids the need for an effect.
  if (prevResumeStepIdRef.current !== resumeStepId) {
    prevResumeStepIdRef.current = resumeStepId
    setSelectedStepId(resumeStepId)
  }

  const selectedIndex = Math.max(
    0,
    applicableSteps.findIndex((step) => step.id === selectedStepId),
  )
  const selectedStep = applicableSteps[selectedIndex] ?? applicableSteps[0]

  if (!selectedStep) return null

  const configuredFieldIds = template.steps.flatMap((step) =>
    step.fields.map((field) => field.fieldId),
  )
  const configuredMaterialIds = template.steps.flatMap((step) =>
    step.materials.map((material) => material.materialId),
  )
  const missingReferences = [
    ...configuredFieldIds.filter((id) =>
      !application.fields.some((field) => field.id === id),
    ),
    ...configuredMaterialIds.filter((id) =>
      !application.materials.some((material) => material.id === id),
    ),
  ]

  const selectedFields: ResolvedFlowField[] = getVisibleFlowFields(
    selectedStep,
    values,
  ).flatMap((config) => {
    const field = application.fields.find((item) => item.id === config.fieldId)
    return field
      ? [{ config, field, required: isFlowFieldRequired(config, values) }]
      : []
  })
  const selectedMaterials: ResolvedFlowMaterial[] = getVisibleFlowMaterials(
    selectedStep,
    values,
  ).flatMap((config) => {
    const material = application.materials.find(
      (item) => item.id === config.materialId,
    )
    return material
      ? [{ config, material, required: isFlowMaterialRequired(config, values) }]
      : []
  })

  const requiredFields = applicableSteps.flatMap((step) =>
    getVisibleFlowFields(step, values)
      .filter((field) => isFlowFieldRequired(field, values)),
  )
  const requiredMaterials = applicableSteps.flatMap((step) =>
    getVisibleFlowMaterials(step, values)
      .filter((material) => isFlowMaterialRequired(material, values)),
  )
  const missingRequiredFields = requiredFields.filter((config) =>
    !application.fields.some((field) =>
      field.id === config.fieldId && isWorkflowFieldComplete(field),
    ),
  ).length
  const missingRequiredMaterials = requiredMaterials.filter((config) => {
    const status = application.materials.find(
      (material) => material.id === config.materialId,
    )?.status
    return status !== 'ready' && status !== 'not_applicable'
  }).length
  const pendingProposals = application.proposals.filter(
    isActionableWorkflowProposal,
  ).length

  const selectedComplete = completedStepIds.has(selectedStep.id)
  const nextStep = applicableSteps[selectedIndex + 1]
  const firstIncompleteStepId = applicableSteps.find(
    (step) => !completedStepIds.has(step.id) && availableStepIds.has(step.id),
  )?.id
  const progressSteps: ApplicationFlowProgressStep[] = applicableSteps.map((step) => ({
    id: step.id,
    title: step.title,
    status: completedStepIds.has(step.id)
      ? 'completed'
      : !availableStepIds.has(step.id)
        ? 'blocked'
        : step.id === firstIncompleteStepId
          ? 'in_progress'
          : 'not_started',
  }))

  const openFirstMissingField = () => {
    const step = applicableSteps.find((item) =>
      getVisibleFlowFields(item, values).some((config) =>
        isFlowFieldRequired(config, values)
        && !application.fields.some((field) =>
          field.id === config.fieldId && isWorkflowFieldComplete(field),
        ),
      ),
    )
    if (step) setSelectedStepId(step.id)
  }

  const openFirstMissingMaterial = () => {
    const step = applicableSteps.find((item) =>
      getVisibleFlowMaterials(item, values).some((config) => {
        if (!isFlowMaterialRequired(config, values)) return false
        const status = application.materials.find(
          (material) => material.id === config.materialId,
        )?.status
        return status !== 'ready' && status !== 'not_applicable'
      }),
    )
    if (step) setSelectedStepId(step.id)
  }

  return {
    applicableSteps,
    selectedStep,
    selectedIndex,
    completedStepIds,
    availableStepIds,
    missingReferences,
    selectedFields,
    selectedMaterials,
    missingRequiredFields,
    missingRequiredMaterials,
    pendingProposals,
    selectedComplete,
    canGoForward: Boolean(
      nextStep
      && selectedComplete
      && availableStepIds.has(nextStep.id),
    ),
    progressSteps,
    selectStep: setSelectedStepId,
    openFirstMissingField,
    openFirstMissingMaterial,
    goPrevious: () => setSelectedStepId(applicableSteps[selectedIndex - 1].id),
    goNext: () => setSelectedStepId(applicableSteps[selectedIndex + 1].id),
  }
}

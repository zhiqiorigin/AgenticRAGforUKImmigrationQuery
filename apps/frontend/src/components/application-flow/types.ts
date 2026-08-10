import type {
  ApplicationFlowFieldConfig,
  ApplicationFlowMaterialConfig,
  ApplicationFlowTemplate,
} from '../../features/application/workflow-schema'
import type {
  CaseWorkflow,
  ApplicationFlowProgressStep,
  WorkflowField,
  WorkflowMaterial,
  WorkflowMaterialStatus,
} from '../../features/application/types'

export type ApplicationFlowRendererProps = {
  application: CaseWorkflow
  template: ApplicationFlowTemplate
  materialStatusLabels: Record<WorkflowMaterialStatus, string>
  resolveText: (value: string | undefined | null) => string
  onSaveField: (fieldId: string, value: string) => void
  onMaterialFileSelect: (materialId: string, fileName: string) => void
  onMaterialFilesCleared: (materialId: string) => void
  onStepStatusChange: (stepId: string, status: 'completed') => void
  onSaveProgress: () => Promise<boolean>
  onFlowProgressChange: (steps: ApplicationFlowProgressStep[]) => void
  onOpenProposals: () => void
  onOpenOfficialGuidance: () => void
}

export type ResolvedFlowField = {
  config: ApplicationFlowFieldConfig
  field: WorkflowField
  required: boolean
}

export type ResolvedFlowMaterial = {
  config: ApplicationFlowMaterialConfig
  material: WorkflowMaterial
  required: boolean
}

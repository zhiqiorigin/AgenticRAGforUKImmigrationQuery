import { ApplicationFlowNavigation } from './ApplicationFlowNavigation'
import { ApplicationFlowStepPanel } from './ApplicationFlowStepPanel'
import type { ApplicationFlowRendererProps } from './types'
import { useApplicationFlow } from './useApplicationFlow'

export function ApplicationFlowRenderer({
  application,
  template,
  materialStatusLabels,
  resolveText,
  onSaveField,
  onMaterialFileSelect,
  onMaterialFilesCleared,
  onStepStatusChange,
  onOpenProposals,
  onOpenOfficialGuidance,
}: ApplicationFlowRendererProps) {
  const flow = useApplicationFlow(application, template)
  if (!flow) return null

  return (
    <div className="guided-flow-layout">
      <ApplicationFlowNavigation
        title={template.title}
        steps={flow.applicableSteps}
        sources={template.policySources}
        selectedStepId={flow.selectedStep.id}
        completedStepIds={flow.completedStepIds}
        availableStepIds={flow.availableStepIds}
        onSelectStep={flow.selectStep}
      />
      <ApplicationFlowStepPanel
        caseId={application.id}
        step={flow.selectedStep}
        stepIndex={flow.selectedIndex}
        stepCount={flow.applicableSteps.length}
        complete={flow.selectedComplete}
        missingReferences={flow.missingReferences}
        fields={flow.selectedFields}
        materials={flow.selectedMaterials}
        missingRequiredFields={flow.missingRequiredFields}
        missingRequiredMaterials={flow.missingRequiredMaterials}
        pendingProposals={flow.pendingProposals}
        canGoBack={flow.selectedIndex > 0}
        canGoForward={flow.canGoForward}
        resolveText={resolveText}
        materialStatusLabels={materialStatusLabels}
        onSaveField={onSaveField}
        onMaterialFileSelect={onMaterialFileSelect}
        onMaterialFilesCleared={onMaterialFilesCleared}
        onStepStatusChange={onStepStatusChange}
        onOpenFirstMissingField={flow.openFirstMissingField}
        onOpenFirstMissingMaterial={flow.openFirstMissingMaterial}
        onOpenProposals={onOpenProposals}
        onOpenOfficialGuidance={onOpenOfficialGuidance}
        onPrevious={flow.goPrevious}
        onNext={flow.goNext}
      />
    </div>
  )
}

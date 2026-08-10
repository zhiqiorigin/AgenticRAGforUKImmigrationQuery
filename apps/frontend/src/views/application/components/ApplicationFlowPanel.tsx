import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApplicationFlowRenderer } from '../../../components/application-flow'
import type {
  WorkflowMaterialStatus,
} from '../../../features/application/types'
import { useApplicationStore } from '../../../store/useApplicationStore'
import { getApplicationFlowTemplate } from '../applicationFlowTemplates'

type ApplicationFlowPanelProps = {
  fallback: ReactNode
  materialStatusLabels: Record<WorkflowMaterialStatus, string>
  resolveText: (value: string | undefined | null) => string
}

export function ApplicationFlowPanel({
  fallback,
  materialStatusLabels,
  resolveText,
}: ApplicationFlowPanelProps) {
  const application = useApplicationStore((state) => state.application)
  const updateField = useApplicationStore((state) => state.updateField)
  const recordMaterialFile = useApplicationStore((state) => state.recordMaterialFile)
  const clearMaterialFiles = useApplicationStore((state) => state.clearMaterialFiles)
  const updateStepStatus = useApplicationStore((state) => state.updateStepStatus)
  const saveApplicationProgress = useApplicationStore((state) => state.saveApplicationProgress)
  const updateFlowProgress = useApplicationStore((state) => state.updateFlowProgress)
  const formConflicts = useApplicationStore((state) => state.formConflicts)
  const navigate = useNavigate()
  const template = application
    ? getApplicationFlowTemplate(
        application.templateId,
        application.templateVersion,
      )
    : undefined

  if (!application || !template) return fallback

  return (
    <>
      {formConflicts.length ? (
        <div className="proposal-warning" role="alert">
          This application changed elsewhere. Review and save these fields again: {formConflicts.join(', ')}.
        </div>
      ) : null}
      <ApplicationFlowRenderer
      application={application}
      template={template}
      materialStatusLabels={materialStatusLabels}
      resolveText={resolveText}
      onSaveField={updateField}
      onMaterialFileSelect={recordMaterialFile}
      onMaterialFilesCleared={clearMaterialFiles}
      onStepStatusChange={(stepId, status) => updateStepStatus(stepId, status)}
      onSaveProgress={saveApplicationProgress}
      onFlowProgressChange={updateFlowProgress}
      onOpenProposals={() => {
        void navigate('/workspace/application?tab=proposals')
      }}
      onOpenOfficialGuidance={() => {
        if (application.route === 'Student visa') {
          window.open(
            'https://www.gov.uk/student-visa/apply-online',
            '_blank',
            'noopener,noreferrer',
          )
          return
        }
        if (application.route === 'Standard Visitor visa') {
          window.open(
            'https://www.gov.uk/standard-visitor/apply-standard-visitor-visa',
            '_blank',
            'noopener,noreferrer',
          )
          return
        }
        void navigate('/workspace/policies')
      }}
      />
    </>
  )
}

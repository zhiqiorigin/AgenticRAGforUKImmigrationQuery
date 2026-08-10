import { parseApplicationFlowTemplate } from '../../features/application/workflow-schema'
import familyTemplateSource from './workflows/family.json'
import skilledWorkerTemplateSource from './workflows/skilled-worker.json'
import studentTemplateSource from './workflows/student.json'
import visitorTemplateSource from './workflows/visitor.json'
import { canonicalTemplateId } from '@ukimmigrationcompass/application-domain'

const applicationFlowTemplates = [
  studentTemplateSource,
  skilledWorkerTemplateSource,
  familyTemplateSource,
  visitorTemplateSource,
].map(parseApplicationFlowTemplate)

export function getApplicationFlowTemplate(
  templateId: string,
  templateVersion: number,
) {
  const canonicalId = canonicalTemplateId(templateId)
  return applicationFlowTemplates.find(
    (template) =>
      template.id === canonicalId && template.version === templateVersion,
  )
}

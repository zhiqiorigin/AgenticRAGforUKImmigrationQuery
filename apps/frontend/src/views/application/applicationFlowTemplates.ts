import { parseApplicationFlowTemplate } from '../../features/application/workflow-schema'
import familyTemplateSource from './workflows/family.json'
import skilledWorkerTemplateSource from './workflows/skilled-worker.json'
import studentTemplateSource from './workflows/student.json'
import visitorTemplateSource from './workflows/visitor.json'

const applicationFlowTemplates = [
  studentTemplateSource,
  skilledWorkerTemplateSource,
  familyTemplateSource,
  visitorTemplateSource,
].map(parseApplicationFlowTemplate)

export function getApplicationFlowTemplate(route: string) {
  return applicationFlowTemplates.find((template) => template.route === route)
}

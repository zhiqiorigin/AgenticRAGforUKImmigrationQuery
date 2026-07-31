import type { ApplicationFlowFieldConfig } from '../../../features/application/workflow-schema'

export type ApplicationFieldControlProps = {
  config: ApplicationFlowFieldConfig
  inputId: string
  value: string
  required: boolean
  onChange: (value: string) => void
}

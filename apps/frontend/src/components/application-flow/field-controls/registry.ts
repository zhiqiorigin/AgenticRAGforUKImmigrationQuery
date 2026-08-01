import type { ComponentType } from 'react'
import type { ApplicationFlowFieldConfig } from '../../../features/application/workflow-schema'
import { InputFieldControl } from './InputFieldControl'
import { RadioFieldControl } from './RadioFieldControl'
import { SelectFieldControl } from './SelectFieldControl'
import { TextareaFieldControl } from './TextareaFieldControl'
import type { ApplicationFieldControlProps } from './types'

export const APPLICATION_FIELD_CONTROL_REGISTRY: Record<
  ApplicationFlowFieldConfig['component'],
  ComponentType<ApplicationFieldControlProps>
> = {
  input: InputFieldControl,
  textarea: TextareaFieldControl,
  select: SelectFieldControl,
  radio: RadioFieldControl,
}

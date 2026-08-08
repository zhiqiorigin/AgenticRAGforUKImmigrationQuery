import {
  useCallback,
  useEffect,
  useState,
  type FocusEvent,
  type FormEvent,
} from 'react'
import { APPLICATION_FIELD_CONTROL_REGISTRY } from './field-controls/registry'
import { getEffectiveWorkflowFieldStatus } from '../../features/application/types'
import type { ApplicationFlowRendererProps, ResolvedFlowField } from './types'

type ApplicationFieldEditorProps = ResolvedFlowField & {
  resolveText: ApplicationFlowRendererProps['resolveText']
  onSave: ApplicationFlowRendererProps['onSaveField']
}

export function ApplicationFieldEditor({
  config,
  field,
  required,
  resolveText,
  onSave,
}: ApplicationFieldEditorProps) {
  const [value, setValue] = useState(field.value)
  const [savedValue, setSavedValue] = useState(field.value)
  const inputId = `schema-field-${field.id}`
  const Control = APPLICATION_FIELD_CONTROL_REGISTRY[config.component]
  const savesImmediately = config.component === 'radio' || config.component === 'select'
  const effectiveStatus = getEffectiveWorkflowFieldStatus({
    value,
    status: field.status,
  })
  const statusLabel = effectiveStatus === 'confirmed'
    ? '已确认'
    : effectiveStatus === 'conflict'
      ? '存在冲突'
      : required
        ? '缺少信息'
        : '未填写'

  const commitValue = useCallback((nextValue: string) => {
    const normalizedValue = nextValue.trim()
    if (normalizedValue === savedValue) return

    setSavedValue(normalizedValue)
    onSave(field.id, normalizedValue)
  }, [field.id, onSave, savedValue])

  // Sync local editing state when external field.value changes (e.g. from a
  // proposal update). Key-based remounting would lose in-progress edits.
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setValue(field.value)
    setSavedValue(field.value)
    /* eslint-enable react-hooks/set-state-in-effect */
  }, [field.value])

  useEffect(() => {
    if (savesImmediately || value.trim() === savedValue) return

    const timeoutId = window.setTimeout(() => commitValue(value), 700)
    return () => window.clearTimeout(timeoutId)
  }, [commitValue, savedValue, savesImmediately, value])

  const handleChange = (nextValue: string) => {
    setValue(nextValue)
    if (savesImmediately) commitValue(nextValue)
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    commitValue(value)
  }

  const handleBlur = (event: FocusEvent<HTMLFormElement>) => {
    if (
      !savesImmediately
      && !event.currentTarget.contains(event.relatedTarget as Node | null)
    ) {
      commitValue(value)
    }
  }

  return (
    <form
      className="application-field schema-application-field"
      onSubmit={handleSubmit}
      onBlur={handleBlur}
      data-status={effectiveStatus}
      data-component={config.component}
      data-field-type={config.dataType}
      data-field-id={field.id}
    >
      <div className="field-heading">
        <label htmlFor={inputId}>{config.label}</label>
        <span>
          {required ? '必填' : '选填'} · {statusLabel}
        </span>
      </div>
      <Control
        config={config}
        inputId={inputId}
        value={value}
        required={required}
        onChange={handleChange}
      />
      {config.help || field.help ? (
        <p id={`${inputId}-help`}>{config.help ?? resolveText(field.help)}</p>
      ) : null}
    </form>
  )
}

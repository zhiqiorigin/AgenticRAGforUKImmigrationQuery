import type { ApplicationFieldControlProps } from './types'

export function TextareaFieldControl({
  config,
  inputId,
  value,
  required,
  onChange,
}: ApplicationFieldControlProps) {
  return (
    <textarea
      id={inputId}
      value={value}
      placeholder={config.placeholder}
      required={required}
      minLength={config.validation?.minLength}
      maxLength={config.validation?.maxLength}
      rows={4}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}

import type { ApplicationFieldControlProps } from './types'

export function SelectFieldControl({
  config,
  inputId,
  value,
  required,
  onChange,
}: ApplicationFieldControlProps) {
  return (
    <select
      id={inputId}
      value={value}
      required={required}
      onChange={(event) => onChange(event.target.value)}
    >
      <option value="">{config.placeholder ?? '请选择'}</option>
      {config.options?.map((option) => (
        <option value={option.value} key={option.value}>{option.label}</option>
      ))}
    </select>
  )
}

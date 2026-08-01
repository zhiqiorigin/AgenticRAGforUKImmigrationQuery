import type { ApplicationFieldControlProps } from './types'

export function RadioFieldControl({
  config,
  inputId,
  value,
  required,
  onChange,
}: ApplicationFieldControlProps) {
  return (
    <fieldset
      className="schema-radio-group"
      aria-describedby={config.help ? `${inputId}-help` : undefined}
    >
      <legend className="sr-only">{config.label}</legend>
      {config.options?.map((option, index) => (
        <label data-selected={value === option.value} key={option.value}>
          <input
            id={index === 0 ? inputId : undefined}
            type="radio"
            name={inputId}
            value={option.value}
            checked={value === option.value}
            required={required}
            onChange={() => onChange(option.value)}
          />
          <span>
            <strong>{option.label}</strong>
            {option.description ? <small>{option.description}</small> : null}
          </span>
        </label>
      ))}
    </fieldset>
  )
}

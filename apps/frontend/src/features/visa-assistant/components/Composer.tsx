import type { FormEvent } from 'react'

export function Composer({
  value,
  isLoading,
  onChange,
  onSubmit,
}: {
  value: string
  isLoading: boolean
  onChange: (value: string) => void
  onSubmit: () => void
}) {
  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    onSubmit()
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Ask about UK visa fees, documents, eligibility, or reply to a clarification question..."
        rows={3}
      />
      <button type="submit" disabled={isLoading || !value.trim()}>
        {isLoading ? 'Thinking' : 'Ask'}
      </button>
    </form>
  )
}

export function StatusPill({ status }: { status?: string | null }) {
  const normalized = status ?? 'idle'
  return <span className={`status-pill ${normalized}`}>{normalized}</span>
}

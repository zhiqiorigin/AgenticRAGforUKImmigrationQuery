import { POLICY_AREAS } from '../../features/visa-assistant/constants'

export function PolicyLibraryView() {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">RAG source control</p>
          <h1>Policy knowledge library</h1>
          <p className="header-copy">
            Inspect which immigration policy namespaces are available for retrieval and citation-grounded answers.
          </p>
        </div>
      </section>
      {POLICY_AREAS.map((area) => (
        <section className="policy-card" key={area.namespace}>
          <span>{area.namespace}</span>
          <strong>{area.name}</strong>
          <p>{area.documents} indexed documents</p>
          <em>{area.freshness}</em>
        </section>
      ))}
    </div>
  )
}

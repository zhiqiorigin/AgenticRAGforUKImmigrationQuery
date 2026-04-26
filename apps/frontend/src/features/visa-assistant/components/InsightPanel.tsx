import { KeyValue } from '../../../components/KeyValue'
import { StatusPill } from '../../../components/StatusPill'
import type { QueryResponse } from '../../../types/api'

export function InsightPanel({ response }: { response?: QueryResponse }) {
  const agentState = response?.agent_state

  return (
    <aside className="insight-panel">
      <div className="evidence-header">
        <span>Evidence desk</span>
        <strong>{response?.citations.length ?? 0} sources</strong>
      </div>

      <section className="panel-section">
        <h2>Agent State</h2>
        <KeyValue label="Tool" value={agentState?.selected_tool ?? 'none'} />
        <KeyValue label="Namespace" value={agentState?.selected_namespace ?? 'none'} />
        <KeyValue label="Rule" value={agentState?.matched_rule_id ?? 'none'} />
        <KeyValue label="Clarify" value={agentState?.needs_clarification ? 'yes' : 'no'} />
        {agentState?.next_question ? (
          <div className="notice-block">{agentState.next_question}</div>
        ) : null}
      </section>

      <section className="panel-section">
        <h2>Verification</h2>
        <StatusPill status={agentState?.verification_status} />
        <ul className="compact-list">
          {(agentState?.verification_checks ?? []).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(agentState?.unsupported_claims ?? []).map((claim) => (
            <li className="danger" key={claim}>{claim}</li>
          ))}
        </ul>
      </section>

      <section className="panel-section citations-section">
        <h2>Citations</h2>
        {response?.citations.length ? (
          response.citations.map((citation) => (
            <a className="citation-card" href={citation.url} key={citation.source_id} target="_blank">
              <strong>{citation.title}</strong>
              <span>{citation.section_title ?? citation.category ?? 'GOV.UK'}</span>
              <p>{citation.snippet}</p>
            </a>
          ))
        ) : (
          <p className="muted">No citations yet.</p>
        )}
      </section>
    </aside>
  )
}

import { KeyValue } from '../../../components/KeyValue'
import { StatusPill } from '../../../components/StatusPill'
import type { Citation, QueryResponse } from '../../../types/api'

function citationHref(citation: Citation) {
  return citation.policyPageId
    ? `/workspace/policy-library?pageId=${encodeURIComponent(citation.policyPageId)}`
    : citation.url
}

function isExternalCitation(citation: Citation) {
  return !citation.policyPageId && Boolean(citation.url)
}

export function InsightPanel({ response }: { response?: QueryResponse }) {
  const agentState = response?.agentState

  return (
    <aside className="insight-panel">
      <div className="evidence-header">
        <span>Evidence desk</span>
        <strong>{response?.citations.length ?? 0} sources</strong>
      </div>

      <section className="panel-section">
        <h2>Agent State</h2>
        <KeyValue label="Tool" value={agentState?.selectedTool ?? 'none'} />
        <KeyValue label="Topic" value={agentState?.selectedTopicName ?? agentState?.selectedTopicSlug ?? 'none'} />
        <KeyValue label="Rule" value={agentState?.matchedRuleId ?? 'none'} />
        <KeyValue label="Clarify" value={agentState?.needsClarification ? 'yes' : 'no'} />
        {agentState?.nextQuestion ? (
          <div className="notice-block">{agentState.nextQuestion}</div>
        ) : null}
      </section>

      <section className="panel-section">
        <h2>Verification</h2>
        <StatusPill status={agentState?.verificationStatus} />
        <ul className="compact-list">
          {(agentState?.verificationChecks ?? []).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(agentState?.unsupportedClaims ?? []).map((claim) => (
            <li className="danger" key={claim}>{claim}</li>
          ))}
        </ul>
      </section>

      <section className="panel-section citations-section">
        <h2>Citations</h2>
        {response?.citations.length ? (
          response.citations.map((citation) => (
            <a
              className="citation-card"
              href={citationHref(citation)}
              key={citation.id ?? citation.sourceId}
              target={isExternalCitation(citation) ? '_blank' : undefined}
              rel={isExternalCitation(citation) ? 'noreferrer' : undefined}
            >
              <strong>{citation.title}</strong>
              <span>{citation.sectionTitle ?? citation.category ?? 'GOV.UK'}</span>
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

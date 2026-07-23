import type { Citation, QueryResponse } from '../../types/api'

function citationHref(citation: Citation) {
  return citation.policyPageId
    ? `/workspace/policy-library?pageId=${encodeURIComponent(citation.policyPageId)}`
    : citation.url
}

function citationHost(citation: Citation) {
  if (citation.policyPageId) return 'UK Visa Compass policy library'
  try {
    return new URL(citation.url).hostname.replace(/^www\./, '')
  } catch {
    return 'GOV.UK'
  }
}

function reliabilityCopy(response: QueryResponse) {
  const level = response.agentState.evidenceSufficiency ?? response.agentState.verificationStatus
  if (level === 'supported') {
    return {
      level: 'supported',
      title: 'Supported by relevant sources',
      detail: 'GOV.UK evidence is attached to this answer.',
    }
  }
  if (level === 'partially_supported') {
    return {
      level: 'partial',
      title: 'Partially supported',
      detail: 'Some details may need additional evidence or context.',
    }
  }
  return {
    level: response.citations.length ? 'review' : 'insufficient',
    title: response.citations.length ? 'Sources available for review' : 'No supporting sources attached',
    detail: response.citations.length
      ? 'Check the cited pages before relying on policy-sensitive details.'
      : 'Treat this answer as general guidance until evidence is available.',
  }
}

export function EvidenceDisclosure({ response }: { response: QueryResponse }) {
  const reliability = reliabilityCopy(response)
  const citations = response.citations.slice(0, 3)

  if (!citations.length) {
    return (
      <section className="chat-evidence-summary-only" data-level={reliability.level} aria-label="Answer evidence status">
        <span className="evidence-status-icon" aria-hidden="true">!</span>
        <span><strong>{reliability.title}</strong><small>{reliability.detail}</small></span>
      </section>
    )
  }

  return (
    <details className="chat-evidence" data-level={reliability.level} open>
      <summary>
        <span className="evidence-status-icon" aria-hidden="true">✓</span>
        <span className="evidence-summary-copy">
          <strong>{reliability.title}</strong>
          <small>{response.citations.length} GOV.UK source{response.citations.length === 1 ? '' : 's'}</small>
        </span>
        <span className="evidence-expand-label">Sources</span>
        <span className="evidence-chevron" aria-hidden="true" />
      </summary>
      <div className="evidence-disclosure-body">
        <header>
          <div><span>Evidence</span><h3>GOV.UK sources</h3></div>
          <p>{reliability.detail}</p>
        </header>
        <ol>
          {citations.map((citation, index) => (
            <li key={citation.id ?? citation.sourceId}>
              <span className="evidence-source-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
              <a
                href={citationHref(citation)}
                target={citation.policyPageId ? undefined : '_blank'}
                rel={citation.policyPageId ? undefined : 'noreferrer'}
              >
                <strong>{citation.title}</strong>
                <span>{citation.sectionTitle ?? citation.category ?? citationHost(citation)} · {citationHost(citation)}</span>
                {citation.snippet ? <p>{citation.snippet}</p> : null}
              </a>
            </li>
          ))}
        </ol>
        {response.citations.length > citations.length ? (
          <p className="evidence-more-count">+{response.citations.length - citations.length} additional source{response.citations.length - citations.length === 1 ? '' : 's'}</p>
        ) : null}
      </div>
    </details>
  )
}

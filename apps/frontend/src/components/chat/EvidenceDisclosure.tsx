import { Link } from 'react-router-dom'
import type { Citation, QueryResponse } from '../../types/api'
import { useTranslation } from '../../i18n/useTranslation'
import { emitTelemetry } from '../../features/telemetry'
import { ChatMarkdown } from './ChatMarkdown'

function citationHref(citation: Citation) {
  return `/workspace/policies?pageId=${encodeURIComponent(citation.policyPageId ?? '')}`
}

function citationHost(citation: Citation, policyLibraryLabel: string) {
  if (citation.policyPageId) return policyLibraryLabel
  try {
    return new URL(citation.url).hostname.replace(/^www\./, '')
  } catch {
    return 'GOV.UK'
  }
}

function reliabilityCopy(response: QueryResponse, t: (key: string) => string) {
  const level = response.agentState.evidenceSufficiency ?? response.agentState.verificationStatus
  if (level === 'supported') {
    return {
      level: 'supported',
      title: t('chat.evidence.supportedTitle'),
      detail: t('chat.evidence.supportedDetail'),
    }
  }
  if (level === 'partially_supported') {
    return {
      level: 'partial',
      title: t('chat.evidence.partialTitle'),
      detail: t('chat.evidence.partialDetail'),
    }
  }
  return {
    level: response.citations.length ? 'review' : 'insufficient',
    title: response.citations.length
      ? t('chat.evidence.reviewTitle')
      : t('chat.evidence.insufficientTitle'),
    detail: response.citations.length
      ? t('chat.evidence.reviewDetail')
      : t('chat.evidence.insufficientDetail'),
  }
}

export function EvidenceDisclosure({ response }: { response: QueryResponse }) {
  const { t } = useTranslation()

  if (response.agentState.mode === 'vision') return null
  const isApplicationWorkflowResponse = Boolean(
    response.applicationTaskMode
      || response.applicationProposal
      || response.applicationProposalUnavailable
      || response.applicationCaseSelection
      || response.selectedApplicationCaseRef,
  )
  if (isApplicationWorkflowResponse) return null
  const reliability = reliabilityCopy(response, t)
  const citations = response.citations
  const policyLibraryLabel = t('chat.evidence.policyLibrary')
  const sourceCountLabel = citations.length === 1
    ? t('chat.evidence.sourceSingular')
    : t('chat.evidence.sourcePlural')

  if (!citations.length) {
    return (
      <section className="chat-evidence-summary-only" data-level={reliability.level} aria-label={t('chat.evidence.aria')}>
        <span className="evidence-status-icon" aria-hidden="true">!</span>
        <span><strong>{reliability.title}</strong><small>{reliability.detail}</small></span>
      </section>
    )
  }

  return (
    <details className="chat-evidence" data-level={reliability.level}>
      <summary>
        <span className="evidence-status-icon" aria-hidden="true">✓</span>
        <span className="evidence-summary-copy">
          <strong>{reliability.title}</strong>
          <small>{response.citations.length} {sourceCountLabel}</small>
        </span>
        <span className="evidence-expand-label">{t('chat.evidence.expand')}</span>
        <span className="evidence-chevron" aria-hidden="true" />
      </summary>
      <div className="evidence-disclosure-body">
        <header>
          <div><span>{t('chat.evidence.eyebrow')}</span><h3>{t('chat.evidence.heading')}</h3></div>
          <p>{reliability.detail}</p>
        </header>
        <ol>
          {citations.map((citation, index) => (
            <li key={citation.id ?? citation.sourceId}>
              <span className="evidence-source-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
              <details className="evidence-source-card">
                <summary>
                  <span className="evidence-source-mark" aria-hidden="true">
                    <svg viewBox="0 0 16 16"><path d="M4 1.75h5l3 3v9.5H4z" /><path d="M9 1.75v3h3M6.25 8h3.5M6.25 10.5h3.5" /></svg>
                  </span>
                <div className="evidence-source-copy">
                  <strong>{citation.title}</strong>
                  <span>{citation.sectionTitle ?? citation.category ?? citationHost(citation, policyLibraryLabel)} · {citationHost(citation, policyLibraryLabel)}</span>
                </div>
                <span className="evidence-source-chevron" aria-hidden="true" />
                </summary>
                <div className="evidence-source-details">
                  {citation.snippet ? <ChatMarkdown content={citation.snippet} /> : null}
                <div className="evidence-source-actions">
                  {citation.policyPageId ? <Link onClick={() => emitTelemetry('citation.opened', { source: 'policy_library' })} to={citationHref(citation)}>{t('chat.evidence.viewPolicy')}</Link> : null}
                  {citation.url ? <a onClick={() => emitTelemetry('citation.opened', { source: 'govuk' })} href={citation.url} target="_blank" rel="noreferrer">{t('chat.evidence.openOriginal')} <span aria-hidden="true">↗</span></a> : null}
                </div>
                </div>
              </details>
            </li>
          ))}
        </ol>
      </div>
    </details>
  )
}

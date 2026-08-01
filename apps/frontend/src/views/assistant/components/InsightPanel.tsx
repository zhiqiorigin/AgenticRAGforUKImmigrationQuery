import { KeyValue } from '../../../components/KeyValue'
import { StatusPill } from '../../../components/StatusPill'
import { useTranslation } from '../../../i18n/useTranslation'
import { selectCurrentConversation, useConversationStore } from '../../../store/useConversationStore'
import type { Citation } from '../../../types/api'

function citationHref(citation: Citation) {
  return citation.policyPageId
    ? `/workspace/policy-library?pageId=${encodeURIComponent(citation.policyPageId)}`
    : citation.url
}

function isExternalCitation(citation: Citation) {
  return !citation.policyPageId && Boolean(citation.url)
}

export function InsightPanel() {
  const { t } = useTranslation()
  const conversation = useConversationStore(selectCurrentConversation)
  const resetConversation = useConversationStore((state) => state.resetConversation)
  const response = [...(conversation?.messages ?? [])].reverse().find((message) => message.response)?.response
  const agentState = response?.agentState
  const context = conversation?.context ?? { knownFacts: {} }

  return (
    <aside className="insight-panel">
      <div className="evidence-header">
        <span>{t('insight.title')}</span>
        <strong>
          {response?.citations.length ?? 0} {t('insight.sources')}
        </strong>
      </div>

      <section className="panel-section">
        <div className="section-heading">
          <h2>{t('context.title')}</h2>
          <button
            className="ghost-button"
            type="button"
            onClick={() => conversation && resetConversation(conversation.id)}
          >
            {t('context.reset')}
          </button>
        </div>
        <KeyValue label={t('context.category')} value={context.category ?? 'none'} />
        <KeyValue label={t('context.intent')} value={context.priorIntent ?? 'none'} />
        <pre className="facts-box">{JSON.stringify(context.knownFacts, null, 2)}</pre>
      </section>

      <section className="panel-section">
        <h2>{t('insight.agentState')}</h2>
        <KeyValue label="Tool" value={agentState?.selectedTool ?? 'none'} />
        <KeyValue label="Topic" value={agentState?.selectedTopicName ?? agentState?.selectedTopicSlug ?? 'none'} />
        <KeyValue label="Rule" value={agentState?.matchedRuleId ?? 'none'} />
        <KeyValue label="Clarify" value={agentState?.needsClarification ? 'yes' : 'no'} />
        {agentState?.nextQuestion ? <div className="notice-block">{agentState.nextQuestion}</div> : null}
      </section>

      <section className="panel-section">
        <h2>{t('insight.verification')}</h2>
        <StatusPill status={agentState?.verificationStatus} />
        <ul className="compact-list">
          {(agentState?.verificationChecks ?? []).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(agentState?.unsupportedClaims ?? []).map((claim) => (
            <li className="danger" key={claim}>
              {claim}
            </li>
          ))}
        </ul>
      </section>

      <section className="panel-section citations-section">
        <h2>{t('insight.citations')}</h2>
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
          <p className="muted">{t('insight.noCitations')}</p>
        )}
      </section>
    </aside>
  )
}

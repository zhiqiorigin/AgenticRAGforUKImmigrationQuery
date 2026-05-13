import { KeyValue } from '../../../components/KeyValue'
import { StatusPill } from '../../../components/StatusPill'
import { useTranslation } from '../../../i18n/useTranslation'
import { selectCurrentConversation, useConversationStore } from '../../../store/useConversationStore'

export function InsightPanel() {
  const { t } = useTranslation()
  const conversation = useConversationStore(selectCurrentConversation)
  const resetConversation = useConversationStore((state) => state.resetConversation)
  const response = [...(conversation?.messages ?? [])].reverse().find((message) => message.response)?.response
  const agentState = response?.agent_state
  const context = conversation?.context ?? { known_facts: {} }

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
        <KeyValue label={t('context.intent')} value={context.prior_intent ?? 'none'} />
        <pre className="facts-box">{JSON.stringify(context.known_facts, null, 2)}</pre>
      </section>

      <section className="panel-section">
        <h2>{t('insight.agentState')}</h2>
        <KeyValue label="Tool" value={agentState?.selected_tool ?? 'none'} />
        <KeyValue label="Namespace" value={agentState?.selected_namespace ?? 'none'} />
        <KeyValue label="Rule" value={agentState?.matched_rule_id ?? 'none'} />
        <KeyValue label="Clarify" value={agentState?.needs_clarification ? 'yes' : 'no'} />
        {agentState?.next_question ? <div className="notice-block">{agentState.next_question}</div> : null}
      </section>

      <section className="panel-section">
        <h2>{t('insight.verification')}</h2>
        <StatusPill status={agentState?.verification_status} />
        <ul className="compact-list">
          {(agentState?.verification_checks ?? []).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(agentState?.unsupported_claims ?? []).map((claim) => (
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
            <a className="citation-card" href={citation.url} key={citation.source_id} target="_blank" rel="noreferrer">
              <strong>{citation.title}</strong>
              <span>{citation.section_title ?? citation.category ?? 'GOV.UK'}</span>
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

import { useEffect } from 'react'
import { useTranslation } from '../../i18n/useTranslation'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { AssistantActivityCard } from './components/AssistantActivityCard'
import { CaseSnapshotCard } from './components/CaseSnapshotCard'
import { CommandBoard } from './components/CommandBoard'

export function OverviewView() {
  const { t } = useTranslation()
  const metrics = useChatStore((state) => state.metrics)
  const refreshMetrics = useChatStore((state) => state.refreshMetrics)
  const conversation = useConversationStore(selectCurrentConversation)
  const latestResponse = [...(conversation?.messages ?? [])].reverse().find((message) => message.response)?.response

  useEffect(() => {
    void refreshMetrics()
  }, [refreshMetrics])

  return (
    <div className="workspace-grid">
      <section className="hero-workspace">
        <div>
          <p className="eyebrow">UK Visa Helper</p>
          <h1>{t('overview.title')}</h1>
          <p className="header-copy">{t('overview.copy')}</p>
        </div>
        <div className="passport-card" aria-hidden="true">
          <span>ENTRY CLEARANCE</span>
          <strong>UK</strong>
          <em>Policy checked</em>
        </div>
      </section>

      <CommandBoard />
      <CaseSnapshotCard latestResponse={latestResponse} />
      <AssistantActivityCard
        latestResponse={latestResponse}
        metrics={metrics}
        messageCount={conversation?.messages.length ?? 0}
      />
      <section className="dashboard-card wide">
        <h2>Next Actions</h2>
        <div className="action-list">
          <span>Confirm visa route and applicant location.</span>
          <span>Generate material checklist for the selected route.</span>
          <span>Ask the Q&A agent for policy-sensitive requirements.</span>
          <span>Review unsupported claims before presenting the final answer.</span>
        </div>
      </section>
    </div>
  )
}

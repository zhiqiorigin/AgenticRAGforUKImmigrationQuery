import { REVIEW_CHECKS } from '../../features/visa-assistant/constants'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'

export function ReliabilityReviewView() {
  const conversation = useConversationStore(selectCurrentConversation)
  const latestResponse = [...(conversation?.messages ?? [])].reverse().find((message) => message.response)?.response

  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Evaluation agent</p>
          <h1>Reliability review</h1>
          <p className="header-copy">Check whether the answer is supported enough to show to the user.</p>
        </div>
      </section>
      {REVIEW_CHECKS.map((check) => (
        <section className="review-card" key={check.label}>
          <span>{check.status}</span>
          <strong>{check.label}</strong>
          <div className="progress-track">
            <span style={{ width: `${check.score}%` }} />
          </div>
          <em>{check.score}/100</em>
        </section>
      ))}
      <section className="dashboard-card wide">
        <h2>Latest Review Notes</h2>
        <ul className="compact-list">
          {(latestResponse?.agent_state.verification_checks ?? ['No answer has been reviewed yet.']).map((check) => (
            <li key={check}>{check}</li>
          ))}
          {(latestResponse?.agent_state.unsupported_claims ?? []).map((claim) => (
            <li className="danger" key={claim}>
              {claim}
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

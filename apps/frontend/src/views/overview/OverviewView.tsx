import { useNavigate } from 'react-router-dom'
import { useApplicationStore } from '../../store/useApplicationStore'

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export function OverviewView() {
  const navigate = useNavigate()
  const application = useApplicationStore((state) => state.application)

  if (!application) {
    return (
      <div className="overview-page no-application">
        <header className="workspace-page-header">
          <div><span className="page-kicker">Workspace overview</span><h1>Start your UK visa application workspace</h1><p>Create an application plan now, or ask the assistant a policy question before choosing a route.</p></div>
        </header>
        <main className="overview-empty-grid">
          <section><span>Recommended</span><h2>Create my application</h2><p>Choose a route or say you are unsure. The system creates editable fields, steps and a material checklist.</p><button type="button" className="primary-action" onClick={() => void navigate('/workspace/application')}>Create application</button></section>
          <section><span>Explore first</span><h2>Ask the AI assistant</h2><p>Ask about routes or requirements. Suggestions will not become formal application facts until you confirm them.</p><button type="button" className="secondary-action" onClick={() => void navigate('/workspace/assistant')}>Ask a question</button></section>
        </main>
      </div>
    )
  }

  const completedSteps = application.steps.filter((step) => step.status === 'completed').length
  const readyMaterials = application.materials.filter((material) => material.status === 'ready').length
  const missingFields = application.fields.filter((field) => field.status === 'missing')
  const pendingProposals = application.proposals.filter((proposal) => proposal.status === 'pending_review' || proposal.status === 'partially_reviewed')
  const primaryTask = pendingProposals[0]
    ? { title: `Review ${pendingProposals[0].changes.length} AI-suggested changes`, reason: 'These suggestions may affect your formal application, steps or materials.', target: `/workspace/application?tab=proposals&proposal=${pendingProposals[0].id}` }
    : missingFields[0]
      ? { title: `Add ${missingFields[0].label}`, reason: 'This information is still missing from the application template.', target: '/workspace/application?tab=profile' }
      : application.steps.find((step) => step.status !== 'completed' && step.status !== 'not_applicable')
        ? { title: application.steps.find((step) => step.status !== 'completed' && step.status !== 'not_applicable')!.title, reason: application.steps.find((step) => step.status !== 'completed' && step.status !== 'not_applicable')!.description, target: '/workspace/application?tab=steps' }
        : { title: 'Review the formal application version', reason: 'No urgent task is currently blocking the application plan.', target: '/workspace/application' }

  const nextActions = [
    ...missingFields.slice(0, 2).map((field) => ({ label: `Add ${field.label}`, detail: field.section, target: '/workspace/application?tab=profile' })),
    ...application.steps.filter((step) => step.status === 'blocked').slice(0, 1).map((step) => ({ label: `Resolve: ${step.title}`, detail: step.blockedReason ?? 'Step is blocked', target: '/workspace/application?tab=steps' })),
    ...application.materials.filter((material) => material.status === 'needs_review').slice(0, 1).map((material) => ({ label: `Review ${material.title}`, detail: material.reason, target: '/workspace/application?tab=materials' })),
  ].slice(0, 3)

  return (
    <div className="overview-page">
      <header className="workspace-page-header">
        <div><span className="page-kicker">Workspace overview</span><h1>{application.title}</h1><p>{application.route} · {application.stage.replace('_', ' ')} · formal version {application.version} · saved {formatDate(application.updatedAt)}</p></div>
        <div className="page-header-actions"><button type="button" className="secondary-action" onClick={() => void navigate('/workspace/application')}>View my application</button><button type="button" className="primary-action" onClick={() => void navigate('/workspace/assistant')}>Continue with AI</button></div>
      </header>
      <main className="overview-content">
        <section className="overview-primary-task">
          <span className="page-kicker">Highest-priority task</span>
          <h2>{primaryTask.title}</h2>
          <p>{primaryTask.reason}</p>
          <div><button type="button" className="primary-action" onClick={() => void navigate(primaryTask.target)}>Handle now</button></div>
        </section>

        <section className="overview-progress-card">
          <header><span className="page-kicker">Current readiness</span><strong>Version {application.version}</strong></header>
          <button type="button" onClick={() => void navigate('/workspace/application?tab=steps')}><span>Steps completed</span><strong>{completedSteps}/{application.steps.length}</strong></button>
          <button type="button" onClick={() => void navigate('/workspace/application?tab=materials')}><span>Materials ready</span><strong>{readyMaterials}/{application.materials.length}</strong></button>
          <button type="button" onClick={() => void navigate('/workspace/application?tab=profile')}><span>Missing information</span><strong>{missingFields.length}</strong></button>
        </section>

        <section className="overview-next-actions">
          <header><div><span className="page-kicker">Next actions</span><h2>Keep the application moving</h2></div></header>
          <div className="next-action-list">
            {nextActions.length ? nextActions.map((action, index) => (
              <button type="button" key={`${action.label}-${index}`} onClick={() => void navigate(action.target)}><span>{index + 1}</span><div><strong>{action.label}</strong><p>{action.detail}</p></div><em aria-hidden="true">→</em></button>
            )) : <div className="list-empty">There are no urgent next actions. Review your application before exporting.</div>}
          </div>
        </section>

        <section className="overview-proposals">
          <header><span className="page-kicker">AI changes</span><strong>{pendingProposals.length}</strong></header>
          {pendingProposals[0] ? (
            <><h2>{pendingProposals[0].changes.length} changes need review</h2><p>{pendingProposals[0].changes.filter((change) => change.severity === 'conflict').length} conflicts · based on version {pendingProposals[0].baseWorkflowVersion}</p><button type="button" className="secondary-action" onClick={() => void navigate(`/workspace/application?tab=proposals&proposal=${pendingProposals[0].id}`)}>Expand review</button></>
          ) : <><h2>No changes waiting</h2><p>AI suggestions will appear here before they can affect the formal application.</p></>}
        </section>

        <section className="overview-activity">
          <header><div><span className="page-kicker">Recent activity</span><h2>Application history</h2></div></header>
          <div>{application.activities.slice(0, 5).map((activity) => <article key={activity.id}><span aria-hidden="true" /><div><strong>{activity.label}</strong><p>{activity.detail}</p></div><time>{formatDate(activity.createdAt)}</time></article>)}</div>
        </section>
      </main>
    </div>
  )
}

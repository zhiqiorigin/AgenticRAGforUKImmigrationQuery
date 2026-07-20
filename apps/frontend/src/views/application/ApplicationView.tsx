import { useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { WorkflowProposalReview } from '../../components/workflow/WorkflowProposalReview'
import type {
  CreateApplicationInput,
  WorkflowField,
  WorkflowMaterialStatus,
  WorkflowStepStatus,
} from '../../features/application/types'
import { useApplicationStore } from '../../store/useApplicationStore'

type ApplicationTab = 'profile' | 'steps' | 'materials' | 'proposals' | 'history'

const TABS: Array<{ id: ApplicationTab; label: string }> = [
  { id: 'profile', label: 'Application information' },
  { id: 'steps', label: 'Steps and progress' },
  { id: 'materials', label: 'Materials' },
  { id: 'proposals', label: 'Pending changes' },
  { id: 'history', label: 'Version history' },
]

const STEP_STATUS_LABELS: Record<WorkflowStepStatus, string> = {
  not_started: 'Not started',
  in_progress: 'In progress',
  blocked: 'Blocked',
  completed: 'Completed',
  not_applicable: 'Not applicable',
}

const MATERIAL_STATUS_LABELS: Record<WorkflowMaterialStatus, string> = {
  not_started: 'Not started',
  in_progress: 'In progress',
  needs_review: 'Needs review',
  ready: 'Ready',
  not_applicable: 'Not applicable',
}

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

function CreateApplication() {
  const createApplication = useApplicationStore((state) => state.createApplication)
  const syncStatus = useApplicationStore((state) => state.syncStatus)
  const syncError = useApplicationStore((state) => state.syncError)
  const [route, setRoute] = useState<CreateApplicationInput['route']>('student')
  const [location, setLocation] = useState<CreateApplicationInput['location']>('unknown')
  const [goal, setGoal] = useState('')
  const [step, setStep] = useState(1)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (step < 3) {
      setStep((current) => current + 1)
      return
    }
    void createApplication({ route, location, goal: goal.trim() || 'Prepare a UK visa application' })
  }

  return (
    <div className="application-empty-page">
      <section className="application-create-card" aria-labelledby="create-application-title">
        <span className="page-kicker">My application</span>
        <h1 id="create-application-title">Create your application workspace</h1>
        <p>Start with only the information needed to create version 1. You can leave unknown details for the assistant to clarify later.</p>
        <div className="create-progress" aria-label={`Step ${step} of 3`}>
          {[1, 2, 3].map((item) => <span data-active={item <= step} key={item} />)}
        </div>
        <form onSubmit={submit}>
          {step === 1 ? (
            <fieldset className="choice-grid">
              <legend>Which route are you preparing for?</legend>
              {[
                ['student', 'Student visa', 'Study at a UK education provider'],
                ['skilled-worker', 'Skilled Worker visa', 'Work for a licensed sponsor'],
                ['family', 'Family visa', 'Join a partner or family member'],
                ['unknown', 'I am not sure', 'Create an exploration plan first'],
              ].map(([value, label, copy]) => (
                <label data-selected={route === value} key={value}>
                  <input type="radio" name="route" value={value} checked={route === value} onChange={() => setRoute(value as CreateApplicationInput['route'])} />
                  <strong>{label}</strong>
                  <span>{copy}</span>
                </label>
              ))}
            </fieldset>
          ) : null}
          {step === 2 ? (
            <div className="form-stack">
              <label>
                <span>Where do you expect to apply from?</span>
                <select value={location} onChange={(event) => setLocation(event.target.value as CreateApplicationInput['location'])}>
                  <option value="unknown">I do not know yet</option>
                  <option value="inside">Inside the UK</option>
                  <option value="outside">Outside the UK</option>
                </select>
              </label>
              <label>
                <span>What do you want to achieve?</span>
                <textarea value={goal} onChange={(event) => setGoal(event.target.value)} rows={4} placeholder="For example: start a master’s course in September and prepare the supporting evidence." />
              </label>
            </div>
          ) : null}
          {step === 3 ? (
            <div className="creation-review">
              <h2>Review version 1</h2>
              <dl>
                <div><dt>Route</dt><dd>{route === 'unknown' ? 'Not confirmed' : route}</dd></div>
                <div><dt>Application location</dt><dd>{location === 'unknown' ? 'Not provided' : location}</dd></div>
                <div><dt>Goal</dt><dd>{goal.trim() || 'Prepare a UK visa application'}</dd></div>
              </dl>
              <p>The route template will create editable application fields, steps and a material checklist. Nothing is submitted to GOV.UK.</p>
            </div>
          ) : null}
          {syncError ? <p className="form-error" role="alert">{syncError}</p> : null}
          <div className="form-actions">
            {step > 1 ? <button type="button" className="secondary-action" disabled={syncStatus === 'syncing'} onClick={() => setStep((current) => current - 1)}>Back</button> : null}
            <button type="submit" className="primary-action" disabled={syncStatus === 'syncing'}>{step === 3 ? (syncStatus === 'syncing' ? 'Creating...' : 'Create my application') : 'Continue'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}

function FieldEditor({ field }: { field: WorkflowField }) {
  const updateField = useApplicationStore((state) => state.updateField)
  const [value, setValue] = useState(field.value)
  const [savedValue, setSavedValue] = useState(field.value)
  const hasChanges = value !== savedValue
  const inputId = `field-${field.id}`

  const save = (event: FormEvent) => {
    event.preventDefault()
    updateField(field.id, value.trim())
    setSavedValue(value.trim())
  }

  const input = field.type === 'textarea' ? (
    <textarea id={inputId} value={value} onChange={(event) => setValue(event.target.value)} rows={4} />
  ) : field.type === 'boolean' ? (
    <select id={inputId} value={value} onChange={(event) => setValue(event.target.value)}>
      <option value="">I do not know</option>
      <option value="Yes">Yes</option>
      <option value="No">No</option>
    </select>
  ) : (
    <input id={inputId} type={field.type === 'date' ? 'date' : 'text'} value={value} onChange={(event) => setValue(event.target.value)} />
  )

  return (
    <form className="application-field" onSubmit={save} data-status={field.status}>
      <div className="field-heading">
        <label htmlFor={inputId}>{field.label}</label>
        <span>{field.required ? 'Required' : 'Optional'} · {field.status}</span>
      </div>
      <div>{input}</div>
      {field.help ? <p>{field.help}</p> : null}
      <div className="field-footer">
        <span>Source: {field.source} · {formatDate(field.updatedAt)}</span>
        {hasChanges ? (
          <div>
            <button type="button" className="text-action" onClick={() => setValue(savedValue)}>Cancel</button>
            <button type="submit" className="small-primary">Save field</button>
          </div>
        ) : null}
      </div>
    </form>
  )
}

function ProfileTab() {
  const application = useApplicationStore((state) => state.application)
  const [section, setSection] = useState(application?.fields[0]?.section ?? '')
  const [mode, setMode] = useState<'fields' | 'draft'>('fields')
  if (!application) return null
  const sections = Array.from(new Set(application.fields.map((field) => field.section)))
  const activeSection = sections.includes(section) ? section : sections[0]
  const missing = application.fields.filter((field) => field.status === 'missing').length

  return (
    <div className="profile-layout">
      <aside className="application-section-nav" aria-label="Application sections">
        <strong>Sections</strong>
        {sections.map((item) => (
          <button type="button" data-active={item === activeSection} key={item} onClick={() => { setSection(item); setMode('fields') }}>
            {item}
            <span>{application.fields.filter((field) => field.section === item && field.status === 'missing').length || ''}</span>
          </button>
        ))}
      </aside>
      <section className="application-form-panel">
        <header className="tab-section-header">
          <div>
            <span className="page-kicker">Template version {application.templateVersion}</span>
            <h2>{mode === 'fields' ? activeSection : 'Application content preview'}</h2>
          </div>
          <div className="segmented-actions">
            <button type="button" data-active={mode === 'fields'} onClick={() => setMode('fields')}>Fields</button>
            <button type="button" data-active={mode === 'draft'} onClick={() => setMode('draft')}>Content preview</button>
          </div>
        </header>
        {mode === 'fields' ? (
          <div className="field-list">
            {application.fields.filter((field) => field.section === activeSection).map((field) => <FieldEditor field={field} key={`${field.id}-${field.updatedAt}`} />)}
          </div>
        ) : (
          <div className="application-draft-preview">
            <div className="draft-notice">This is a preparation report based on confirmed information. It is not a submitted GOV.UK form.</div>
            {sections.map((item) => (
              <section key={item}>
                <h3>{item}</h3>
                <dl>
                  {application.fields.filter((field) => field.section === item).map((field) => (
                    <div key={field.id}><dt>{field.label}</dt><dd>{field.value || <span>Not provided</span>}</dd></div>
                  ))}
                </dl>
              </section>
            ))}
          </div>
        )}
      </section>
      <aside className="application-completeness">
        <span>Information status</span>
        <strong>{application.fields.length - missing}/{application.fields.length}</strong>
        <p>{missing} fields still need information.</p>
        <button type="button" className="secondary-action" onClick={() => setSection(application.fields.find((field) => field.status === 'missing')?.section ?? activeSection)}>Review missing information</button>
      </aside>
    </div>
  )
}

function StepsTab() {
  const application = useApplicationStore((state) => state.application)
  const updateStatus = useApplicationStore((state) => state.updateStepStatus)
  const addStep = useApplicationStore((state) => state.addStep)
  const [filter, setFilter] = useState<'all' | WorkflowStepStatus>('all')
  const [search, setSearch] = useState('')
  const [isAdding, setIsAdding] = useState(false)
  const [blockedStepId, setBlockedStepId] = useState<string>()
  const [blockedReason, setBlockedReason] = useState('')
  if (!application) return null
  const visibleSteps = application.steps.filter((step) =>
    (filter === 'all' || step.status === filter) && step.title.toLowerCase().includes(search.trim().toLowerCase()),
  )

  const changeStatus = (stepId: string, status: WorkflowStepStatus) => {
    if (status === 'blocked') {
      setBlockedStepId(stepId)
      return
    }
    updateStatus(stepId, status)
  }

  return (
    <section className="tab-panel">
      <div className="tab-toolbar">
        <label className="search-control"><span className="sr-only">Search steps</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search steps" /></label>
        <select value={filter} onChange={(event) => setFilter(event.target.value as 'all' | WorkflowStepStatus)} aria-label="Filter steps by status">
          <option value="all">All statuses</option>
          {Object.entries(STEP_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select>
        <button type="button" className="primary-action" onClick={() => setIsAdding(true)}>Add step</button>
      </div>
      {isAdding ? (
        <form className="inline-create-form" onSubmit={(event) => {
          event.preventDefault()
          const data = new FormData(event.currentTarget)
          const title = String(data.get('title') ?? '').trim()
          if (!title) return
          addStep({ title, description: String(data.get('description') ?? ''), phase: String(data.get('phase') ?? 'Prepare'), status: 'not_started', note: '' })
          setIsAdding(false)
        }}>
          <h3>Add an application step</h3>
          <label><span>Title</span><input name="title" required /></label>
          <label><span>Description</span><textarea name="description" rows={3} /></label>
          <label><span>Phase</span><select name="phase"><option>Understand</option><option>Prepare</option><option>Review</option><option>Submit</option></select></label>
          <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setIsAdding(false)}>Cancel</button><button className="primary-action" type="submit">Add step</button></div>
        </form>
      ) : null}
      <div className="workflow-step-list">
        {visibleSteps.map((step, index) => (
          <article className="workflow-step-row" key={step.id} data-status={step.status}>
            <span className="step-order">{index + 1}</span>
            <div className="step-main"><span>{step.phase} · {step.source}</span><strong>{step.title}</strong><p>{step.description}</p>{step.blockedReason ? <em>Blocked: {step.blockedReason}</em> : null}</div>
            <div className="step-meta"><span>{step.materialIds.length} linked materials</span>{step.targetDate ? <time>{step.targetDate}</time> : null}</div>
            <select value={step.status} onChange={(event) => changeStatus(step.id, event.target.value as WorkflowStepStatus)} aria-label={`Status for ${step.title}`}>
              {Object.entries(STEP_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
            </select>
          </article>
        ))}
        {!visibleSteps.length ? <div className="list-empty">No steps match the current search and filter.</div> : null}
      </div>
      {blockedStepId ? (
        <div className="modal-backdrop" role="presentation">
          <form className="modal-card" onSubmit={(event) => { event.preventDefault(); updateStatus(blockedStepId, 'blocked', blockedReason.trim() || 'Reason not provided'); setBlockedStepId(undefined); setBlockedReason('') }}>
            <h2>Why is this step blocked?</h2>
            <textarea value={blockedReason} onChange={(event) => setBlockedReason(event.target.value)} rows={4} autoFocus />
            <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setBlockedStepId(undefined)}>Cancel</button><button type="submit" className="primary-action">Mark blocked</button></div>
          </form>
        </div>
      ) : null}
    </section>
  )
}

function MaterialsTab() {
  const application = useApplicationStore((state) => state.application)
  const updateStatus = useApplicationStore((state) => state.updateMaterialStatus)
  const updateNote = useApplicationStore((state) => state.updateMaterialNote)
  const addMaterial = useApplicationStore((state) => state.addMaterial)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState<'all' | WorkflowMaterialStatus>('all')
  const [isAdding, setIsAdding] = useState(false)
  const [editingNoteId, setEditingNoteId] = useState<string>()
  const [note, setNote] = useState('')
  if (!application) return null
  const visible = application.materials.filter((item) =>
    (status === 'all' || item.status === status) && item.title.toLowerCase().includes(search.trim().toLowerCase()),
  )
  const counts = Object.keys(MATERIAL_STATUS_LABELS).reduce<Record<string, number>>((result, key) => {
    result[key] = application.materials.filter((item) => item.status === key).length
    return result
  }, {})

  return (
    <section className="tab-panel">
      <div className="material-summary-strip">
        {Object.entries(MATERIAL_STATUS_LABELS).map(([value, label]) => <button type="button" key={value} onClick={() => setStatus(value as WorkflowMaterialStatus)}><span>{label}</span><strong>{counts[value] ?? 0}</strong></button>)}
      </div>
      <div className="tab-toolbar">
        <label className="search-control"><span className="sr-only">Search materials</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search materials" /></label>
        <select value={status} onChange={(event) => setStatus(event.target.value as 'all' | WorkflowMaterialStatus)} aria-label="Filter materials by status">
          <option value="all">All statuses</option>
          {Object.entries(MATERIAL_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select>
        <button type="button" className="primary-action" onClick={() => setIsAdding(true)}>Add material</button>
      </div>
      {isAdding ? (
        <form className="inline-create-form" onSubmit={(event) => {
          event.preventDefault()
          const data = new FormData(event.currentTarget)
          const title = String(data.get('title') ?? '').trim()
          if (!title) return
          addMaterial({ title, category: String(data.get('category') ?? 'Other'), requirement: data.get('requirement') === 'conditional' ? 'conditional' : 'required', reason: String(data.get('reason') ?? ''), status: 'not_started', stepIds: [], note: '' })
          setIsAdding(false)
        }}>
          <h3>Add a material</h3>
          <label><span>Name</span><input name="title" required /></label>
          <label><span>Category</span><input name="category" /></label>
          <label><span>Requirement</span><select name="requirement"><option value="required">Required</option><option value="conditional">Conditional</option></select></label>
          <label><span>Why it is needed</span><textarea name="reason" rows={3} /></label>
          <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setIsAdding(false)}>Cancel</button><button type="submit" className="primary-action">Add material</button></div>
        </form>
      ) : null}
      <div className="material-table" role="table" aria-label="Application materials">
        <div className="material-table-head" role="row"><span>Material</span><span>Requirement</span><span>Status</span><span>Updated</span><span>Action</span></div>
        {visible.map((material) => (
          <article className="material-row" role="row" key={material.id}>
            <div><span>{material.category} · {material.source}</span><strong>{material.title}</strong><p>{material.reason}</p>{material.note ? <em>Note: {material.note}</em> : null}</div>
            <span className="requirement-pill">{material.requirement}</span>
            <select value={material.status} onChange={(event) => updateStatus(material.id, event.target.value as WorkflowMaterialStatus)} aria-label={`Status for ${material.title}`}>
              {Object.entries(MATERIAL_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
            </select>
            <time>{formatDate(material.updatedAt)}</time>
            <button type="button" className="text-action" onClick={() => { setEditingNoteId(material.id); setNote(material.note) }}>Edit note</button>
          </article>
        ))}
        {!visible.length ? <div className="list-empty">No materials match the current search and filter.</div> : null}
      </div>
      {editingNoteId ? (
        <div className="modal-backdrop" role="presentation">
          <form className="modal-card" onSubmit={(event) => { event.preventDefault(); updateNote(editingNoteId, note); setEditingNoteId(undefined) }}>
            <h2>Material note</h2>
            <textarea value={note} onChange={(event) => setNote(event.target.value)} rows={5} autoFocus />
            <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setEditingNoteId(undefined)}>Cancel</button><button type="submit" className="primary-action">Save note</button></div>
          </form>
        </div>
      ) : null}
    </section>
  )
}

function ProposalsTab({ selectedId }: { selectedId?: string }) {
  const application = useApplicationStore((state) => state.application)
  if (!application) return null
  const proposals = selectedId
    ? [...application.proposals].sort((a, b) => Number(b.id === selectedId) - Number(a.id === selectedId))
    : application.proposals
  return (
    <section className="tab-panel proposal-tab">
      <header className="tab-section-header"><div><span className="page-kicker">AI suggestions</span><h2>Review before anything changes</h2><p>Suggestions do not affect your formal application until you confirm them.</p></div></header>
      {proposals.map((proposal) => <WorkflowProposalReview proposal={proposal} variant="full" key={proposal.id} />)}
      {!proposals.length ? <div className="large-empty"><strong>No changes need review</strong><p>When an AI conversation finds information that may change your application, it will appear here.</p></div> : null}
    </section>
  )
}

function HistoryTab() {
  const application = useApplicationStore((state) => state.application)
  if (!application) return null
  return (
    <section className="tab-panel">
      <header className="tab-section-header"><div><span className="page-kicker">Audit history</span><h2>Formal application versions</h2><p>Each confirmed edit creates a new version. History is not overwritten.</p></div></header>
      <div className="version-list">
        {application.versions.map((version) => (
          <article key={`${version.version}-${version.createdAt}`}>
            <span className="version-number">v{version.version}</span>
            <div><strong>{version.summary}</strong><p>{version.source.replace('_', ' ')} · {formatDate(version.createdAt)}</p></div>
            {version.version === application.version ? <span className="current-version">Current</span> : <button type="button" className="text-action" disabled title="Version comparison will be enabled when persisted snapshots are available">View summary</button>}
          </article>
        ))}
      </div>
    </section>
  )
}

export function ApplicationView() {
  const application = useApplicationStore((state) => state.application)
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const [isExportOpen, setIsExportOpen] = useState(false)
  const requestedTab = searchParams.get('tab') as ApplicationTab | null
  const tab: ApplicationTab = TABS.some((item) => item.id === requestedTab) ? requestedTab! : 'profile'
  const pendingCount = application?.proposals.filter((proposal) => proposal.status === 'pending_review' || proposal.status === 'partially_reviewed').length ?? 0

  const exportApplication = () => {
    if (!application) return
    const confirmed = {
      exportedAt: new Date().toISOString(),
      productNotice: 'Preparation data only. This is not a submitted GOV.UK application.',
      application: {
        title: application.title,
        route: application.route,
        version: application.version,
        template: { id: application.templateId, version: application.templateVersion },
        fields: application.fields,
        steps: application.steps,
        materials: application.materials,
        missingInformation: application.fields.filter((field) => field.status === 'missing').map((field) => field.label),
      },
    }
    const url = URL.createObjectURL(new Blob([JSON.stringify(confirmed, null, 2)], { type: 'application/json' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `uk-visa-application-v${application.version}.json`
    anchor.click()
    URL.revokeObjectURL(url)
    setIsExportOpen(false)
  }

  if (!application) return <CreateApplication />

  return (
    <div className="application-page">
      <header className="workspace-page-header application-header">
        <div><span className="page-kicker">My application</span><h1>{application.title}</h1><p>{application.route} · {application.stage.replace('_', ' ')} · formal version {application.version} · saved {formatDate(application.updatedAt)}</p></div>
        <div className="page-header-actions">
          <button type="button" className="secondary-action" onClick={() => { void navigate('/workspace/assistant'); }}>Ask AI</button>
          <button type="button" className="primary-action" onClick={() => setIsExportOpen(true)}>Export</button>
        </div>
      </header>
      <nav className="application-tabs" aria-label="Application sections">
        {TABS.map((item) => (
          <button type="button" data-active={tab === item.id} key={item.id} onClick={() => setSearchParams(item.id === 'profile' ? {} : { tab: item.id })}>
            {item.label}{item.id === 'proposals' && pendingCount ? <span>{pendingCount}</span> : null}
          </button>
        ))}
      </nav>
      <main className="application-tab-content">
        {tab === 'profile' ? <ProfileTab /> : null}
        {tab === 'steps' ? <StepsTab /> : null}
        {tab === 'materials' ? <MaterialsTab /> : null}
        {tab === 'proposals' ? <ProposalsTab selectedId={searchParams.get('proposal') ?? undefined} /> : null}
        {tab === 'history' ? <HistoryTab /> : null}
      </main>
      {isExportOpen ? (
        <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && setIsExportOpen(false)}>
          <aside className="export-drawer" role="dialog" aria-modal="true" aria-labelledby="export-title">
            <header><div><span className="page-kicker">Formal version {application.version}</span><h2 id="export-title">Export application preparation data</h2></div><button type="button" className="icon-close" aria-label="Close export" onClick={() => setIsExportOpen(false)}>×</button></header>
            <div className="export-content">
              <p>The export contains confirmed application fields, steps, materials and missing information.</p>
              <ul><li>Original chat messages are not included.</li><li>Pending AI suggestions are not included.</li><li>The file is not an official GOV.UK application.</li></ul>
              <div className="export-format"><span>Available format</span><strong>JSON data package</strong><p>PDF and Word options remain hidden until real generation is implemented.</p></div>
            </div>
            <footer><button type="button" className="secondary-action" onClick={() => setIsExportOpen(false)}>Cancel</button><button type="button" className="primary-action" onClick={exportApplication}>Download JSON</button></footer>
          </aside>
        </div>
      ) : null}
    </div>
  )
}

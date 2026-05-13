import { MATERIAL_GROUPS } from '../../features/visa-assistant/constants'

export function MaterialsView() {
  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Application readiness</p>
          <h1>Material preparation planner</h1>
          <p className="header-copy">
            Track required documents, identify missing evidence, and prepare the application pack.
          </p>
        </div>
      </section>
      {MATERIAL_GROUPS.map((group) => (
        <section className="dashboard-card" key={group.title}>
          <div className="section-heading">
            <h2>{group.title}</h2>
            <strong className="progress-label">{group.progress}%</strong>
          </div>
          <div className="progress-track">
            <span style={{ width: `${group.progress}%` }} />
          </div>
          <ul className="compact-list">
            {group.items.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      ))}
      <section className="dashboard-card wide">
        <h2>Expandable roadmap</h2>
        <div className="action-list">
          <span>Upload documents and track parser status.</span>
          <span>Generate route-specific checklists.</span>
          <span>Mark evidence as missing, ready, or needs review.</span>
          <span>Export a final application pack summary.</span>
        </div>
      </section>
    </div>
  )
}

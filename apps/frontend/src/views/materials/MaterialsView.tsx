import { MATERIAL_GROUPS } from '../../features/visa-assistant/constants'

const APPLICATION_STEPS = [
  { label: '基本信息评估', description: '确认申请人身份、目标签证类型和核心背景。', state: 'done' },
  { label: '资格要求匹配', description: '核对 route eligibility、担保、资金和英语等条件。', state: 'done' },
  { label: '材料清单生成', description: '根据签证路径生成需要准备和补充的证据清单。', state: 'done' },
  { label: '费用预算', description: '估算申请费、IHS、翻译和第三方服务费用。', state: 'done' },
  { label: '雇主担保确认', description: '确认 CoS、雇主资质或担保相关证明。', state: 'pending' },
  { label: '材料准备中', description: '逐项收集、翻译、命名并检查材料完整度。', state: 'pending' },
  { label: '递交申请', description: '完成在线表格、预约和最终提交。', state: 'pending' },
  { label: '等待结果', description: '跟踪补件、面签、生物信息和审理结果。', state: 'pending' },
] as const

export function MaterialsView() {
  const completedSteps = APPLICATION_STEPS.filter((item) => item.state === 'done').length
  const progress = Math.round((completedSteps / APPLICATION_STEPS.length) * 100)

  return (
    <div className="workspace-grid">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Application workflow</p>
          <h1>Visa application manager</h1>
          <p className="header-copy">
            Track the full visa application flow, manage documents, and keep readiness visible before submission.
          </p>
        </div>
      </section>

      <section className="dashboard-card wide application-flow-card">
        <div className="section-heading">
          <h2>签证申请流程</h2>
          <strong className="progress-label">
            {completedSteps}/{APPLICATION_STEPS.length} 已完成
          </strong>
        </div>
        <div className="progress-track">
          <span style={{ width: `${progress}%` }} />
        </div>
        <div className="application-step-grid">
          {APPLICATION_STEPS.map((item, index) => (
            <div className="application-step" data-state={item.state} key={item.label}>
              <span aria-hidden="true">{item.state === 'done' ? '✓' : index + 1}</span>
              <div>
                <strong>{item.label}</strong>
                <p>{item.description}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="assistant-focus wide compact-section-heading">
        <div>
          <p className="eyebrow">Documents</p>
          <h2>Material readiness</h2>
          <p className="header-copy">Group required evidence by purpose and track what still needs attention.</p>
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

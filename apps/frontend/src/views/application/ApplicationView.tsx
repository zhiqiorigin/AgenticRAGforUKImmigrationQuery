import { useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { WorkflowProposalReview } from '../../components/workflow/WorkflowProposalReview'
import { getApplicationFlowTemplate } from '../../features/application/workflow-schema'
import type {
  CreateApplicationInput,
  WorkflowField,
  WorkflowMaterialStatus,
  WorkflowStepStatus,
} from '../../features/application/types'
import { useApplicationStore } from '../../store/useApplicationStore'
import { ApplicationFlowRenderer } from './components/ApplicationFlowRenderer'

type ApplicationTab = 'profile' | 'steps' | 'materials' | 'proposals' | 'history'

const TABS: Array<{ id: ApplicationTab; label: string }> = [
  { id: 'profile', label: '申请流程' },
  { id: 'proposals', label: '待确认变更' },
  { id: 'history', label: '版本记录' },
]

const STEP_STATUS_LABELS: Record<WorkflowStepStatus, string> = {
  not_started: '未开始',
  in_progress: '进行中',
  blocked: '已阻塞',
  completed: '已完成',
  not_applicable: '不适用',
}

const MATERIAL_STATUS_LABELS: Record<WorkflowMaterialStatus, string> = {
  not_started: '未开始',
  in_progress: '进行中',
  needs_review: '需要检查',
  ready: '已就绪',
  not_applicable: '不适用',
}

const APPLICATION_TEXT: Record<string, string> = {
  'Student visa': '学生签证',
  'Skilled Worker visa': '技术工人签证',
  'Family visa': '家庭签证',
  'Route not confirmed': '签证类型尚未确认',
  preparing: '准备中',
  'Application goal': '申请目标',
  'Location and application': '申请地点',
  'Identity and nationality': '身份与国籍',
  Dependants: '随行家属',
  'Study information': '学习信息',
  'Funds and language': '资金与语言',
  'Work information': '工作信息',
  'Family information': '家庭信息',
  'What do you want to achieve?': '你的签证申请目标是什么？',
  'Where will you apply from?': '你计划从哪里提交申请？',
  Nationality: '国籍',
  'Do you have a valid passport?': '你是否持有有效护照？',
  'Planned application date': '计划申请日期',
  'Will dependants apply with you?': '是否有家属与你一同申请？',
  'Have you received a CAS?': '你是否已经收到 CAS？',
  'Course and education provider': '课程与教育机构',
  'How will you meet the financial requirement?': '你将如何满足资金要求？',
  'How will you evidence English language ability?': '你将如何证明英语能力？',
  'Do you have a confirmed job offer?': '你是否已有确认的工作邀请？',
  'Licensed sponsor': '持牌雇主',
  'Certificate of Sponsorship status': '担保证明状态',
  'Salary and occupation code': '薪资与职业代码',
  'Relationship to the person in the UK': '你与英国境内人员的关系',
  'Their UK immigration status': '对方在英国的移民身份',
  'How will you evidence the relationship?': '你将如何证明双方关系？',
  'Inside the UK': '英国境内',
  'Outside the UK': '英国境外',
  Yes: '是',
  No: '否',
  Understand: '了解情况',
  Prepare: '准备材料',
  Review: '检查确认',
  Submit: '提交申请',
  template: '模板',
  user: '用户',
  ai: 'AI 助手',
  required: '必需',
  conditional: '视情况而定',
  'Valid passport or travel document': '有效护照或旅行证件',
  'Certified translations where required': '需要时提供认证翻译件',
  'Confirmation of Acceptance for Studies (CAS)': '录取确认函（CAS）',
  'Financial evidence': '资金证明',
  'Certificate of Sponsorship details': '担保证明信息',
  'Relationship evidence': '关系证明',
  Identity: '身份证明',
  'Supporting evidence': '辅助材料',
  Study: '学习材料',
  Funds: '资金材料',
  Employment: '工作材料',
  Relationship: '关系材料',
  Other: '其他',
  'Prepare a UK visa application': '准备英国签证申请',
  'Used to confirm identity and travel document details.': '用于确认身份和旅行证件信息。',
  'Documents not in English or Welsh may need an acceptable translation.': '非英语或威尔士语文件可能需要提供符合要求的翻译件。',
  'The Student visa application uses details from the CAS issued by the sponsor.': '学生签证申请需要使用担保方签发的 CAS 信息。',
  'Whether evidence is required depends on the applicant’s circumstances and current rules.': '是否需要资金证明取决于申请人的具体情况和现行规定。',
  'The application needs the sponsorship reference and role details.': '申请需要提供担保编号和职位信息。',
  'Evidence should support the relationship relied on for the application.': '证明材料应能支持本次申请所依据的双方关系。',
  'Confirm the visa route and application context': '确认签证类型与申请背景',
  'Complete the application information': '完善申请信息',
  'Prepare supporting materials': '准备支持材料',
  'Review the application draft': '检查申请草稿',
  'Submit through the official application service': '通过官方申请服务提交',
  'Check the target route, application location and facts that can change the route.': '检查目标签证类型、申请地点及可能影响路线判断的事实。',
  'Fill confirmed template fields and identify information that is still missing.': '填写已经确认的模板字段，并识别仍然缺失的信息。',
  'Work through required and conditional evidence and record readiness.': '逐项准备必需和条件性材料，并记录完成状态。',
  'Check confirmed answers, unresolved information and policy sources before submission.': '提交前检查已确认答案、未解决信息和政策来源。',
  'Use the official GOV.UK route when the application is ready. This product does not submit it for you.': '准备完成后请通过 GOV.UK 官方渠道提交；本产品不会代替你提交申请。',
  'Application created from the route template.': '已根据签证类型模板创建申请。',
  created: '已创建',
  user_edit: '用户编辑',
  ai_proposal: 'AI 建议',
}

function displayText(value: string | undefined | null) {
  if (!value) return ''
  return APPLICATION_TEXT[value] ?? value
}

function fieldStatusLabel(status: WorkflowField['status']) {
  return status === 'confirmed' ? '已确认' : '缺少信息'
}

function applicationTitle(route: string) {
  if (route === 'Route not confirmed') return '我的签证申请'
  return `我的${displayText(route)}申请`
}

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })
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
    void createApplication({ route, location, goal: goal.trim() || '准备英国签证申请' })
  }

  return (
    <div className="application-empty-page">
      <section className="application-create-card" aria-labelledby="create-application-title">
        <span className="page-kicker">我的申请</span>
        <h1 id="create-application-title">创建你的申请工作区</h1>
        <p>先提供创建第一个版本所需的基础信息。不确定的内容可以暂时留空，之后由 AI 助手继续确认。</p>
        <div className="create-progress" aria-label={`第 ${step} 步，共 3 步`}>
          {[1, 2, 3].map((item) => <span data-active={item <= step} key={item} />)}
        </div>
        <form onSubmit={submit}>
          {step === 1 ? (
            <fieldset className="choice-grid">
              <legend>你准备申请哪种签证？</legend>
              {[
                ['student', '学生签证', '在英国教育机构学习'],
                ['skilled-worker', '技术工人签证', '为持牌雇主工作'],
                ['family', '家庭签证', '与伴侣或家人团聚'],
                ['unknown', '我还不确定', '先创建签证类型探索计划'],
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
                <span>你计划从哪里提交申请？</span>
                <select value={location} onChange={(event) => setLocation(event.target.value as CreateApplicationInput['location'])}>
                  <option value="unknown">暂时不确定</option>
                  <option value="inside">英国境内</option>
                  <option value="outside">英国境外</option>
                </select>
              </label>
              <label>
                <span>你的签证申请目标是什么？</span>
                <textarea value={goal} onChange={(event) => setGoal(event.target.value)} rows={4} placeholder="例如：计划在九月开始硕士课程，并准备所需的支持材料。" />
              </label>
            </div>
          ) : null}
          {step === 3 ? (
            <div className="creation-review">
              <h2>确认第一个版本</h2>
              <dl>
                <div><dt>签证类型</dt><dd>{route === 'unknown' ? '尚未确认' : displayText(route === 'student' ? 'Student visa' : route === 'skilled-worker' ? 'Skilled Worker visa' : 'Family visa')}</dd></div>
                <div><dt>申请地点</dt><dd>{location === 'unknown' ? '尚未提供' : location === 'inside' ? '英国境内' : '英国境外'}</dd></div>
                <div><dt>申请目标</dt><dd>{goal.trim() || '准备英国签证申请'}</dd></div>
              </dl>
              <p>系统会根据签证类型创建可编辑的申请字段、办理步骤和材料清单。此操作不会向 GOV.UK 提交任何内容。</p>
            </div>
          ) : null}
          {syncError ? <p className="form-error" role="alert">{syncError}</p> : null}
          <div className="form-actions">
            {step > 1 ? <button type="button" className="secondary-action" disabled={syncStatus === 'syncing'} onClick={() => setStep((current) => current - 1)}>上一步</button> : null}
            <button type="submit" className="primary-action" disabled={syncStatus === 'syncing'}>{step === 3 ? (syncStatus === 'syncing' ? '正在创建…' : '创建我的申请') : '继续'}</button>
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
      <option value="">暂时不确定</option>
      <option value="Yes">是</option>
      <option value="No">否</option>
    </select>
  ) : (
    <input id={inputId} type={field.type === 'date' ? 'date' : 'text'} value={value} onChange={(event) => setValue(event.target.value)} />
  )

  return (
    <form className="application-field" onSubmit={save} data-status={field.status}>
      <div className="field-heading">
        <label htmlFor={inputId}>{displayText(field.label)}</label>
        <span>{field.required ? '必填' : '选填'} · {fieldStatusLabel(field.status)}</span>
      </div>
      <div>{input}</div>
      {field.help ? <p>{displayText(field.help)}</p> : null}
      <div className="field-footer">
        <span>来源：{displayText(field.source)} · {formatDate(field.updatedAt)}</span>
        {hasChanges ? (
          <div>
            <button type="button" className="text-action" onClick={() => setValue(savedValue)}>取消</button>
            <button type="submit" className="small-primary">保存字段</button>
          </div>
        ) : null}
      </div>
    </form>
  )
}

function ApplicationFlowTab() {
  const application = useApplicationStore((state) => state.application)
  const updateField = useApplicationStore((state) => state.updateField)
  const updateMaterialStatus = useApplicationStore((state) => state.updateMaterialStatus)
  const recordMaterialFile = useApplicationStore((state) => state.recordMaterialFile)
  const updateStepStatus = useApplicationStore((state) => state.updateStepStatus)
  const navigate = useNavigate()
  const template = application ? getApplicationFlowTemplate(application.route) : undefined

  if (!application || !template) return <LegacyProfileTab />

  return (
    <ApplicationFlowRenderer
      application={application}
      template={template}
      materialStatusLabels={MATERIAL_STATUS_LABELS}
      resolveText={displayText}
      formatDate={formatDate}
      onSaveField={updateField}
      onMaterialStatusChange={updateMaterialStatus}
      onMaterialFileSelect={recordMaterialFile}
      onStepStatusChange={(stepId, status) => updateStepStatus(stepId, status)}
      onOpenProposals={() => void navigate('/workspace/application?tab=proposals')}
      onOpenOfficialGuidance={() => void navigate('/workspace/policies')}
    />
  )
}
function LegacyProfileTab() {
  const application = useApplicationStore((state) => state.application)
  const [section, setSection] = useState(application?.fields[0]?.section ?? '')
  const [mode, setMode] = useState<'fields' | 'draft'>('fields')
  if (!application) return null
  const sections = Array.from(new Set(application.fields.map((field) => field.section)))
  const activeSection = sections.includes(section) ? section : sections[0]
  const missing = application.fields.filter((field) => field.status === 'missing').length

  return (
    <div className="profile-layout">
      <aside className="application-section-nav" aria-label="申请信息章节">
        <strong>申请章节</strong>
        {sections.map((item) => (
          <button type="button" data-active={item === activeSection} key={item} onClick={() => { setSection(item); setMode('fields') }}>
            {displayText(item)}
            <span>{application.fields.filter((field) => field.section === item && field.status === 'missing').length || ''}</span>
          </button>
        ))}
      </aside>
      <section className="application-form-panel">
        <header className="tab-section-header">
          <div>
            <span className="page-kicker">模板版本 {application.templateVersion}</span>
            <h2>{mode === 'fields' ? displayText(activeSection) : '申请内容预览'}</h2>
          </div>
          <div className="segmented-actions">
            <button type="button" data-active={mode === 'fields'} onClick={() => setMode('fields')}>字段</button>
            <button type="button" data-active={mode === 'draft'} onClick={() => setMode('draft')}>内容预览</button>
          </div>
        </header>
        {mode === 'fields' ? (
          <div className="field-list">
            {application.fields.filter((field) => field.section === activeSection).map((field) => <FieldEditor field={field} key={`${field.id}-${field.updatedAt}`} />)}
          </div>
        ) : (
          <div className="application-draft-preview">
            <div className="draft-notice">这是根据已确认信息生成的申请准备报告，并不是已经提交的 GOV.UK 表格。</div>
            {sections.map((item) => (
              <section key={item}>
                <h3>{displayText(item)}</h3>
                <dl>
                  {application.fields.filter((field) => field.section === item).map((field) => (
                    <div key={field.id}><dt>{displayText(field.label)}</dt><dd>{field.value ? displayText(field.value) : <span>尚未提供</span>}</dd></div>
                  ))}
                </dl>
              </section>
            ))}
          </div>
        )}
      </section>
      <aside className="application-completeness">
        <span>信息完成度</span>
        <strong>{application.fields.length - missing}/{application.fields.length}</strong>
        <p>还有 {missing} 个字段需要补充信息。</p>
        <button type="button" className="secondary-action" onClick={() => setSection(application.fields.find((field) => field.status === 'missing')?.section ?? activeSection)}>检查缺失信息</button>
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
        <label className="search-control"><span className="sr-only">搜索申请步骤</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索申请步骤" /></label>
        <select value={filter} onChange={(event) => setFilter(event.target.value as 'all' | WorkflowStepStatus)} aria-label="按状态筛选申请步骤">
          <option value="all">全部状态</option>
          {Object.entries(STEP_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select>
        <button type="button" className="primary-action" onClick={() => setIsAdding(true)}>添加步骤</button>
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
          <h3>添加申请步骤</h3>
          <label><span>标题</span><input name="title" required /></label>
          <label><span>说明</span><textarea name="description" rows={3} /></label>
          <label><span>阶段</span><select name="phase"><option value="Understand">了解情况</option><option value="Prepare">准备材料</option><option value="Review">检查确认</option><option value="Submit">提交申请</option></select></label>
          <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setIsAdding(false)}>取消</button><button className="primary-action" type="submit">添加步骤</button></div>
        </form>
      ) : null}
      <div className="workflow-step-list">
        {visibleSteps.map((step, index) => (
          <article className="workflow-step-row" key={step.id} data-status={step.status}>
            <span className="step-order">{index + 1}</span>
            <div className="step-main"><span>{displayText(step.phase)} · {displayText(step.source)}</span><strong>{displayText(step.title)}</strong><p>{displayText(step.description)}</p>{step.blockedReason ? <em>阻塞原因：{step.blockedReason}</em> : null}</div>
            <div className="step-meta"><span>关联 {step.materialIds.length} 项材料</span>{step.targetDate ? <time>{step.targetDate}</time> : null}</div>
            <select value={step.status} onChange={(event) => changeStatus(step.id, event.target.value as WorkflowStepStatus)} aria-label={`${displayText(step.title)}的状态`}>
              {Object.entries(STEP_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
            </select>
          </article>
        ))}
        {!visibleSteps.length ? <div className="list-empty">没有符合当前搜索和筛选条件的步骤。</div> : null}
      </div>
      {blockedStepId ? (
        <div className="modal-backdrop" role="presentation">
          <form className="modal-card" onSubmit={(event) => { event.preventDefault(); updateStatus(blockedStepId, 'blocked', blockedReason.trim() || '未提供原因'); setBlockedStepId(undefined); setBlockedReason('') }}>
            <h2>为什么这个步骤被阻塞？</h2>
            <textarea value={blockedReason} onChange={(event) => setBlockedReason(event.target.value)} rows={4} autoFocus />
            <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setBlockedStepId(undefined)}>取消</button><button type="submit" className="primary-action">标记为阻塞</button></div>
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
        <label className="search-control"><span className="sr-only">搜索申请材料</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索申请材料" /></label>
        <select value={status} onChange={(event) => setStatus(event.target.value as 'all' | WorkflowMaterialStatus)} aria-label="按状态筛选材料">
          <option value="all">全部状态</option>
          {Object.entries(MATERIAL_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select>
        <button type="button" className="primary-action" onClick={() => setIsAdding(true)}>添加材料</button>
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
          <h3>添加申请材料</h3>
          <label><span>材料名称</span><input name="title" required /></label>
          <label><span>材料类别</span><input name="category" /></label>
          <label><span>要求类型</span><select name="requirement"><option value="required">必需</option><option value="conditional">视情况而定</option></select></label>
          <label><span>为什么需要这项材料</span><textarea name="reason" rows={3} /></label>
          <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setIsAdding(false)}>取消</button><button type="submit" className="primary-action">添加材料</button></div>
        </form>
      ) : null}
      <div className="material-table" role="table" aria-label="申请材料">
        <div className="material-table-head" role="row"><span>材料</span><span>要求</span><span>状态</span><span>更新时间</span><span>操作</span></div>
        {visible.map((material) => (
          <article className="material-row" role="row" key={material.id}>
            <div><span>{displayText(material.category)} · {displayText(material.source)}</span><strong>{displayText(material.title)}</strong><p>{displayText(material.reason)}</p>{material.note ? <em>备注：{material.note}</em> : null}</div>
            <span className="requirement-pill">{displayText(material.requirement)}</span>
            <select value={material.status} onChange={(event) => updateStatus(material.id, event.target.value as WorkflowMaterialStatus)} aria-label={`${displayText(material.title)}的状态`}>
              {Object.entries(MATERIAL_STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
            </select>
            <time>{formatDate(material.updatedAt)}</time>
            <button type="button" className="text-action" onClick={() => { setEditingNoteId(material.id); setNote(material.note) }}>编辑备注</button>
          </article>
        ))}
        {!visible.length ? <div className="list-empty">没有符合当前搜索和筛选条件的材料。</div> : null}
      </div>
      {editingNoteId ? (
        <div className="modal-backdrop" role="presentation">
          <form className="modal-card" onSubmit={(event) => { event.preventDefault(); updateNote(editingNoteId, note); setEditingNoteId(undefined) }}>
            <h2>材料备注</h2>
            <textarea value={note} onChange={(event) => setNote(event.target.value)} rows={5} autoFocus />
            <div className="form-actions"><button type="button" className="secondary-action" onClick={() => setEditingNoteId(undefined)}>取消</button><button type="submit" className="primary-action">保存备注</button></div>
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
      <header className="tab-section-header"><div><span className="page-kicker">AI 建议</span><h2>确认后再更改申请</h2><p>在你确认之前，建议不会影响正式申请信息。</p></div></header>
      {proposals.map((proposal) => <WorkflowProposalReview proposal={proposal} variant="full" key={proposal.id} />)}
      {!proposals.length ? <div className="large-empty"><strong>当前没有需要确认的变更</strong><p>AI 对话发现可能影响申请的信息后，会在这里生成待确认建议。</p></div> : null}
    </section>
  )
}

function HistoryTab() {
  const application = useApplicationStore((state) => state.application)
  if (!application) return null
  return (
    <section className="tab-panel">
      <header className="tab-section-header"><div><span className="page-kicker">操作记录</span><h2>正式申请版本</h2><p>每次确认修改都会创建新版本，历史记录不会被覆盖。</p></div></header>
      <div className="version-list">
        {application.versions.map((version) => (
          <article key={`${version.version}-${version.createdAt}`}>
            <span className="version-number">v{version.version}</span>
            <div><strong>{displayText(version.summary)}</strong><p>{displayText(version.source)} · {formatDate(version.createdAt)}</p></div>
            {version.version === application.version ? <span className="current-version">当前版本</span> : <button type="button" className="text-action" disabled title="保存版本快照后将开放版本比较功能">查看摘要</button>}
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
      productNotice: '仅包含申请准备数据，并非已经提交的 GOV.UK 申请。',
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
        <div><h1>{applicationTitle(application.route)}</h1><p>{displayText(application.route)} · {displayText(application.stage)} · 正式版本 {application.version} · 保存于 {formatDate(application.updatedAt)}</p></div>
        <div className="page-header-actions">
          <button type="button" className="secondary-action" onClick={() => { void navigate('/workspace/assistant'); }}>询问 AI</button>
          <button type="button" className="primary-action" onClick={() => setIsExportOpen(true)}>导出</button>
        </div>
      </header>
      <nav className="application-tabs" aria-label="申请流程导航">
        {TABS.map((item) => (
          <button type="button" data-active={tab === item.id} key={item.id} onClick={() => setSearchParams(item.id === 'profile' ? {} : { tab: item.id })}>
            {item.label}{item.id === 'proposals' && pendingCount ? <span>{pendingCount}</span> : null}
          </button>
        ))}
      </nav>
      <main className="application-tab-content">
        {tab === 'profile' ? <ApplicationFlowTab /> : null}
        {tab === 'steps' ? <StepsTab /> : null}
        {tab === 'materials' ? <MaterialsTab /> : null}
        {tab === 'proposals' ? <ProposalsTab selectedId={searchParams.get('proposal') ?? undefined} /> : null}
        {tab === 'history' ? <HistoryTab /> : null}
      </main>
      {isExportOpen ? (
        <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && setIsExportOpen(false)}>
          <aside className="export-drawer" role="dialog" aria-modal="true" aria-labelledby="export-title">
            <header><div><span className="page-kicker">正式版本 {application.version}</span><h2 id="export-title">导出申请准备数据</h2></div><button type="button" className="icon-close" aria-label="关闭导出面板" onClick={() => setIsExportOpen(false)}>×</button></header>
            <div className="export-content">
              <p>导出内容包括已确认的申请字段、办理步骤、材料清单和缺失信息。</p>
              <ul><li>不包含原始对话消息。</li><li>不包含尚未确认的 AI 建议。</li><li>导出文件不是正式的 GOV.UK 申请。</li></ul>
              <div className="export-format"><span>可用格式</span><strong>JSON 数据包</strong><p>PDF 和 Word 格式将在正式生成功能完成后开放。</p></div>
            </div>
            <footer><button type="button" className="secondary-action" onClick={() => setIsExportOpen(false)}>取消</button><button type="button" className="primary-action" onClick={exportApplication}>下载 JSON</button></footer>
          </aside>
        </div>
      ) : null}
    </div>
  )
}

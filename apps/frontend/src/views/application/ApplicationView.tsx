import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  getEffectiveWorkflowFieldStatus,
  isActionableWorkflowProposal,
  isWorkflowFieldComplete,
} from '../../features/application/types'
import type {
  WorkflowField,
  WorkflowMaterialStatus,
  WorkflowStepStatus,
} from '../../features/application/types'
import { useApplicationStore } from '../../store/useApplicationStore'
import { ContentSkeleton } from '../../components/feedback/ContentSkeleton'
import {
  APPLICATION_TABS,
  ApplicationExportDialog,
  ApplicationFlowPanel,
  ApplicationHistoryPanel,
  ApplicationManagerDrawer,
  ApplicationPageHeader,
  ApplicationProposalsPanel,
  ApplicationTabs,
  CreateApplicationPage,
  type ApplicationTab,
} from './components'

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
  'Standard Visitor visa': '旅游访问签证',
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
  'Visit information': '访问与行程信息',
  'Personal circumstances': '个人情况',
  'Travel history': '旅行与出入境记录',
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
  'CAS statement copy': 'CAS 文件副本',
  'Qualifications and evidence used to obtain the CAS': '获得 CAS 时使用的学历与录取证明',
  'English language evidence': '英语能力证明',
  'Financial evidence': '资金证明',
  'Academic Technology Approval Scheme certificate': '学术技术批准计划（ATAS）证书',
  'Parental or legal guardian consent and relationship evidence': '父母或法定监护人同意书及关系证明',
  'Financial sponsor consent': '官方资助方书面同意',
  'Dependant identity and relationship evidence': '随行家属身份与关系证明',
  'Tuberculosis test result': '肺结核检测证明',
  'Certificate of Sponsorship details': '担保证明信息',
  'Relationship evidence': '关系证明',
  Identity: '身份证明',
  'Supporting evidence': '辅助材料',
  Study: '学习材料',
  Funds: '资金材料',
  Employment: '工作材料',
  Relationship: '关系材料',
  Visit: '访问材料',
  Other: '其他',
  'Prepare a UK visa application': '准备英国签证申请',
  'Used to confirm identity and travel document details.': '用于确认身份和旅行证件信息。',
  'Documents not in English or Welsh may need an acceptable translation.': '非英语或威尔士语文件可能需要提供符合要求的翻译件。',
  'The Student visa application uses details from the CAS issued by the sponsor.': '学生签证申请需要使用担保方签发的 CAS 信息。',
  'Keep a copy to check the course and sponsor details. The required application item is the CAS reference number.': '建议保留副本用于核对课程和担保机构信息；正式申请必需的是 CAS 参考编号。',
  'Certificates, transcripts, online results or references may be required depending on the CAS and evidence provisions.': '根据 CAS 内容和证据规则，可能需要提供证书、成绩单、在线成绩或推荐材料。',
  'The evidence depends on whether English is met through sponsor assessment, a SELT, a UK qualification, an overseas degree or an exemption.': '所需材料取决于通过学校评估、SELT、英国学历、海外学位还是豁免满足英语要求。',
  'Whether evidence is required depends on the applicant’s circumstances and current rules.': '是否需要资金证明取决于申请人的具体情况和现行规定。',
  'Some courses and applicants require a valid ATAS certificate.': '部分课程和申请人需要提供有效的 ATAS 证书。',
  'Applicants under 18 may need consent and evidence of their relationship to a parent or guardian.': '未满 18 岁的申请人可能需要提供父母或监护人同意书及关系证明。',
  'Written consent may be required after recent financial sponsorship.': '最近接受过符合条件的官方资助时，可能需要资助方书面同意。',
  'Each eligible dependant applies separately and needs their own identity, relationship and financial evidence.': '每位符合条件的随行家属都需单独申请，并准备各自的身份证明、关系证明和资金材料。',
  'This may be required depending on where the applicant has lived and the application route.': '是否需要该证明取决于申请人的居住史和申请类型。',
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

function fieldStatusLabel(field: WorkflowField) {
  const status = getEffectiveWorkflowFieldStatus(field)
  if (status === 'confirmed') return '已确认'
  if (status === 'conflict') return '存在冲突'
  return field.required ? '缺少信息' : '未填写'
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
        <span>{field.required ? '必填' : '选填'} · {fieldStatusLabel(field)}</span>
      </div>
      <div>{input}</div>
      {field.help ? <p>{displayText(field.help)}</p> : null}
      {hasChanges ? (
        <div className="field-actions">
          <button type="button" className="text-action" onClick={() => setValue(savedValue)}>取消</button>
          <button type="submit" className="small-primary">保存字段</button>
        </div>
      ) : null}
    </form>
  )
}

function LegacyProfileTab() {
  const application = useApplicationStore((state) => state.application)
  const [section, setSection] = useState(application?.fields[0]?.section ?? '')
  const [mode, setMode] = useState<'fields' | 'draft'>('fields')
  if (!application) return null
  const sections = Array.from(new Set(application.fields.map((field) => field.section)))
  const activeSection = sections.includes(section) ? section : sections[0]
  const missingFields = application.fields.filter((field) =>
    field.required && !isWorkflowFieldComplete(field),
  )
  const missing = missingFields.length

  return (
    <div className="profile-layout">
      <aside className="application-section-nav" aria-label="申请信息章节">
        <strong>申请章节</strong>
        {sections.map((item) => (
          <button type="button" data-active={item === activeSection} key={item} onClick={() => { setSection(item); setMode('fields') }}>
            {displayText(item)}
            <span>{missingFields.filter((field) => field.section === item).length || ''}</span>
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
        <button type="button" className="secondary-action" onClick={() => setSection(missingFields[0]?.section ?? activeSection)}>检查缺失信息</button>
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

export function ApplicationView() {
  const application = useApplicationStore((state) => state.application)
  const applications = useApplicationStore((state) => state.applications)
  const isApplicationsLoading = useApplicationStore((state) => state.isApplicationsLoading)
  const applicationsError = useApplicationStore((state) => state.applicationsError)
  const syncStatus = useApplicationStore((state) => state.syncStatus)
  const loadApplications = useApplicationStore((state) => state.loadApplications)
  const switchApplication = useApplicationStore((state) => state.switchApplication)
  const startNewApplication = useApplicationStore((state) => state.startNewApplication)
  const deleteApplication = useApplicationStore((state) => state.deleteApplication)
  const [searchParams, setSearchParams] = useSearchParams()
  const [isExportOpen, setIsExportOpen] = useState(false)
  const [isApplicationManagerOpen, setIsApplicationManagerOpen] = useState(false)
  const requestedTab = searchParams.get('tab') as ApplicationTab | null
  const tab: ApplicationTab = APPLICATION_TABS.some((item) => item.id === requestedTab)
    ? requestedTab!
    : 'profile'
  const pendingCount = application?.proposals.filter(
    isActionableWorkflowProposal,
  ).length ?? 0

  const openApplicationManager = () => {
    setIsApplicationManagerOpen(true)
    void loadApplications()
  }

  const applicationManager = isApplicationManagerOpen ? (
    <ApplicationManagerDrawer
      applications={applications}
      currentApplicationId={application?.id}
      isLoading={isApplicationsLoading}
      error={applicationsError}
      resolveText={displayText}
      formatDate={formatDate}
      onClose={() => setIsApplicationManagerOpen(false)}
      onCreate={() => {
        startNewApplication()
        setSearchParams({})
      }}
      onSwitch={async (caseId) => {
        await switchApplication(caseId)
        setSearchParams({})
      }}
      onDelete={async (caseId) => {
        await deleteApplication(caseId)
        setSearchParams({})
      }}
    />
  ) : null

  if (!application && syncStatus === 'syncing') {
    return <main className="application-page"><ContentSkeleton variant="document" label="Loading application workflow" /></main>
  }

  if (!application) {
    return (
      <>
        <CreateApplicationPage
          resolveText={displayText}
          hasExistingApplications={applications.length > 0}
          onOpenApplications={openApplicationManager}
        />
        {applicationManager}
      </>
    )
  }

  return (
    <div className="application-page">
      <ApplicationPageHeader
        title={applicationTitle(application.route)}
        updatedAtLabel={formatDate(application.updatedAt)}
        navigation={(
          <ApplicationTabs
            activeTab={tab}
            pendingProposalCount={pendingCount}
            onChange={(nextTab) => {
              setSearchParams(nextTab === 'profile' ? {} : { tab: nextTab })
            }}
          />
        )}
        onManageApplications={openApplicationManager}
        onExport={() => setIsExportOpen(true)}
      />
      <main className="application-tab-content">
        {tab === 'profile' ? (
          <ApplicationFlowPanel
            fallback={<LegacyProfileTab />}
            materialStatusLabels={MATERIAL_STATUS_LABELS}
            resolveText={displayText}
          />
        ) : null}
        {tab === 'steps' ? <StepsTab /> : null}
        {tab === 'materials' ? <MaterialsTab /> : null}
        {tab === 'proposals' ? (
          <ApplicationProposalsPanel
            proposals={application.proposals}
            selectedId={searchParams.get('proposal') ?? undefined}
          />
        ) : null}
        {tab === 'history' ? (
          <ApplicationHistoryPanel
            versions={application.versions}
            currentVersion={application.version}
            resolveText={displayText}
            formatDate={formatDate}
          />
        ) : null}
      </main>
      {isExportOpen ? (
        <ApplicationExportDialog
          application={application}
          onClose={() => setIsExportOpen(false)}
        />
      ) : null}
      {applicationManager}
    </div>
  )
}

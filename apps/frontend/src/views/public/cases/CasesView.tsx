import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { casesFolderIllustration } from '../../../assets'
import './cases.css'

type CaseFilter = '全部' | 'Skilled Worker' | '学生签证' | '配偶签证' | 'Global Talent'

type CaseItem = {
  id: number
  title: string
  visaType: CaseFilter
  visaLabel: string
  background: string
  challenge: string
  solution: string
  materials: string
  risk: string
  submittedAt: string
  duration: string
  caseNo: string
}

const CASE_FILTERS: CaseFilter[] = ['全部', 'Skilled Worker', '学生签证', '配偶签证', 'Global Talent']

const CASES: CaseItem[] = [
  {
    id: 1,
    title: '软件工程师申请 Skilled Worker 签证',
    visaType: 'Skilled Worker',
    visaLabel: 'Skilled Worker',
    background: '32 岁，后端工程师，本科计算机专业，6 年工作经验，获英国公司雇佣。',
    challenge: '薪资未达 RQF Level 6 要求；职位描述与 SOC 匹配度不足。',
    solution: '优化职位 JD 与薪资结构；补充职责说明与项目贡献证据。',
    materials: '雇佣合同、薪资结构说明、项目职责清单、学历学位证、英语成绩。',
    risk: '注意 SOC 编码匹配与薪资门槛；确保雇主担保证明有效。',
    submittedAt: '2024-03-18',
    duration: '8 周',
    caseNo: 'C-2024-0318',
  },
  {
    id: 2,
    title: '学生签证后转 Skilled Worker 路径规划',
    visaType: '学生签证',
    visaLabel: '学生签证',
    background: '25 岁，硕士在读（商科），计划毕业后留英就业。',
    challenge: '对 PSW 与担保工作衔接不了解；时间规划与材料准备不充分。',
    solution: '制定 3 阶段规划：课程选择、实习求职、担保申请准备。',
    materials: 'CAS、资金证明、学术材料、求职记录、雇主调研与岗位清单。',
    risk: '关注签证有效期衔接；避免无担保工作或违反签证条款。',
    submittedAt: '2024-02-05',
    duration: '10 周',
    caseNo: 'C-2024-0205',
  },
  {
    id: 3,
    title: '配偶签证材料准备',
    visaType: '配偶签证',
    visaLabel: '配偶签证',
    background: '申请人与英国公民结婚，计划长期共同生活。',
    challenge: '同居时间证明不足；部分资金材料不符合要求。',
    solution: '梳理关系与同居证据链；补充连续共同生活证明与财务材料。',
    materials: '结婚证、共同账单、聊天记录、照片、财务收入证明、住房材料。',
    risk: '确保关系真实性与持续性；资金需满足最低收入要求。',
    submittedAt: '2024-01-12',
    duration: '12 周',
    caseNo: 'C-2024-0112',
  },
  {
    id: 4,
    title: 'Global Talent 背景评估与申请',
    visaType: 'Global Talent',
    visaLabel: 'Global Talent',
    background: '35 岁，AI 领域研究员，发表多篇高水平论文并参与国际项目。',
    challenge: '证明国际认可度与行业影响力；材料结构与逻辑不清晰。',
    solution: '明确评审标准匹配点；整合学术成果、引用数据与项目影响力证据。',
    materials: '推荐信、论文与引用、项目成果、媒体报道、演讲与奖项材料。',
    risk: '需来自认可机构的背书支持；材料需真实、可验证。',
    submittedAt: '2023-12-28',
    duration: '16 周',
    caseNo: 'C-2023-1228',
  },
]

const SORT_OPTIONS = ['最新案例', '处理周期短', '签证类型']

function CaseFieldIcon({ name }: { name: 'visa' | 'user' | 'challenge' | 'solution' | 'material' | 'risk' | 'date' | 'time' | 'case' }) {
  if (name === 'user') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 21a7 7 0 0 1 14 0" />
      </svg>
    )
  }

  if (name === 'challenge') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 11h7a4 4 0 0 1 0 8H8" />
        <path d="m10 15-3 4 3 4M14 5h3v6h-6V8a3 3 0 0 1 3-3Z" />
      </svg>
    )
  }

  if (name === 'solution') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 13 11 7l3 3 5-5" />
        <path d="M19 5v5h-5M5 19h14" />
      </svg>
    )
  }

  if (name === 'material') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 7h6l2 2h8v10H4V7Z" />
        <path d="M7 13h8" />
      </svg>
    )
  }

  if (name === 'risk') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="m12 4 9 16H3L12 4Z" />
        <path d="M12 10v4M12 17h.01" />
      </svg>
    )
  }

  if (name === 'date') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M6 5h12v15H6V5Z" />
        <path d="M9 3v4M15 3v4M6 10h12" />
      </svg>
    )
  }

  if (name === 'time') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" />
        <path d="M12 7v5l3 2" />
      </svg>
    )
  }

  if (name === 'case') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 4h7l4 4v12H7V4Z" />
        <path d="M14 4v5h4M10 13h5M10 16h4" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M7 4h10v16H7V4Z" />
      <path d="M10 8h4M10 12h4M10 16h3" />
    </svg>
  )
}

function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m20 20-4.5-4.5" />
      <path d="M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14Z" />
    </svg>
  )
}

function CaseCard({ item }: { item: CaseItem }) {
  const fields = [
    { label: '签证类型', value: item.visaLabel, icon: 'visa' as const },
    { label: '用户背景摘要', value: item.background, icon: 'user' as const },
    { label: '主要挑战', value: item.challenge, icon: 'challenge' as const },
    { label: '处理方式', value: item.solution, icon: 'solution' as const },
    { label: '材料重点', value: item.materials, icon: 'material' as const },
    { label: '风险提醒', value: item.risk, icon: 'risk' as const },
  ]

  return (
    <article className="cases-card">
      <div className="cases-card-heading">
        <span className="cases-card-index">{item.id}</span>
        <h2>{item.title}</h2>
        <span className="cases-card-tag">{item.visaLabel}</span>
      </div>

      <dl className="cases-field-list">
        {fields.map((field) => (
          <div key={field.label}>
            <dt>
              <CaseFieldIcon name={field.icon} />
              {field.label}
            </dt>
            <dd>{field.value}</dd>
          </div>
        ))}
      </dl>

      <div className="cases-card-meta">
        <span>
          <CaseFieldIcon name="date" />
          提交时间 {item.submittedAt}
        </span>
        <span>
          <CaseFieldIcon name="time" />
          处理周期 {item.duration}
        </span>
        <span>
          <CaseFieldIcon name="case" />
          案例编号 {item.caseNo}
        </span>
        <Link to="/workspace/overview" aria-label={`查看${item.title}详情`}>
          查看详情
          <span aria-hidden="true">→</span>
        </Link>
      </div>
    </article>
  )
}

export function CasesView() {
  const [activeFilter, setActiveFilter] = useState<CaseFilter>('全部')
  const [keyword, setKeyword] = useState('')
  const [sortBy, setSortBy] = useState(SORT_OPTIONS[0])

  const filteredCases = useMemo(() => {
    const normalizedKeyword = keyword.trim().toLowerCase()

    return CASES.filter((item) => {
      const matchesFilter = activeFilter === '全部' || item.visaType === activeFilter
      const searchable = [
        item.title,
        item.visaLabel,
        item.background,
        item.challenge,
        item.solution,
        item.materials,
        item.risk,
        item.caseNo,
      ]
        .join(' ')
        .toLowerCase()

      return matchesFilter && (!normalizedKeyword || searchable.includes(normalizedKeyword))
    })
  }, [activeFilter, keyword])

  return (
    <section className="cases-page" aria-labelledby="cases-title">
      <div className="cases-hero">
        <div className="cases-hero-copy">
          <h1 id="cases-title">案例精选 / Cases</h1>
          <p>基于过往咨询的真实案例参考，为您的海外计划提供思路与借鉴。</p>
        </div>
        <div className="cases-hero-visual" aria-hidden="true">
          <img src={casesFolderIllustration} alt="" />
        </div>
      </div>

      <div className="cases-toolbar" aria-label="案例筛选">
        <div className="cases-filter-list" role="list" aria-label="签证类型筛选">
          {CASE_FILTERS.map((filter) => (
            <button
              aria-pressed={activeFilter === filter}
              className={activeFilter === filter ? 'is-active' : ''}
              key={filter}
              onClick={() => setActiveFilter(filter)}
              type="button"
            >
              {filter}
            </button>
          ))}
        </div>

        <div className="cases-search-sort">
          <label className="cases-search">
            <span className="sr-only">搜索关键词</span>
            <input
              onChange={(event) => setKeyword(event.target.value)}
              placeholder="搜索关键词（职业、行业、国家等）"
              type="search"
              value={keyword}
            />
            <SearchIcon />
          </label>

          <label className="cases-sort">
            <span className="sr-only">排序方式</span>
            <select onChange={(event) => setSortBy(event.target.value)} value={sortBy}>
              {SORT_OPTIONS.map((option) => (
                <option key={option}>{option}</option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="cases-notice" role="note">
        <span aria-hidden="true">i</span>
        <p>以下案例仅供参考，最终结果取决于个人情况及官方审核要求。</p>
        <strong>共 56 个案例</strong>
      </div>

      <div className="cases-grid" aria-live="polite">
        {filteredCases.map((item) => (
          <CaseCard item={item} key={item.caseNo} />
        ))}
      </div>

      {filteredCases.length === 0 ? (
        <div className="cases-empty" role="status">
          没有匹配的案例，请调整筛选条件或关键词。
        </div>
      ) : null}

      <div className="cases-disclaimer" role="note">
        <span aria-hidden="true">
          <CaseFieldIcon name="risk" />
        </span>
        UK Visa Compass 提供专业的方案规划与材料指导服务，不提供法律建议或官方保证。最终结果以官方审核为准。
      </div>
    </section>
  )
}

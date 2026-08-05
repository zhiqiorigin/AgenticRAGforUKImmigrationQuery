import { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { casesFolderIllustration } from '../../../assets'
import './cases.css'

type CaseFilter = '全部' | 'Skilled Worker' | '学生签证' | '配偶签证' | 'Global Talent'

const CASE_FILTERS: CaseFilter[] = ['全部', 'Skilled Worker', '学生签证', '配偶签证', 'Global Talent']

const CASES = [
  {
    id: 1, title: '软件工程师申请 Skilled Worker 签证', visaLabel: 'Skilled Worker', visaType: 'Skilled Worker' as CaseFilter,
    background: '32 岁，后端工程师，本科计算机专业，6 年工作经验，获英国公司雇佣。',
    challenge: '薪资未达 RQF Level 6 要求；职位描述与 SOC 匹配度不足。',
    solution: '优化职位 JD 与薪资结构；补充职责说明与项目贡献证据。',
    risk: '注意 SOC 编码匹配与薪资门槛；确保雇主担保证明有效。',
    submittedAt: '2024-03-18', duration: '8 周', caseNo: 'C-2024-0318',
  },
  {
    id: 2, title: '学生签证后转 Skilled Worker 路径规划', visaLabel: '学生签证', visaType: '学生签证' as CaseFilter,
    background: '25 岁，硕士在读（商科），计划毕业后留英就业。',
    challenge: '对 PSW 与担保工作衔接不了解；时间规划与材料准备不充分。',
    solution: '制定 3 阶段规划：课程选择、实习求职、担保申请准备。',
    risk: '关注签证有效期衔接；避免无担保工作或违反签证条款。',
    submittedAt: '2024-02-05', duration: '10 周', caseNo: 'C-2024-0205',
  },
  {
    id: 3, title: '配偶签证材料准备', visaLabel: '配偶签证', visaType: '配偶签证' as CaseFilter,
    background: '申请人与英国公民结婚，计划长期共同生活。',
    challenge: '同居时间证明不足；部分资金材料不符合要求。',
    solution: '梳理关系与同居证据链；补充连续共同生活证明与财务材料。',
    risk: '确保关系真实性与持续性；资金需满足最低收入要求。',
    submittedAt: '2024-01-12', duration: '12 周', caseNo: 'C-2024-0112',
  },
  {
    id: 4, title: 'Global Talent 背景评估与申请', visaLabel: 'Global Talent', visaType: 'Global Talent' as CaseFilter,
    background: '35 岁，AI 领域研究员，发表多篇高水平论文并参与国际项目。',
    challenge: '证明国际认可度与行业影响力；材料结构与逻辑不清晰。',
    solution: '明确评审标准匹配点；整合学术成果、引用数据与项目影响力证据。',
    risk: '需来自认可机构的背书支持；材料需真实、可验证。',
    submittedAt: '2023-12-28', duration: '16 周', caseNo: 'C-2023-1228',
  },
]

export function CasesView() {
  const [activeFilter, setActiveFilter] = useState<CaseFilter>('全部')

  const filteredCases = useMemo(() =>
    activeFilter === '全部' ? CASES : CASES.filter((c) => c.visaType === activeFilter),
    [activeFilter],
  )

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
        <div className="cases-filter-list" role="list">
          {CASE_FILTERS.map((filter) => (
            <button
              aria-pressed={activeFilter === filter}
              className={activeFilter === filter ? 'is-active' : ''}
              key={filter}
              onClick={() => setActiveFilter(filter)}
              type="button"
            >{filter}</button>
          ))}
        </div>
      </div>

      <div className="cases-notice" role="note">
        <span aria-hidden="true">i</span>
        <p>以下案例仅供参考，最终结果取决于个人情况及官方审核要求。</p>
        <strong>共 {filteredCases.length} 个案例</strong>
      </div>

      <div className="cases-grid" aria-live="polite">
        {filteredCases.map((item) => (
          <article className="cases-card" key={item.caseNo}>
            <div className="cases-card-heading">
              <span className="cases-card-index">{item.id}</span>
              <h2>{item.title}</h2>
              <span className="cases-card-tag">{item.visaLabel}</span>
            </div>
            <dl className="cases-field-list">
              <div><dt><span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%', background: '#0b63ce', flexShrink: 0 }} />背景</dt><dd>{item.background}</dd></div>
              <div><dt><span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%', background: '#f59e0b', flexShrink: 0 }} />挑战</dt><dd>{item.challenge}</dd></div>
              <div><dt><span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%', background: '#22c55e', flexShrink: 0 }} />方案</dt><dd>{item.solution}</dd></div>
              <div><dt><span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%', background: '#ef4444', flexShrink: 0 }} />风险</dt><dd>{item.risk}</dd></div>
            </dl>
            <div className="cases-card-meta">
              <span>提交时间 {item.submittedAt}</span>
              <span>处理周期 {item.duration}</span>
              <span>案例编号 {item.caseNo}</span>
              <Link to="/workspace/overview" aria-label={`查看${item.title}详情`}>查看详情<span aria-hidden="true">→</span></Link>
            </div>
          </article>
        ))}
      </div>

      {filteredCases.length === 0 && (
        <div className="cases-empty" role="status">没有匹配的案例，请调整筛选条件。</div>
      )}

      <div className="cases-disclaimer" role="note">
        UKVisaCompass 提供专业的方案规划与材料指导服务，不提供法律建议或官方保证。最终结果以官方审核为准。
      </div>
    </section>
  )
}

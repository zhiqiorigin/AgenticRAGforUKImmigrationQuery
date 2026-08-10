import { Link } from 'react-router-dom'
import { checkBadgeIcon, evaluationReportIllustration } from '../../../assets'
import './evaluation.css'

const CAPABILITIES = [
  { label: 'AI 智能评估' }, { label: '专家人工复核' }, { label: '个性化建议报告' }, { label: '快速出结果' },
]

const EVALUATION_STEPS = [
  { title: '信息收集', description: '填写签证目标和个人背景' },
  { title: '资格匹配', description: 'AI 匹配签证类型与要求' },
  { title: '评分评估', description: '多维度评估成功概率' },
  { title: '专家复核', description: '持牌顾问人工复核' },
  { title: '报告交付', description: '获取评估报告与建议' },
]

const VALUE_ITEMS = [
  { title: '明确签证路径', description: '匹配最适合您的签证类别，提高申请成功率。' },
  { title: '提前发现风险', description: '识别潜在问题与材料短板，提前规划解决方案。' },
  { title: '节省时间成本', description: '避免盲目申请，节省时间与金钱成本。' },
  { title: '个性化策略建议', description: '获取针对您背景定制的申请策略。' },
]

export function EvaluationView() {
  return (
    <section className="evaluation-page" aria-labelledby="evaluation-title">
      <div className="evaluation-layout" style={{ gridTemplateColumns: '1fr' }}>
        <div className="evaluation-main">
          <section className="evaluation-hero">
            <div className="evaluation-hero-copy">
              <h1 id="evaluation-title">签证评估</h1>
              <p className="evaluation-lede">全面评估您的资格与成功率，制定最优申请策略</p>
              <div className="evaluation-capabilities" aria-label="评估能力">
                {CAPABILITIES.map((cap) => (
                  <span key={cap.label}>
                    <img src={checkBadgeIcon} alt="" aria-hidden="true" />
                    {cap.label}
                  </span>
                ))}
              </div>
            </div>
            <div className="evaluation-hero-visual" aria-hidden="true">
              <img src={evaluationReportIllustration} alt="" />
            </div>
          </section>

          <section className="evaluation-flow" aria-labelledby="evaluation-flow-title">
            <h2 id="evaluation-flow-title">我们的评估流程</h2>
            <ol className="evaluation-flow-list">
              {EVALUATION_STEPS.map((step) => (
                <li key={step.title}>
                  <span className="evaluation-flow-icon">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="1.5" /><path d="m9 12 2 2 4-4" stroke="currentColor" strokeWidth="1.5" fill="none" /></svg>
                  </span>
                  <strong>{step.title}</strong>
                  <span>{step.description}</span>
                </li>
              ))}
            </ol>
          </section>

          <section className="evaluation-value" aria-labelledby="evaluation-value-title">
            <h2 id="evaluation-value-title">评估的核心价值</h2>
            <div className="evaluation-value-grid">
              {VALUE_ITEMS.map((item) => (
                <article key={item.title}>
                  <span className="evaluation-value-icon">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" /><path d="m9 12 2 2 4-4" stroke="#fff" strokeWidth="2" fill="none" /></svg>
                  </span>
                  <div><h3>{item.title}</h3><p>{item.description}</p></div>
                </article>
              ))}
            </div>
          </section>

          <section className="evaluation-cta" aria-label="立即评估">
            <div>
              <h2>不确定自己适合哪种签证？</h2>
              <p>先进行评估，获取专业建议以后再决定下一步。</p>
            </div>
            <Link to="/workspace/overview">立即评估<span aria-hidden="true">→</span></Link>
          </section>
        </div>

      </div>
    </section>
  )
}

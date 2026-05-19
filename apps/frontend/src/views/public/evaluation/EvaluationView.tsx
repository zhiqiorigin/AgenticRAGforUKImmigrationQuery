import { Link } from 'react-router-dom'
import { checkBadgeIcon, evaluationReportIllustration } from '../../../assets'
import './evaluation.css'

type Capability = {
  label: string
}

type EvaluationStep = {
  title: string
  description: string
  icon: 'document' | 'match' | 'score' | 'review' | 'report'
}

type ValueItem = {
  title: string
  description: string
  icon: 'route' | 'risk' | 'time' | 'strategy'
}

type Plan = {
  title: string
  subtitle: string
  price: string
  featured?: boolean
  features: string[]
}

const CAPABILITIES: Capability[] = [
  { label: 'AI 智能评估' },
  { label: '专家人工复核' },
  { label: '个性化建议报告' },
  { label: '快速出结果' },
]

const EVALUATION_STEPS: EvaluationStep[] = [
  { title: '信息收集', description: '填写签证目标和个人背景', icon: 'document' },
  { title: '资格匹配', description: 'AI 匹配签证类型与要求', icon: 'match' },
  { title: '评分评估', description: '多维度评估成功概率', icon: 'score' },
  { title: '专家复核', description: '持牌顾问人工复核', icon: 'review' },
  { title: '报告交付', description: '获取评估报告与建议', icon: 'report' },
]

const VALUE_ITEMS: ValueItem[] = [
  { title: '明确签证路径', description: '匹配最适合您的签证类别，提高申请成功率。', icon: 'route' },
  { title: '提前发现风险', description: '识别潜在问题与材料短板，提前规划解决方案。', icon: 'risk' },
  { title: '节省时间成本', description: '避免盲目申请，节省时间与金钱成本。', icon: 'time' },
  { title: '个性化策略建议', description: '获取针对您背景定制的申请策略。', icon: 'strategy' },
]

const PLANS: Plan[] = [
  {
    title: '基础评估',
    subtitle: 'AI 初步评估报告',
    price: '£49',
    features: ['基本评估报告', '匹配签证类型', '风险提示'],
  },
  {
    title: '标准评估',
    subtitle: 'AI + 专家复核报告',
    price: '£129',
    featured: true,
    features: ['全面资格评估', '成功率评分', '专家复核建议', '组合解读咨询（15 分钟）'],
  },
  {
    title: '深度评估',
    subtitle: '深度顾问一对一评估',
    price: '£199',
    features: ['深度背景分析', '个性化策略规划', '一对一咨询（30 分钟）', '后续问答支持（7 天）'],
  },
]

function EvaluationIcon({ name }: { name: EvaluationStep['icon'] | ValueItem['icon'] }) {
  if (name === 'document') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 4h7l4 4v12H7V4Z" />
        <path d="M14 4v5h4M10 13h5M10 16h4" />
      </svg>
    )
  }

  if (name === 'match') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M11 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21a7 7 0 0 1 10.7-5.9" />
        <path d="m16 18 2 2 4-5" />
      </svg>
    )
  }

  if (name === 'score') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 5h14v14H5V5Z" />
        <path d="m8 12 2.2 2.2L16 8.5M8 17h8" />
      </svg>
    )
  }

  if (name === 'review') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 21a7 7 0 0 1 14 0" />
        <path d="m16 6 1.5 1.5L21 4" />
      </svg>
    )
  }

  if (name === 'report') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M6 4h12v16H6V4Z" />
        <path d="m9 12 2 2 4-5M9 17h6" />
      </svg>
    )
  }

  if (name === 'route') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M6 19V5h12v14H6Z" />
        <path d="M9 8h6M9 12h5M9 16h3" />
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

  if (name === 'time') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" />
        <path d="M12 7v5l3 2" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m12 3 2.4 5 5.6.8-4 3.9.9 5.5-4.9-2.6-4.9 2.6.9-5.5-4-3.9 5.6-.8L12 3Z" />
    </svg>
  )
}

export function EvaluationView() {
  return (
    <section className="evaluation-page" aria-labelledby="evaluation-title">
      <div className="evaluation-layout">
        <div className="evaluation-main">
          <section className="evaluation-hero">
            <div className="evaluation-hero-copy">
              <h1 id="evaluation-title">签证评估</h1>
              <p className="evaluation-lede">全面评估您的资格与成功率，制定最优申请策略</p>

              <div className="evaluation-capabilities" aria-label="评估能力">
                {CAPABILITIES.map((capability) => (
                  <span key={capability.label}>
                    <img src={checkBadgeIcon} alt="" aria-hidden="true" />
                    {capability.label}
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
                    <EvaluationIcon name={step.icon} />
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
                    <EvaluationIcon name={item.icon} />
                  </span>
                  <div>
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>
                  </div>
                </article>
              ))}
            </div>
          </section>

          <section className="evaluation-cta" aria-label="立即评估">
            <div>
              <h2>不确定自己适合哪种签证？</h2>
              <p>先进行评估，获取专业建议以后再决定下一步。</p>
            </div>
            <Link to="/workspace/overview" aria-label="立即开始签证评估">
              立即评估
              <span aria-hidden="true">→</span>
            </Link>
          </section>
        </div>

        <aside className="evaluation-plans" aria-labelledby="evaluation-plans-title">
          <h2 id="evaluation-plans-title">选择评估方案</h2>
          <div className="evaluation-plan-list">
            {PLANS.map((plan) => (
              <article className={`evaluation-plan ${plan.featured ? 'is-featured' : ''}`} key={plan.title}>
                <div className="evaluation-plan-heading">
                  <div>
                    <h3>{plan.title}</h3>
                    <p>{plan.subtitle}</p>
                  </div>
                  <strong>{plan.price}</strong>
                </div>
                <ul>
                  {plan.features.map((feature) => (
                    <li key={feature}>
                      <img src={checkBadgeIcon} alt="" aria-hidden="true" />
                      {feature}
                    </li>
                  ))}
                </ul>
                <Link to="/workspace/overview">{plan.featured ? '选择此方案' : '选择此方案'}</Link>
              </article>
            ))}
          </div>
        </aside>
      </div>
    </section>
  )
}

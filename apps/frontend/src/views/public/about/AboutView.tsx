import { Link } from 'react-router-dom'
import { checkBadgeIcon, compassStarIcon, ukLandmarkShieldIllustration } from '../../../assets'
import './about.css'

type Principle = {
  title: string
  description: string
  icon: 'clarity' | 'privacy' | 'strategy'
}

type Capability = {
  title: string
  description: string
}

type Metric = {
  value: string
  label: string
}

const METRICS: Metric[] = [
  { value: '8+', label: '核心签证方向' },
  { value: '1:1', label: '顾问复核机制' },
  { value: '72h', label: '关键问题响应' },
]

const PRINCIPLES: Principle[] = [
  {
    title: '把复杂规则翻译成清晰行动',
    description: '我们将签证要求、材料逻辑和时间节点拆成可执行步骤，帮助用户少走弯路。',
    icon: 'clarity',
  },
  {
    title: '尊重每一份个人材料',
    description: '申请材料承载真实经历。我们以最小必要原则处理信息，并强调隐私与数据安全。',
    icon: 'privacy',
  },
  {
    title: '先评估风险，再规划路径',
    description: '不把每个问题都包装成标准答案，而是先识别风险，再给出更稳妥的策略。',
    icon: 'strategy',
  },
]

const CAPABILITIES: Capability[] = [
  { title: '签证资格评估', description: '结合背景、目标和材料基础，判断适合的签证方向与可行性。' },
  { title: '材料结构梳理', description: '围绕官方要求建立材料清单、证据链和补充说明。' },
  { title: '申请节奏规划', description: '拆解准备、审核、递交和后续跟进节点，减少临时返工。' },
  { title: '案例经验沉淀', description: '从过往咨询场景中提炼常见风险，作为规划时的参考。' },
]

function AboutIcon({ name }: { name: Principle['icon'] }) {
  if (name === 'privacy') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 10V8a5 5 0 0 1 10 0v2M6 10h12v10H6V10Z" />
        <path d="M12 14v3" />
      </svg>
    )
  }

  if (name === 'strategy') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 19 19 5" />
        <path d="M8 5h11v11M5 9h4M5 13h8M5 17h12" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6 4h12v16H6V4Z" />
      <path d="M9 8h6M9 12h6M9 16h4" />
    </svg>
  )
}

export function AboutView() {
  return (
    <section className="about-page" aria-labelledby="about-title">
      <div className="about-hero">
        <div className="about-hero-copy">
          <p className="about-eyebrow">About UK Visa Compass</p>
          <h1 id="about-title">让英国签证规划更清晰、更可执行</h1>
          <p className="about-lede">
            UK Visa Compass 面向计划赴英学习、工作、团聚和发展的用户，提供评估、材料梳理与申请路径规划支持。
            我们关注的是把复杂信息转化为明确下一步。
          </p>

          <div className="about-actions">
            <Link className="about-primary-action" to="/evaluation">开始评估</Link>
            <Link className="about-secondary-action" to="/cases">查看案例</Link>
          </div>
        </div>

        <div className="about-hero-panel" aria-label="平台概览">
          <img className="about-hero-illustration" src={ukLandmarkShieldIllustration} alt="" aria-hidden="true" />
          <div className="about-metrics">
            {METRICS.map((metric) => (
              <article key={metric.label}>
                <strong>{metric.value}</strong>
                <span>{metric.label}</span>
              </article>
            ))}
          </div>
        </div>
      </div>

      <section className="about-principles" aria-labelledby="about-principles-title">
        <div className="about-section-heading">
          <p>Our approach</p>
          <h2 id="about-principles-title">我们相信好的签证服务应该先建立判断力</h2>
        </div>

        <div className="about-principle-grid">
          {PRINCIPLES.map((item) => (
            <article key={item.title}>
              <span className="about-principle-icon">
                <AboutIcon name={item.icon} />
              </span>
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="about-workflow" aria-labelledby="about-workflow-title">
        <div>
          <p className="about-eyebrow">How we work</p>
          <h2 id="about-workflow-title">AI 效率与顾问经验结合</h2>
          <p>
            我们使用结构化问答和资料清单提高效率，再通过人工复核处理个案差异。这样既能快速定位问题，
            也不会忽视个人背景里的关键细节。
          </p>
        </div>

        <ol className="about-workflow-list">
          <li>
            <span>01</span>
            <strong>收集背景</strong>
            <p>了解目标、身份、时间线和现有材料基础。</p>
          </li>
          <li>
            <span>02</span>
            <strong>识别风险</strong>
            <p>标记资格、资金、关系证明和雇主担保等关键风险。</p>
          </li>
          <li>
            <span>03</span>
            <strong>制定路径</strong>
            <p>输出更适合的签证方向、材料重点和准备顺序。</p>
          </li>
        </ol>
      </section>

      <section className="about-capabilities" aria-labelledby="about-capabilities-title">
        <div className="about-section-heading">
          <p>Capabilities</p>
          <h2 id="about-capabilities-title">我们提供的核心支持</h2>
        </div>

        <div className="about-capability-grid">
          {CAPABILITIES.map((item) => (
            <article key={item.title}>
              <img src={checkBadgeIcon} alt="" aria-hidden="true" />
              <div>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="about-cta" aria-label="联系顾问">
        <img src={compassStarIcon} alt="" aria-hidden="true" />
        <div>
          <h2>准备开始规划您的英国签证路径？</h2>
          <p>先完成一次评估，我们会帮助您确认方向、材料重点和下一步行动。</p>
        </div>
        <Link to="/workspace/overview">进入工作台</Link>
      </section>
    </section>
  )
}

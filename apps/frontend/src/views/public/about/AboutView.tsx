import { Link } from 'react-router-dom'
import { compassStarIcon, ukLandmarkShieldIllustration } from '../../../assets'
import './about.css'

const METRICS = [
  { value: '8+', label: '核心签证方向' },
  { value: '1:1', label: '顾问复核机制' },
  { value: '72h', label: '关键问题响应' },
]

const PRINCIPLES = [
  { title: '把复杂规则翻译成清晰行动', description: '我们将签证要求、材料逻辑和时间节点拆成可执行步骤，帮助用户少走弯路。' },
  { title: '尊重每一份个人材料', description: '申请材料承载真实经历。我们以最小必要原则处理信息，并强调隐私与数据安全。' },
  { title: '先评估风险，再规划路径', description: '不把每个问题都包装成标准答案，而是先识别风险，再给出更稳妥的策略。' },
]

const CAPABILITIES = [
  { title: '签证资格评估', description: '结合背景、目标和材料基础，判断适合的签证方向与可行性。' },
  { title: '材料结构梳理', description: '围绕官方要求建立材料清单、证据链和补充说明。' },
  { title: '申请节奏规划', description: '拆解准备、审核、递交和后续跟进节点，减少临时返工。' },
  { title: '案例经验沉淀', description: '从过往咨询场景中提炼常见风险，作为规划时的参考。' },
]

export function AboutView() {
  return (
    <section className="about-page" aria-labelledby="about-title">
      <div className="about-hero">
        <div className="about-hero-copy">
          <p className="about-eyebrow">About UKVisaCompass</p>
          <h1 id="about-title">让英国签证规划更清晰、更可执行</h1>
          <p className="about-lede">
            UKVisaCompass 面向计划赴英学习、工作、团聚和发展的用户，提供评估、材料梳理与申请路径规划支持。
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
                <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg>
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
          <p>我们使用结构化问答和资料清单提高效率，再通过人工复核处理个案差异。</p>
        </div>
        <ol className="about-workflow-list">
          {[
            { step: '01', title: '收集背景', desc: '了解目标、身份、时间线和现有材料基础。' },
            { step: '02', title: '识别风险', desc: '标记资格、资金、关系证明和雇主担保等关键风险。' },
            { step: '03', title: '制定路径', desc: '输出更适合的签证方向、材料重点和准备顺序。' },
          ].map((item) => (
            <li key={item.step}><span>{item.step}</span><strong>{item.title}</strong><p>{item.desc}</p></li>
          ))}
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
              <svg viewBox="0 0 24 24" aria-hidden="true" width="20" height="20"><circle cx="12" cy="12" r="10" fill="rgba(11,99,206,0.12)" /><path d="m9 12 2 2 4-4" stroke="#0b63ce" strokeWidth="2" fill="none" /></svg>
              <div><h3>{item.title}</h3><p>{item.description}</p></div>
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

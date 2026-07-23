import { Link } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../../../assets'
import './landing.css'
import './landing-redesign.css'

const START_STEPS = [
  { number: '01', title: '说明你的情况', copy: '从目标、国籍、所在地和时间安排开始，不需要先理解复杂的签证术语。' },
  { number: '02', title: '查看政策依据', copy: '系统检索相关 GOV.UK 页面，标出关键条件、例外和仍需确认的信息。' },
  { number: '03', title: '生成下一步清单', copy: '把结论转成申请事实、材料任务和可追踪的准备进度。' },
]

const CAPABILITIES = [
  { title: '政策可追溯', copy: '重要判断连接到原始 GOV.UK 页面，便于你核查最新规则。' },
  { title: '信息不足先澄清', copy: '不会用猜测补全案件事实；缺少关键信息时先向你提问。' },
  { title: '申请任务集中管理', copy: '在一个工作区管理事实、步骤、材料、AI 建议与版本变化。' },
]

export function LandingView() {
  return (
    <div className="product-landing">
      <header className="product-hero">
        <div className="product-hero-inner">
          <div className="product-hero-copy">
            <p className="product-eyebrow">英国签证信息与申请准备助手</p>
            <h1><span>看懂英国签证路线</span><span>知道下一步做什么</span></h1>
            <p className="product-hero-lede">基于 GOV.UK 来源回答问题、整理申请材料，并持续跟踪准备进度。</p>
            <div className="product-hero-actions">
              <Link className="product-button primary" to="/workspace/application">免费检查签证路线</Link>
              <Link className="product-button secondary" to="/workspace/assistant">先问一个政策问题</Link>
            </div>
            <p className="product-independent-note"><span aria-hidden="true">i</span> 独立信息服务，并非 GOV.UK 或 Home Office。AI 输出不构成法律意见。</p>
          </div>

          <div className="product-answer-preview" aria-label="带来源的签证回答示例">
            <div className="preview-window-bar"><span /><span /><span /><strong>政策助手</strong></div>
            <div className="preview-question">我已有 CAS，申请 Student visa 还需要准备什么？</div>
            <div className="preview-answer">
              <span className="preview-status">有 GOV.UK 来源</span>
              <h2>你通常还需要证明身份、资金情况，并按要求提供相关材料。</h2>
              <p>具体要求会受到国籍、课程、申请地点和个人情况影响。</p>
              <div className="preview-source"><span>1</span><div><strong>Student visa: Documents you must provide</strong><small>GOV.UK · 打开原始来源</small></div></div>
              <div className="preview-next"><span>下一步</span><strong>确认你计划从英国境内还是境外申请</strong></div>
            </div>
          </div>
        </div>
      </header>

      <main>
        <section className="product-section product-start" aria-labelledby="start-title">
          <div className="product-section-heading">
            <p className="product-eyebrow">从问题到行动</p>
            <h2 id="start-title">复杂规则，也可以按步骤完成</h2>
            <p>不从宣传承诺开始，而是从你的情况、政策依据和下一步任务开始。</p>
          </div>
          <div className="product-step-list">
            {START_STEPS.map((step) => (
              <article key={step.number}>
                <span>{step.number}</span>
                <div><h3>{step.title}</h3><p>{step.copy}</p></div>
              </article>
            ))}
          </div>
        </section>

        <section className="product-section product-evidence" aria-labelledby="evidence-title">
          <div className="product-evidence-copy">
            <p className="product-eyebrow">可检查，而不只是看起来确定</p>
            <h2 id="evidence-title">每个重要判断，都应该说明依据和边界</h2>
            <p>签证规则会变化，也经常取决于个人事实。UKVisaCompass 把来源、缺失信息和下一步一起展示，帮助你在行动前核查。</p>
            <Link className="product-text-link" to="/workspace/policies">查看政策与来源 <span aria-hidden="true">→</span></Link>
          </div>
          <div className="product-capability-list">
            {CAPABILITIES.map((item) => <article key={item.title}><span aria-hidden="true">✓</span><div><h3>{item.title}</h3><p>{item.copy}</p></div></article>)}
          </div>
        </section>

        <section className="product-section product-boundaries" aria-labelledby="boundary-title">
          <div className="product-section-heading">
            <p className="product-eyebrow">使用边界</p>
            <h2 id="boundary-title">知道产品能做什么，也知道什么时候需要专业人士</h2>
          </div>
          <div className="product-boundary-grid">
            <article><span>适合</span><h3>政策理解与申请准备</h3><ul><li>比较常见签证路线</li><li>理解资格、费用与材料要求</li><li>整理信息、任务和证据</li></ul></article>
            <article><span>需要额外帮助</span><h3>复杂或高风险案件</h3><ul><li>拒签、上诉或移民违规记录</li><li>复杂刑事、家庭或人权问题</li><li>需要受监管法律意见的情况</li></ul></article>
          </div>
        </section>

        <section className="product-final-cta" aria-labelledby="final-cta-title">
          <img src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
          <div><p className="product-eyebrow">从你的情况开始</p><h2 id="final-cta-title">先找出最合适的下一步</h2><p>创建申请工作区，或先用一个政策问题了解产品如何工作。</p></div>
          <Link className="product-button primary" to="/workspace/application">开始免费检查</Link>
        </section>
      </main>

      <footer className="product-footer">
        <div><Link to="/"><img src={ukvisacompassLogoMark} alt="" aria-hidden="true" /><strong>UKVisaCompass</strong></Link><p>英国签证政策信息与申请准备工具</p></div>
        <nav aria-label="Footer navigation"><Link to="/about">关于与资质</Link><Link to="/services">签证路线</Link><Link to="/workspace/policies">政策与来源</Link></nav>
        <p>© 2026 UKVisaCompass · 独立信息服务</p>
      </footer>
    </div>
  )
}

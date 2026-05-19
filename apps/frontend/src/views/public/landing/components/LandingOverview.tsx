import type { CSSProperties } from 'react'

const PROCESS_ITEMS = [
  { step: '01', title: '发起对话', body: '描述目标与疑问', icon: 'chat' },
  { step: '02', title: '补全信息', body: '追问关键事实', icon: 'user' },
  { step: '03', title: '检索政策', body: '引用政策来源', icon: 'cloud' },
  { step: '04', title: '生成方案', body: '给出路径与清单', icon: 'file' },
  { step: '05', title: '迭代确认', body: '修正判断与建议', icon: 'submit' },
  { step: '06', title: '导出行动', body: '生成下一步计划', icon: 'shield' },
]

const REASONS = [
  { title: 'Agentic 检索', body: '自主拆解问题，多轮检索政策、案例与材料要求，减少遗漏', icon: 'target' },
  { title: '政策可溯源', body: '答案绑定 GOV.UK 与内部知识库来源，关键判断都有依据', icon: 'shield' },
  { title: '证据推理', body: '识别资格条件、材料缺口与风险点，生成下一步行动建议', icon: 'clock' },
  { title: '安全知识库', body: '私有化管理用户资料与检索上下文，保护隐私与申请信息', icon: 'lock' },
]

export type IconName = 'chat' | 'file' | 'cloud' | 'submit' | 'user' | 'shield' | 'target' | 'clock' | 'lock' | 'people' | 'badge' | 'mail'

export function LineIcon({ name, className = '' }: { name: IconName; className?: string }) {
  const baseClass = `block h-5 w-5 ${className}`

  if (name === 'shield') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3 19 6v5.4c0 4.3-2.7 7.5-7 9.6-4.3-2.1-7-5.3-7-9.6V6l7-3Z" stroke="currentColor" strokeWidth="2" />
        <path d="m8.5 12 2.3 2.3 4.9-5.1" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'chat') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 6.5h14v9H9l-4 3v-12Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
        <path d="M9 11h.01M12 11h.01M15 11h.01" stroke="currentColor" strokeLinecap="round" strokeWidth="3" />
      </svg>
    )
  }

  if (name === 'file' || name === 'submit') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 3h7l4 4v14H7V3Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
        <path d="M14 3v5h5M10 12h5M10 16h4" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'cloud') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7.5 18H18a4 4 0 0 0 .6-8 6 6 0 0 0-11.4-1.7A4.8 4.8 0 0 0 7.5 18Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
        <path d="M12 15V9m0 0-3 3m3-3 3 3" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'user') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 21a7 7 0 0 1 14 0" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'target') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" stroke="currentColor" strokeWidth="2" />
        <path d="M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10ZM12 12h8" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'clock') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" stroke="currentColor" strokeWidth="2" />
        <path d="M12 7v5l3 2" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'lock') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 10V8a5 5 0 0 1 10 0v2M6 10h12v10H6V10Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'people') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2.5 20a6.5 6.5 0 0 1 13 0M17 10a3 3 0 1 0 0-6M16.5 14.5A5 5 0 0 1 21.5 20" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />
      </svg>
    )
  }

  if (name === 'badge') {
    return (
      <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3 14.4 6l3.8-.4.8 3.7 3 2.4-2 3.3.8 3.7-3.7.9-2.4 3-3.3-2-3.7.8-.9-3.7-3-2.4 2-3.3-.8-3.7 3.7-.9L12 3Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
        <path d="m8.5 12.2 2.2 2.2 4.8-5" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" />
      </svg>
    )
  }

  return (
    <svg className={baseClass} fill="none" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 6h16v12H4V6Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
      <path d="m5 7 7 6 7-6" stroke="currentColor" strokeLinejoin="round" strokeWidth="2" />
    </svg>
  )
}

export function LandingOverview() {
  return (
    <section className="lp-overview-screen relative overflow-hidden bg-white" aria-label="Agentic RAG service overview">
      <div className="lp-overview-inner relative z-[1] mx-auto w-[var(--lp-content-wide)]">
        <section className="lp-service-flow-panel" aria-labelledby="overview-title">
          <div className="lp-overview-heading text-center">
            <h2 className="lp-section-title" id="overview-title">我们的服务流程</h2>
            <p className="lp-section-subtitle">通过对话完成信息补全、政策检索、方案推理与行动计划生成</p>
          </div>

          <div className="lp-process-strip mt-14 grid grid-cols-6 gap-5 max-[1180px]:grid-cols-3 max-[760px]:mt-11 max-[640px]:grid-cols-2 max-[460px]:grid-cols-1">
            {PROCESS_ITEMS.map((item, index) => (
              <article className="lp-mini-step group relative text-center" key={item.step} style={{ '--step-delay': `${index * 90}ms` } as CSSProperties}>
                <div className="lp-mini-step-number">
                  {item.step}
                </div>
                <div className="lp-mini-step-panel">
                  <span className="lp-mini-step-icon">
                    <LineIcon name={item.icon as IconName} />
                  </span>
                  <h3>{item.title}</h3>
                  <p>{item.body}</p>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="lp-rag-benefits-panel" aria-labelledby="reasons-title">
          <div className="lp-overview-heading text-center">
            <h2 className="lp-section-title" id="reasons-title">为什么选择UK Visa Compass</h2>
          </div>
          <div className="lp-rag-benefits-grid mt-8 grid grid-cols-4 gap-5 max-[1100px]:grid-cols-2 max-[640px]:grid-cols-1">
            {REASONS.map((reason, index) => (
              <article className="lp-reason-card group" key={reason.title} style={{ '--delay': `${index * 90}ms` } as CSSProperties}>
                <span className="lp-reason-icon" aria-hidden="true">
                  <LineIcon className="h-7 w-7" name={reason.icon as IconName} />
                </span>
                <span className="lp-reason-watermark" aria-hidden="true">
                  <LineIcon className="h-24 w-24" name={reason.icon as IconName} />
                </span>
                <h3>{reason.title}</h3>
                <p>{reason.body}</p>
              </article>
            ))}
          </div>
        </section>
      </div>
    </section>
  )
}

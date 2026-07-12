import { Link } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../../../../assets'
import { LineIcon, type IconName } from './LandingOverview'

const TRUST_METRICS = [
  { value: '4.9/5', label: '客户满意度' },
  { value: '98%', label: '签证成功率' },
  { value: '50,000+', label: '成功案例' },
  { value: '10+ 年', label: '行业经验' },
  { value: 'ICCRC', label: '合规顾问网络' },
]

const FOOTER_GROUPS = [
  { title: '服务', links: ['学生签证', '工作签证', '家庭签证', '全球人才签证'] },
  { title: '资源', links: ['签证指南', '政策更新', '常见问题', '案例中心'] },
  { title: '公司', links: ['关于我们', '顾问团队', '合作伙伴', '联系我们'] },
]

export function WorkspaceCTA() {
  return (
    <section className="lp-final flex min-h-screen flex-col bg-white" aria-labelledby="trust-heading">
      <div className="relative z-[1] mx-auto grid w-[var(--lp-content-narrow)] flex-1 content-center py-10 max-[760px]:content-start max-[760px]:py-16">
        <section className="lp-trust-band-final" aria-labelledby="trust-heading">
          <h2 className="m-0 text-center text-[28px] font-black text-[#173b72]" id="trust-heading">值得信赖的专业伙伴</h2>
          <p className="mt-2 mb-7 text-center text-[14px] font-bold text-[#708097]">数千名客户的信任之选</p>
          <div className="grid grid-cols-5 max-[980px]:grid-cols-3 max-[760px]:grid-cols-2 max-[520px]:grid-cols-1">
            {TRUST_METRICS.map((metric) => (
              <article className="lp-trust-metric grid min-h-16 gap-1 border-l border-[#dce6f2] px-6 text-left first:border-l-0 max-[520px]:text-center" key={metric.value}>
                <strong className="text-[24px] font-black leading-tight text-[#173b72]">{metric.value}</strong>
                <span className="text-[13px] font-bold text-[#65758d]">{metric.label}</span>
              </article>
            ))}
          </div>
        </section>

        <section className="lp-newsletter mt-12 flex items-center gap-7 rounded-lg border border-[#d7e7fb] bg-[#eaf4ff] px-9 py-7 shadow-[0_18px_42px_rgba(18,104,255,0.12)] max-[980px]:flex-col max-[980px]:items-stretch max-[760px]:px-5">
          <span className="grid h-[52px] w-[52px] shrink-0 place-items-center rounded-full bg-[#eef5ff] text-[#1268ff]" aria-hidden="true">
            <LineIcon className="h-7 w-7" name={'mail' as IconName} />
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="m-0 text-[24px] font-black text-[#102b66]">获取最新签证政策与实用指南</h2>
            <p className="mt-2 mb-0 text-[15px] font-semibold text-[#64758d]">订阅我们的资讯，第一时间获取英国签证与移民动态</p>
          </div>
          <form className="flex min-w-[420px] gap-3 max-[980px]:min-w-0 max-[520px]:flex-col">
            <input className="min-h-11 flex-1 rounded-md border border-[#dbe6f4] bg-white px-4 text-[14px] font-semibold text-[#102b66] outline-none transition focus:border-[#1268ff] focus:shadow-[0_0_0_3px_rgba(18,104,255,0.14)]" placeholder="输入您的邮箱地址" type="email" />
            <button className="min-h-11 rounded-md bg-[#08245b] px-8 text-[15px] font-black text-white shadow-[0_12px_24px_rgba(8,36,91,0.22)] transition hover:-translate-y-0.5 hover:bg-[#1268ff]" type="button">订阅</button>
          </form>
        </section>
      </div>

      <footer className="lp-site-footer bg-[#061f4d] text-white">
        <div className="mx-auto grid w-[var(--lp-content-narrow)] grid-cols-[1.35fr_repeat(4,0.8fr)] gap-8 py-7 max-[1100px]:grid-cols-3 max-[760px]:grid-cols-2 max-[640px]:grid-cols-1">
          <div>
            <Link className="inline-flex items-center gap-3 text-white no-underline" to="/">
              <img className="h-8 w-8" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
              <span>
                <strong className="block text-[17px] font-black">UKVisaCompass</strong>
                <em className="not-italic text-[12px] font-semibold text-white/64">Agentic RAG 签证助手</em>
              </span>
            </Link>
            <p className="mt-3 max-w-[240px] text-[13px] font-semibold leading-[1.55] text-white/68">用对话完成政策检索、方案推理与行动计划。</p>
            <div className="mt-4 flex gap-2.5">
              {['in', 'f', 'x', '◎'].map((label) => (
                <span className="grid h-7 w-7 place-items-center rounded-md bg-white/10 text-[11px] font-black text-white/80 transition hover:-translate-y-0.5 hover:bg-[#1268ff]" key={label}>{label}</span>
              ))}
            </div>
          </div>

          {FOOTER_GROUPS.map((group) => (
            <nav key={group.title} aria-label={group.title}>
              <h3 className="m-0 text-[15px] font-black">{group.title}</h3>
              <ul className="mt-3 grid list-none gap-1.5 p-0">
                {group.links.map((link) => (
                  <li key={link}>
                    <Link className="text-[13px] font-semibold text-white/64 no-underline transition hover:text-white" to="/services">{link}</Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}

          <div>
            <h3 className="m-0 text-[15px] font-black">联系我们</h3>
            <ul className="mt-3 grid list-none gap-1.5 p-0 text-[13px] font-semibold leading-[1.5] text-white/70">
              <li>+44 20 1234 5678</li>
              <li>info@ukimmigrationcompass.com</li>
              <li>London, United Kingdom</li>
              <li>Mon-Fri 9:00-18:00</li>
            </ul>
          </div>
        </div>

        <div className="border-t border-white/10">
          <div className="mx-auto flex w-[var(--lp-content-narrow)] items-center justify-between gap-5 py-4 text-[12px] font-semibold text-white/56 max-[640px]:flex-col max-[640px]:items-start">
            <span>© 2026 UKVisaCompass. 保留所有权利。</span>
            <div className="flex gap-6">
              <Link className="text-white/62 no-underline hover:text-white" to="/privacy">隐私政策</Link>
              <Link className="text-white/62 no-underline hover:text-white" to="/terms">服务条款</Link>
              <Link className="text-white/62 no-underline hover:text-white" to="/sitemap">网站地图</Link>
            </div>
          </div>
        </div>
      </footer>
    </section>
  )
}

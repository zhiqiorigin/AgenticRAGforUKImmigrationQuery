import { Link } from 'react-router-dom'
import { registerAccountJourneyIllustration } from '../../../assets'

const REGISTER_BENEFITS = [
  { title: '保存申请进度', detail: '自动保存并随时继续您的签证申请流程。', icon: 'check' },
  { title: '管理材料', detail: '安全上传与管理所有申请材料，清晰有序。', icon: 'folder' },
  { title: '获取咨询记录', detail: '随时查看专业咨询与评估记录，掌握申请动态。', icon: 'chat' },
]

const iconClass = 'h-[22px] w-[22px] fill-none stroke-current stroke-[2.25] [stroke-linecap:round] [stroke-linejoin:round]'

function BenefitIcon({ icon }: { icon: string }) {
  if (icon === 'folder') {
    return (
      <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
        <path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H10l2 2h6.5A2.5 2.5 0 0 1 21 9.5v7A2.5 2.5 0 0 1 18.5 19h-13A2.5 2.5 0 0 1 3 16.5z" />
        <path d="M3 10h18" />
      </svg>
    )
  }

  if (icon === 'chat') {
    return (
      <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 18.5 6.4 15A7 7 0 1 1 9 17.2z" />
        <path d="M9 11h.01M12 11h.01M15 11h.01" />
      </svg>
    )
  }

  return (
    <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <path d="m8.5 12 2.4 2.4 4.9-5.2" />
    </svg>
  )
}

function LockIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
      <rect x="5" y="10" width="14" height="10" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3" />
    </svg>
  )
}

function EyeOffIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
      <path d="m4 4 16 16" />
      <path d="M10.6 10.7a2 2 0 0 0 2.7 2.7" />
      <path d="M8.5 6.8C5.9 8 4.1 10.2 3 12c1.8 3 4.8 5.5 9 5.5 1.4 0 2.7-.3 3.8-.8" />
      <path d="M13.8 6.7c3.2.6 5.6 2.8 7.2 5.3a12.4 12.4 0 0 1-2.1 2.6" />
    </svg>
  )
}

export function RegisterView() {
  return (
    <section
      className="box-border min-h-full bg-[#f8fbff] px-5 pb-8 pt-[72px] text-[#071653] lg:h-full lg:min-h-0 lg:overflow-hidden lg:bg-[linear-gradient(90deg,#f8fbff_0_50%,#ffffff_50%_100%)] lg:px-[clamp(28px,3vw,58px)] lg:pb-5 lg:pt-[92px]"
      aria-labelledby="register-title"
    >
      <div className="mx-auto grid min-h-[calc(100vh-112px)] w-full grid-cols-1 items-center gap-10 lg:h-full lg:min-h-0 lg:w-[85%] lg:grid-cols-2 lg:gap-0">
        <aside className="grid min-h-0 place-items-center overflow-visible">
          <div className="mx-auto grid w-full max-w-[600px] gap-6 lg:h-full lg:translate-x-6 lg:grid-rows-[auto_minmax(190px,1fr)_auto] lg:gap-2">
            <div>
              <h1 id="register-title" className="m-0 max-w-[500px] text-[clamp(30px,3.4vw,44px)] font-black leading-tight text-[#071653] lg:text-[clamp(28px,2.25vw,38px)]">
                开启您的英国签证与
                <span className="block">移民之旅</span>
              </h1>
              <p className="mt-4 max-w-[500px] text-[clamp(13px,1.15vw,16px)] font-bold leading-relaxed text-[#58698e] lg:text-[clamp(12px,0.78vw,14px)]">
                注册账户，体验专业的签证咨询与申请管理服务。
              </p>
            </div>

            <div className="grid min-h-0 place-items-center overflow-visible">
              <img
                className="mx-auto h-auto w-full max-w-[500px] scale-110 object-contain object-bottom drop-shadow-[0_24px_32px_rgba(47,124,255,0.12)] lg:h-[min(30vh,320px)] lg:w-auto lg:max-w-none lg:-translate-y-2 lg:scale-125"
                src={registerAccountJourneyIllustration}
                alt=""
                aria-hidden="true"
              />
            </div>

            <div className="grid gap-4">
              {REGISTER_BENEFITS.map((item) => (
                <div className="grid grid-cols-[42px_minmax(0,1fr)] items-center gap-4" key={item.title}>
                  <span className="grid h-10 w-10 place-items-center rounded-full bg-white text-[#0b5cff] shadow-[0_10px_26px_rgba(17,45,90,0.08)]">
                    <BenefitIcon icon={item.icon} />
                  </span>
                  <span>
                    <strong className="block text-[clamp(13px,0.9vw,15px)] font-black text-[#071653]">{item.title}</strong>
                    <small className="mt-1 block text-[clamp(11px,0.72vw,13px)] font-bold leading-relaxed text-[#5e6e91]">{item.detail}</small>
                  </span>
                </div>
              ))}
            </div>
          </div>
        </aside>

        <div className="grid min-h-0 place-items-center lg:h-full">
          <div className="grid w-full max-w-[440px] justify-items-center lg:translate-x-5">
            <form
              className="w-full rounded-2xl border border-[#c9d6ea] bg-white/95 px-[clamp(20px,2.5vw,30px)] py-[clamp(15px,1.65vh,22px)] shadow-[0_20px_54px_rgba(17,45,90,0.11)]"
              onSubmit={(event) => event.preventDefault()}
            >
              <div>
                <h2 className="m-0 text-[clamp(19px,1.25vw,24px)] font-black leading-tight text-[#071653]">创建账户 / Create account</h2>
                <p className="mb-[clamp(10px,1.1vh,14px)] mt-2 text-[clamp(12px,0.76vw,14px)] font-bold text-[#667693]">
                  请填写以下信息以创建您的 UK Visa Compass 账户。
                </p>
              </div>

              <label className="mt-[clamp(8px,0.9vh,11px)] grid gap-1.5 text-[clamp(12px,0.76vw,14px)] font-black text-[#071653]">
                <span>姓名</span>
                <span className="grid min-h-[clamp(38px,4vh,46px)] grid-cols-[24px_minmax(0,1fr)] items-center gap-3 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                  <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M20 21a8 8 0 0 0-16 0" />
                    <circle cx="12" cy="7" r="4" />
                  </svg>
                  <input className="w-full min-w-0 border-0 bg-transparent font-bold text-[#14234f] outline-none placeholder:text-[#9aa7c0]" type="text" name="name" placeholder="请输入您的姓名" autoComplete="name" />
                </span>
              </label>

              <label className="mt-[clamp(8px,0.9vh,11px)] grid gap-1.5 text-[clamp(12px,0.76vw,14px)] font-black text-[#071653]">
                <span>邮箱</span>
                <span className="grid min-h-[clamp(38px,4vh,46px)] grid-cols-[24px_minmax(0,1fr)] items-center gap-3 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                  <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M4 7.5 12 13l8-5.5" />
                    <rect x="4" y="6" width="16" height="12" rx="2" />
                  </svg>
                  <input className="w-full min-w-0 border-0 bg-transparent font-bold text-[#14234f] outline-none placeholder:text-[#9aa7c0]" type="email" name="email" placeholder="请输入常用邮箱地址" autoComplete="email" />
                </span>
              </label>

              <label className="mt-[clamp(8px,0.9vh,11px)] grid gap-1.5 text-[clamp(12px,0.76vw,14px)] font-black text-[#071653]">
                <span>密码</span>
                <span className="grid min-h-[clamp(38px,4vh,46px)] grid-cols-[24px_minmax(0,1fr)_auto] items-center gap-3 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                  <LockIcon />
                  <input className="w-full min-w-0 border-0 bg-transparent font-bold text-[#14234f] outline-none placeholder:text-[#9aa7c0]" type="password" name="password" placeholder="请设置 8-20 位密码，包含字母和数字" autoComplete="new-password" />
                  <button className="grid h-8 w-8 place-items-center rounded-lg border-0 bg-transparent text-[#7f8dad] hover:bg-[#eef5ff] hover:text-[#0b5cff]" type="button" aria-label="显示密码">
                    <EyeOffIcon />
                  </button>
                </span>
              </label>

              <label className="mt-[clamp(8px,0.9vh,11px)] grid gap-1.5 text-[clamp(12px,0.76vw,14px)] font-black text-[#071653]">
                <span>确认密码</span>
                <span className="grid min-h-[clamp(38px,4vh,46px)] grid-cols-[24px_minmax(0,1fr)_auto] items-center gap-3 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                  <LockIcon />
                  <input className="w-full min-w-0 border-0 bg-transparent font-bold text-[#14234f] outline-none placeholder:text-[#9aa7c0]" type="password" name="confirmPassword" placeholder="请再次输入密码" autoComplete="new-password" />
                  <button className="grid h-8 w-8 place-items-center rounded-lg border-0 bg-transparent text-[#7f8dad] hover:bg-[#eef5ff] hover:text-[#0b5cff]" type="button" aria-label="显示确认密码">
                    <EyeOffIcon />
                  </button>
                </span>
              </label>

              <label className="mt-[clamp(10px,1.1vh,13px)] flex items-start gap-3 text-[clamp(11px,0.66vw,13px)] font-bold leading-relaxed text-[#5f6f91]">
                <input className="mt-0.5 h-4 w-4 shrink-0 rounded border-[#cfd9eb] accent-[#0b5cff]" type="checkbox" />
                <span>
                  我已阅读并同意 <Link className="font-black text-[#0b5cff] no-underline" to="/register">《服务条款》</Link> 与 <Link className="font-black text-[#0b5cff] no-underline" to="/register">《隐私政策》</Link>
                </span>
              </label>

              <button
                className="mt-[clamp(12px,1.35vh,16px)] min-h-[clamp(40px,4.3vh,48px)] w-full rounded-[10px] border-0 bg-[#0f62fe] text-[clamp(14px,0.86vw,16px)] font-black text-white shadow-[0_18px_36px_rgba(7,87,230,0.24)]"
                type="submit"
              >
                注册
              </button>

              <p className="mb-0 mt-3 text-center text-[clamp(12px,0.72vw,14px)] font-bold text-[#5f6f91]">
                已有账户？ <Link className="font-black text-[#0b5cff] no-underline" to="/login">立即登录</Link>
              </p>
            </form>
          </div>
        </div>
      </div>
    </section>
  )
}

import { Link } from 'react-router-dom'
import { loginSecurityJourneyIllustration } from '../../../assets'

const TRUST_POINTS = [
  { title: '安全可靠', detail: '银行级数据加密' },
  { title: '专业高效', detail: 'AI 驱动的智能服务' },
  { title: '全程陪伴', detail: '从评估到获签' },
  { title: '隐私保护', detail: '严格保护您的信息' },
]

const iconClass = 'h-[22px] w-[22px] fill-none stroke-current stroke-[2.25] [stroke-linecap:round] [stroke-linejoin:round]'

function ShieldIcon() {
  return (
    <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3 19 5.7v5.8c0 4.3-2.8 7.6-7 9.5-4.2-1.9-7-5.2-7-9.5V5.7L12 3Z" />
      <path d="m9 12 2 2 4-5" />
    </svg>
  )
}

export function LoginView() {
  return (
    <section
      className="box-border min-h-full bg-[#f8fbff] px-5 pb-8 pt-[72px] text-[#071653] lg:h-full lg:min-h-0 lg:overflow-hidden lg:bg-[linear-gradient(90deg,#f3f7ff_0_50%,#ffffff_50%_100%)] lg:px-[clamp(28px,3vw,58px)] lg:pb-5 lg:pt-[98px]"
      aria-labelledby="login-title"
    >
      <div className="mx-auto grid min-h-[calc(100vh-112px)] w-full grid-cols-1 items-center gap-10 lg:h-full lg:min-h-0 lg:w-[85%] lg:grid-cols-2 lg:gap-0">
        <aside className="grid min-h-0 place-items-center overflow-visible">
          <div className="mx-auto grid w-full max-w-[640px] gap-6 lg:h-full lg:grid-rows-[auto_minmax(220px,1fr)] lg:gap-3">
            <div>
              <p className="mb-[clamp(10px,1.3vh,16px)] text-[clamp(12px,0.86vw,16px)] font-black uppercase text-[#0b5cff]">
                UK Visa Compass
              </p>
              <h1
                id="login-title"
                className="m-0 font-serif text-[clamp(38px,4.5vw,56px)] font-medium leading-[1.04] text-[#17191d] lg:text-[clamp(38px,3.3vw,52px)]"
              >
                欢迎回来
                <span className="block" >Sign in</span>
              </h1>
              <p className="mt-4 max-w-[540px] text-[clamp(15px,1.6vw,18px)] font-extrabold leading-snug text-[#58698e] lg:text-[clamp(14px,0.92vw,18px)]">
                登录您的账户，继续您的英国签证与移民之旅。
              </p>

              <div className="mx-auto mt-7 grid w-full max-w-[560px] grid-cols-2 gap-x-6 gap-y-4 sm:gap-x-8" aria-label="Platform benefits">
                {TRUST_POINTS.map((point) => (
                  <div className="grid min-w-0 grid-cols-[28px_minmax(0,1fr)] gap-3 text-[#0b5cff]" key={point.title}>
                    <ShieldIcon />
                    <span className="min-w-0">
                      <strong className="block whitespace-nowrap text-[clamp(13px,1.4vw,16px)] font-black leading-tight text-[#071653] lg:text-[clamp(13px,0.82vw,16px)]">
                        {point.title}
                      </strong>
                      <small className="mt-1.5 block text-[clamp(10px,1.1vw,12px)] font-extrabold leading-snug text-[#5e6e91] lg:text-[clamp(10px,0.68vw,12px)]">
                        {point.detail}
                      </small>
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid min-h-0 place-items-center overflow-visible">
              <img
                className="mx-auto h-auto w-full max-w-[560px] object-contain object-bottom drop-shadow-[0_24px_32px_rgba(47,124,255,0.12)] lg:h-[min(36vh,390px)] lg:w-auto lg:max-w-none lg:-translate-x-8 lg:-translate-y-4 lg:scale-105 xl:scale-110"
                src={loginSecurityJourneyIllustration}
                alt=""
                aria-hidden="true"
              />
            </div>
          </div>
        </aside>

        <div className="grid min-h-0 place-items-center lg:h-full">
          <div className="grid w-full max-w-[450px] justify-items-center gap-1.5 lg:translate-x-5">
          <form
            className="w-full rounded-2xl border border-[#c9d6ea] bg-white/95 px-[clamp(22px,3vw,32px)] py-[clamp(16px,1.8vh,24px)] shadow-[0_20px_54px_rgba(17,45,90,0.11)]"
            onSubmit={(event) => event.preventDefault()}
          >
            <div>
              <h2 className="m-0 text-[clamp(18px,1.1vw,22px)] font-black leading-tight text-[#121212]">
                欢迎回来 / Sign in
              </h2>
              <p className="mb-[clamp(11px,1.25vh,16px)] mt-2 text-[clamp(14px,0.9vw,18px)] font-extrabold text-[#667693]">
                登录您的 UK Visa Compass 账户
              </p>
            </div>

            <label className="mt-[clamp(10px,1.1vh,13px)] grid gap-2 text-[clamp(13px,0.82vw,16px)] font-black text-[#071653]">
              <span>邮箱</span>
              <span className="grid min-h-[clamp(44px,4.5vh,52px)] grid-cols-[24px_minmax(0,1fr)_auto] items-center gap-4 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 7.5 12 13l8-5.5" />
                  <rect x="4" y="6" width="16" height="12" rx="2" />
                </svg>
                <input
                  className="w-full min-w-0 border-0 bg-transparent font-extrabold text-[#14234f] outline-none placeholder:text-[#9aa7c0]"
                  type="email"
                  name="email"
                  placeholder="请输入您的邮箱地址"
                  autoComplete="email"
                />
              </span>
            </label>

            <label className="mt-[clamp(10px,1.1vh,13px)] grid gap-2 text-[clamp(13px,0.82vw,16px)] font-black text-[#071653]">
              <span>密码</span>
              <span className="grid min-h-[clamp(44px,4.5vh,52px)] grid-cols-[24px_minmax(0,1fr)_auto] items-center gap-4 rounded-[10px] border border-[#cfd9eb] bg-white px-4 text-[#7f8dad] transition focus-within:border-[#2f7cff] focus-within:shadow-[0_0_0_4px_rgba(47,124,255,0.12)]">
                <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
                  <rect x="5" y="10" width="14" height="10" rx="2" />
                  <path d="M8 10V7a4 4 0 0 1 8 0v3" />
                </svg>
                <input
                  className="w-full min-w-0 border-0 bg-transparent font-extrabold text-[#14234f] outline-none placeholder:text-[#9aa7c0]"
                  type="password"
                  name="password"
                  placeholder="请输入密码"
                  autoComplete="current-password"
                />
                <button className="grid h-8 w-8 place-items-center rounded-lg border-0 bg-transparent text-[#7f8dad] hover:bg-[#eef5ff] hover:text-[#0b5cff]" type="button" aria-label="显示密码">
                  <svg className={iconClass} viewBox="0 0 24 24" aria-hidden="true">
                    <path d="m4 4 16 16" />
                    <path d="M10.6 10.7a2 2 0 0 0 2.7 2.7" />
                    <path d="M8.5 6.8C5.9 8 4.1 10.2 3 12c1.8 3 4.8 5.5 9 5.5 1.4 0 2.7-.3 3.8-.8" />
                    <path d="M13.8 6.7c3.2.6 5.6 2.8 7.2 5.3a12.4 12.4 0 0 1-2.1 2.6" />
                  </svg>
                </button>
              </span>
            </label>

            <div className="my-[clamp(11px,1.2vh,15px)] flex items-center justify-between gap-4 text-[clamp(13px,0.82vw,16px)]">
              <label className="inline-flex items-center gap-3 font-black text-[#071653]">
                <input className="m-0 h-5 w-5 accent-[#0b5cff]" type="checkbox" defaultChecked />
                <span>记住我</span>
              </label>
              <Link className="font-black text-[#0b5cff] no-underline" to="/login">忘记密码?</Link>
            </div>

            <button
              className="min-h-[clamp(46px,4.8vh,54px)] w-full rounded-[10px] border-0 bg-[#0f62fe] text-[clamp(16px,1vw,20px)] font-black text-white shadow-[0_18px_36px_rgba(7,87,230,0.24)]"
              type="submit"
            >
              登录
            </button>

            <p className="mb-0 mt-1.5 pt-1.5 text-center text-[clamp(13px,0.82vw,16px)] font-black text-[#071653]">
              还没有账户？ <Link className="text-[#0b5cff] no-underline" to="/register">立即注册</Link>
            </p>

            <div className="my-[clamp(12px,1.6vh,20px)] grid grid-cols-[1fr_auto_1fr] items-center gap-5 text-[clamp(12px,0.74vw,14px)] font-black text-[#71809d] before:h-px before:bg-[#dfe6f2] before:content-[''] after:h-px after:bg-[#dfe6f2] after:content-['']">
              <span>或使用以下方式快速登录</span>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row sm:gap-4">
              <button className="inline-flex min-h-[clamp(38px,4vh,46px)] min-w-0 flex-1 items-center justify-center gap-2.5 rounded-[10px] border border-[#d6deed] bg-white px-3 text-[clamp(12px,0.72vw,14px)] font-black text-[#14234f]" type="button">
                <span className="text-[20px] font-black text-[#ea4335]" aria-hidden="true">G</span>
                Google 登录
              </button>
              <button className="inline-flex min-h-[clamp(38px,4vh,46px)] min-w-0 flex-1 items-center justify-center gap-2.5 rounded-[10px] border border-[#d6deed] bg-white px-3 text-[clamp(12px,0.72vw,14px)] font-black text-[#14234f]" type="button">
                <span className="text-sm text-[#050915]" aria-hidden="true">●</span>
                Apple 登录
              </button>
            </div>
          </form>
          </div>
        </div>
      </div>
    </section>
  )
}

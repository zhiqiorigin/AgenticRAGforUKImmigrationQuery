import { useState } from 'react'
import { Link } from 'react-router-dom'
import { checkBadgeIcon, documentPreparationIllustration } from '../../../assets'
import './services.css'

type ServiceTag = {
  label: string
}

type PreparationStep = {
  title: string
  description: string
  status: 'done' | 'active' | 'todo'
}

type ReviewDay = {
  weekday: string
  day: string
  month: string
}

type FaqItem = {
  question: string
  answer: string
}

type TrustItem = {
  title: string
  description: string
  icon: 'clipboard' | 'user' | 'spark' | 'lock'
}

const SERVICE_TAGS: ServiceTag[] = [
  { label: '个性化清单' },
  { label: '近期政策用词' },
  { label: '模板与示例' },
  { label: '材料审核服务' },
]

const PREPARATION_STEPS: PreparationStep[] = [
  { title: '获取个性化清单', description: '基于签证类型与个人情况定制清单', status: 'done' },
  { title: '准备材料', description: '按照清单逐项补齐证明资料', status: 'done' },
  { title: '材料审核', description: '专业顾问核对材料合规性', status: 'active' },
  { title: '递交申请', description: '确认无误后提交申请', status: 'todo' },
]

const REVIEW_DAYS: ReviewDay[] = [
  { weekday: '周一', day: '26', month: '五月' },
  { weekday: '周二', day: '27', month: '五月' },
  { weekday: '周三', day: '28', month: '五月' },
  { weekday: '周四', day: '29', month: '五月' },
  { weekday: '周五', day: '30', month: '五月' },
]

const REVIEW_TIMES = ['09:00', '10:00', '11:00', '13:00', '14:00', '15:00', '16:00', '17:00']

const FAQ_ITEMS: FaqItem[] = [
  {
    question: '材料清单会根据个人情况变化吗？',
    answer: '是的，我们会根据您的签证类型、申请背景和近期政策要求生成专属材料清单。',
  },
  {
    question: '材料审核需要多长时间？',
    answer: '标准审核通常在 1-2 个工作日内完成，复杂案例会提前说明预计时间。',
  },
  {
    question: '审核后可以修改材料吗？',
    answer: '可以。顾问会标注需要补充或调整的项目，您可以重新上传后再次确认。',
  },
  {
    question: '你们提供材料翻译服务吗？',
    answer: '我们可以协助说明翻译要求，并对翻译件格式与关键信息进行检查。',
  },
]

const TRUST_ITEMS: TrustItem[] = [
  { title: '准确无遗漏', description: '确保材料类型完整合规', icon: 'clipboard' },
  { title: '专业审核', description: '持牌顾问严格把关', icon: 'user' },
  { title: '高效省心', description: '节省时间，专注成功', icon: 'spark' },
  { title: '隐私安全', description: '数据加密，隐私保护', icon: 'lock' },
]

function ServiceIcon({ name }: { name: TrustItem['icon'] }) {
  if (name === 'clipboard') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M9 4h6l1 2h3v15H5V6h3l1-2Z" />
        <path d="M9 11h6M9 15h5" />
      </svg>
    )
  }

  if (name === 'user') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 21a7 7 0 0 1 14 0" />
      </svg>
    )
  }

  if (name === 'spark') {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3v5M12 16v5M4 12h5M15 12h5M6.4 6.4l3.5 3.5M14.1 14.1l3.5 3.5M17.6 6.4l-3.5 3.5M9.9 14.1l-3.5 3.5" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M7 10V8a5 5 0 0 1 10 0v2M6 10h12v10H6V10Z" />
      <path d="M12 14v3" />
    </svg>
  )
}

export function ServicesView() {
  const [selectedDay, setSelectedDay] = useState('28')
  const [selectedTime, setSelectedTime] = useState('11:00')

  return (
    <section className="services-page" aria-labelledby="services-title">
      <div className="services-hero">
        <div className="services-hero-copy">
          <h1 id="services-title">申请材料清单 / Document Preparation</h1>
          <p className="services-lede">定制化材料清单与准备指导，确保材料完整合规</p>
          <div className="services-tags" aria-label="服务能力">
            {SERVICE_TAGS.map((tag) => (
              <span key={tag.label}>
                <img src={checkBadgeIcon} alt="" aria-hidden="true" />
                {tag.label}
              </span>
            ))}
          </div>
        </div>
        <div className="services-hero-visual" aria-hidden="true">
          <img src={documentPreparationIllustration} alt="" />
        </div>
      </div>

      <div className="services-workbench" aria-label="申请材料准备工作台">
        <article className="services-panel services-steps-panel">
          <h2>材料准备步骤</h2>
          <ol className="services-steps">
            {PREPARATION_STEPS.map((step, index) => (
              <li className={`services-step is-${step.status}`} key={step.title}>
                <span className="services-step-marker">
                  {step.status === 'done' ? <img src={checkBadgeIcon} alt="" aria-hidden="true" /> : index + 1}
                </span>
                <span className="services-step-copy">
                  <strong>{step.title}</strong>
                  <span>{step.description}</span>
                </span>
              </li>
            ))}
          </ol>
        </article>

        <article className="services-panel services-booking-panel">
          <div className="services-panel-heading">
            <h2>预约材料审核</h2>
            <p>选择时间，由专业顾问审核您的材料</p>
          </div>

          <div className="services-day-grid" aria-label="可预约日期">
            {REVIEW_DAYS.map((day) => (
              <button
                aria-pressed={selectedDay === day.day}
                className={selectedDay === day.day ? 'is-active' : ''}
                key={day.day}
                onClick={() => setSelectedDay(day.day)}
                type="button"
              >
                <span>{day.weekday}</span>
                <strong>{day.day}</strong>
                <em>{day.month}</em>
              </button>
            ))}
          </div>

          <div className="services-time-grid" aria-label="可预约时间">
            {REVIEW_TIMES.map((time) => (
              <button
                aria-pressed={selectedTime === time}
                className={selectedTime === time ? 'is-active' : ''}
                key={time}
                onClick={() => setSelectedTime(time)}
                type="button"
              >
                {time}
              </button>
            ))}
          </div>

          <button className="services-confirm" type="button">确认预约</button>
          <p className="services-timezone">时区：伦敦时间（BST）</p>
        </article>

        <article className="services-panel services-faq-panel">
          <h2>常见问题</h2>
          <div className="services-faq-list">
            {FAQ_ITEMS.map((item, index) => (
              <details key={item.question} open={index === 0}>
                <summary>{item.question}</summary>
                <p>{item.answer}</p>
              </details>
            ))}
          </div>

          <div className="services-help-card">
            <span aria-hidden="true">
              <ServiceIcon name="user" />
            </span>
            <div>
              <strong>需要帮助？</strong>
              <p>我们的顾问随时为您解答</p>
            </div>
            <Link to="/workspace/overview">联系顾问</Link>
          </div>
        </article>
      </div>

      <div className="services-trust-strip" aria-label="服务保障">
        {TRUST_ITEMS.map((item) => (
          <article key={item.title}>
            <span className="services-trust-icon">
              <ServiceIcon name={item.icon} />
            </span>
            <div>
              <h2>{item.title}</h2>
              <p>{item.description}</p>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}

import { useTranslation } from '../../../i18n/useTranslation'

const SUGGESTIONS = [
  {
    icon: 'family',
    titleEn: 'Find the right visa route',
    titleZh: '我还不确定适合哪种签证',
    prompt: 'I am not sure which UK visa route fits my situation. What information do you need from me?',
  },
  {
    icon: 'briefcase',
    titleEn: 'Join my spouse in the UK',
    titleZh: '我想从境外加入我的配偶',
    prompt: 'I want to join my spouse from outside the UK. How much does a family visa cost?',
  },
  {
    icon: 'study',
    titleEn: 'Prepare for a Student visa',
    titleZh: '准备学生签证材料',
    prompt: 'What documents do I need for a Student visa if I already have a CAS?',
  },
]

function SuggestionIcon({ type }: { type: string }) {
  const common = {
    width: 22,
    height: 22,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.9,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true,
  }

  return (
    <span className="suggestion-icon" data-icon={type}>
      {type === 'family' ? (
        <svg {...common}>
          <path d="M8.5 11.2a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z" />
          <path d="M15.5 11.2a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z" />
          <path d="M3.8 19.5c.7-3 2.4-4.5 4.7-4.5s4 1.5 4.7 4.5" />
          <path d="M10.8 18.4c.8-2.2 2.4-3.4 4.7-3.4s3.9 1.5 4.7 4.5" />
        </svg>
      ) : null}
      {type === 'briefcase' ? (
        <svg {...common}>
          <path d="M8 8V6.8A2.8 2.8 0 0 1 10.8 4h2.4A2.8 2.8 0 0 1 16 6.8V8" />
          <path d="M4.5 8h15v10.5h-15V8Z" />
          <path d="M4.5 12.2h15" />
          <path d="M10.2 12.2v1.4h3.6v-1.4" />
        </svg>
      ) : null}
      {type === 'study' ? (
        <svg {...common}>
          <path d="m3.8 9.2 8.2-4 8.2 4-8.2 4-8.2-4Z" />
          <path d="M7 11v4.5c1.2 1.4 2.9 2.1 5 2.1s3.8-.7 5-2.1V11" />
          <path d="M20.2 9.2v5" />
        </svg>
      ) : null}
      {type === 'worker' ? (
        <svg {...common}>
          <path d="M8 9.4a4 4 0 0 1 8 0" />
          <path d="M5.5 10h13" />
          <path d="M6.5 10v3.5a5.5 5.5 0 0 0 11 0V10" />
          <path d="M8.5 20h7" />
          <path d="M10 16.8V20m4-3.2V20" />
        </svg>
      ) : null}
    </span>
  )
}

export function QuestionSuggestions({ onPick }: { onPick: (question: string) => void }) {
  const { locale } = useTranslation()

  return (
    <div className="question-rail">
      {SUGGESTIONS.map((question) => (
        <button type="button" key={question.prompt} onClick={() => onPick(question.prompt)}>
          <SuggestionIcon type={question.icon} />
          <strong>{locale === 'zh-CN' ? question.titleZh : question.titleEn}</strong>
          <em aria-hidden="true">→</em>
        </button>
      ))}
    </div>
  )
}

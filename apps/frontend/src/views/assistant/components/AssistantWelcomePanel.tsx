import { ukvisacompassLogoMark } from '../../../assets'
import { useTranslation } from '../../../i18n/useTranslation'
import { QuestionSuggestions } from './QuestionSuggestions'

export function AssistantWelcomePanel({ onPick }: { onPick: (question: string) => void }) {
  const { locale } = useTranslation()
  const isChinese = locale === 'zh-CN'

  return (
    <div className="assistant-welcome">
      <img className="assistant-welcome-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
      <span className="assistant-welcome-eyebrow">{isChinese ? '基于 GOV.UK 来源' : 'Backed by GOV.UK sources'}</span>
      <h2>{isChinese ? '先说说你的签证目标' : 'Start with your visa goal'}</h2>
      <p>{isChinese ? '我会给出政策来源；如果信息不足，会先向你提问。' : 'I will show policy sources and ask for missing facts before giving a firm answer.'}</p>
      <QuestionSuggestions onPick={onPick} />
    </div>
  )
}

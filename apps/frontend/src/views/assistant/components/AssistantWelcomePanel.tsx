import { ukvisacompassLogoMark } from '../../../assets'
import { QuestionSuggestions } from './QuestionSuggestions'

export function AssistantWelcomePanel({ onPick }: { onPick: (question: string) => void }) {
  return (
    <div className="assistant-welcome">
      <img className="assistant-welcome-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
      <h2>How can I help with your UK visa case?</h2>
      <p>我可以解答签证要求、评估资格、准备材料并提供指导，请告诉我您的目标。</p>
      <QuestionSuggestions onPick={onPick} />
    </div>
  )
}

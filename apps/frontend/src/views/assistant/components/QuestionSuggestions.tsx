import { SAMPLE_QUESTIONS } from '../../../features/visa-assistant/constants'

export function QuestionSuggestions({ onPick }: { onPick: (question: string) => void }) {
  return (
    <div className="question-rail">
      {SAMPLE_QUESTIONS.map((question) => (
        <button type="button" key={question} onClick={() => onPick(question)}>
          {question}
        </button>
      ))}
    </div>
  )
}

export function QuestionRail({
  questions,
  onPick,
}: {
  questions: string[]
  onPick: (question: string) => void
}) {
  return (
    <div className="question-rail">
      {questions.map((item) => (
        <button key={item} type="button" onClick={() => onPick(item)}>
          {item}
        </button>
      ))}
    </div>
  )
}

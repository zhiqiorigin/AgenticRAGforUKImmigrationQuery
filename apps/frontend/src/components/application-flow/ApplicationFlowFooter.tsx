type ApplicationFlowFooterProps = {
  complete: boolean
  hasNextStep: boolean
  canGoBack: boolean
  canGoForward: boolean
  statusMessage: string
  showMissingStatus: boolean
  onPrevious: () => void
  onNextAttempt: () => void
}

export function ApplicationFlowFooter({
  complete,
  hasNextStep,
  canGoBack,
  canGoForward,
  statusMessage,
  showMissingStatus,
  onPrevious,
  onNextAttempt,
}: ApplicationFlowFooterProps) {
  return (
    <footer className="guided-flow-footer">
      <button
        type="button"
        className="secondary-action"
        disabled={!canGoBack}
        onClick={onPrevious}
      >
        上一步
      </button>
      <span
        id="guided-flow-next-status"
        role="status"
        aria-live="polite"
        data-missing={showMissingStatus}
      >
        {statusMessage}
      </span>
      <button
        type="button"
        className="primary-action"
        disabled={!hasNextStep}
        aria-describedby="guided-flow-next-status"
        onClick={onNextAttempt}
      >
        {complete && canGoForward ? '下一步' : hasNextStep ? '下一步' : complete ? '流程已完成' : '最终结果'}
      </button>
    </footer>
  )
}

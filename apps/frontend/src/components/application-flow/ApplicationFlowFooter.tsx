type ApplicationFlowFooterProps = {
  complete: boolean
  hasNextStep: boolean
  canGoBack: boolean
  canGoForward: boolean
  statusMessage: string
  showMissingStatus: boolean
  isSaving: boolean
  saveFailed: boolean
  onPrevious: () => void
  onNextAttempt: () => void
}

import './ApplicationFlowFooter.css'

export function ApplicationFlowFooter({
  complete,
  hasNextStep,
  canGoBack,
  canGoForward,
  statusMessage,
  showMissingStatus,
  isSaving,
  saveFailed,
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
        data-missing={showMissingStatus || saveFailed}
      >
        {statusMessage}
      </span>
      <button
        type="button"
        className="primary-action"
        disabled={!hasNextStep || isSaving}
        aria-describedby="guided-flow-next-status"
        onClick={onNextAttempt}
      >
        {isSaving
          ? '正在保存…'
          : complete && canGoForward
            ? '下一步'
            : hasNextStep
              ? '下一步'
              : complete
                ? '流程已完成'
                : '最终结果'}
      </button>
    </footer>
  )
}

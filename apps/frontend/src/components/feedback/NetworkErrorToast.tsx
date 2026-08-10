export function NetworkErrorToast({
  message,
  isRetrying = false,
  onRetry,
  onDismiss,
}: {
  message: string
  isRetrying?: boolean
  onRetry?: () => void
  onDismiss: () => void
}) {
  return (
    <aside className="network-error-toast" role="alert" aria-live="assertive">
      <span className="network-error-toast-icon" aria-hidden="true">!</span>
      <strong className="network-error-toast-copy">{message}</strong>
      {onRetry ? (
        <button
          className="network-error-toast-retry"
          type="button"
          onClick={onRetry}
          disabled={isRetrying}
        >
          {isRetrying ? 'Retrying…' : 'Retry'}
        </button>
      ) : null}
      <button
        className="network-error-toast-dismiss"
        type="button"
        aria-label="Dismiss notification"
        onClick={onDismiss}
      >
        <svg aria-hidden="true" viewBox="0 0 16 16">
          <path d="m4 4 8 8M12 4l-8 8" />
        </svg>
      </button>
    </aside>
  )
}

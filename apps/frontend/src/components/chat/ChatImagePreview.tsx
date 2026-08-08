import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import type { ChatImageAttachment } from '../../types/api'

export function ChatImagePreview({
  attachment,
  onClose,
}: {
  attachment: ChatImageAttachment
  onClose: () => void
}) {
  const closeButtonRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    const previousActiveElement = document.activeElement
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    closeButtonRef.current?.focus()

    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', closeOnEscape)

    return () => {
      window.removeEventListener('keydown', closeOnEscape)
      document.body.style.overflow = previousOverflow
      if (previousActiveElement instanceof HTMLElement) {
        previousActiveElement.focus()
      }
    }
  }, [onClose])

  return createPortal(
    <div
      className="chat-image-preview-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        className="chat-image-preview"
        role="dialog"
        aria-modal="true"
        aria-labelledby="chat-image-preview-title"
      >
        <header>
          <strong id="chat-image-preview-title">{attachment.name}</strong>
          <button
            ref={closeButtonRef}
            type="button"
            aria-label="Close image preview"
            onClick={onClose}
          >
            <svg aria-hidden="true" viewBox="0 0 20 20">
              <path d="m5 5 10 10M15 5 5 15" />
            </svg>
          </button>
        </header>
        <div className="chat-image-preview-canvas">
          <img src={attachment.previewUrl ?? attachment.url ?? attachment.dataUrl} alt={attachment.name} />
        </div>
      </section>
    </div>,
    document.body,
  )
}

import { forwardRef, useImperativeHandle, useLayoutEffect, useRef, useState, type ClipboardEvent, type FormEvent, type KeyboardEvent } from 'react'
import { useTranslation } from '../../i18n/useTranslation'
import type { ChatImageAttachment } from '../../types/api'
import { MAX_CHAT_IMAGES, MAX_CHAT_TOTAL_IMAGE_BYTES, prepareChatImages } from '../../features/chat/imageAttachments'
import { deleteChatImage, uploadChatImage } from '../../api/endpoints/chat-images.api'

export const ChatComposer = forwardRef<HTMLTextAreaElement, {
  value: string
  attachments: ChatImageAttachment[]
  isLoading: boolean
  onChange: (value: string) => void
  onAttachmentsChange: (attachments: ChatImageAttachment[]) => void
  onSubmit: () => void
  onStop: () => void
}>(function ChatComposer({
  value,
  attachments,
  isLoading,
  onChange,
  onAttachmentsChange,
  onSubmit,
  onStop,
}, forwardedRef) {
  const { t } = useTranslation()
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [attachmentError, setAttachmentError] = useState<string | null>(null)
  const [isPreparingImages, setIsPreparingImages] = useState(false)
  const [hasWrappedContent, setHasWrappedContent] = useState(false)
  const isExpanded = Boolean(attachments.length || hasWrappedContent)

  useImperativeHandle(forwardedRef, () => textareaRef.current as HTMLTextAreaElement)

  useLayoutEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) return

    textarea.style.height = '22px'
    const contentHasWrapped = Boolean(value) && textarea.scrollHeight > 28
    setHasWrappedContent((current) => current === contentHasWrapped ? current : contentHasWrapped)
    textarea.style.height = contentHasWrapped
      ? `${Math.min(textarea.scrollHeight, 132)}px`
      : '22px'
  }, [value])

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    onSubmit()
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      onSubmit()
    }
  }

  const addFiles = async (files: File[]) => {
    if (!files.length || isLoading || isPreparingImages) return
    setAttachmentError(null)
    setIsPreparingImages(true)
    const uploaded: ChatImageAttachment[] = []
    try {
      // Step 1: Compress + resize client-side
      const prepared = await prepareChatImages(files, MAX_CHAT_IMAGES - attachments.length)

      // Step 2: Upload each compressed image to BFF
      for (const image of prepared) {
        const result = await uploadChatImage(image.blob, image.name)
        if (!result?.fileId) throw new Error('Image upload failed — server returned no fileId.')
        uploaded.push({
          fileId: result.fileId,
          url: result.url,
          previewUrl: URL.createObjectURL(image.blob),
          name: result.originalName ?? image.name,
          mediaType: result.mimeType as ChatImageAttachment['mediaType'],
          size: result.size,
          width: result.width ?? image.width,
          height: result.height ?? image.height,
        })
      }

      // Step 3: Validate total size
      if (uploaded.reduce((total, a) => total + a.size, 0) > MAX_CHAT_TOTAL_IMAGE_BYTES) {
        throw new Error('Images may use up to 8 MB per message after compression.')
      }

      onAttachmentsChange([...attachments, ...uploaded])
    } catch (error) {
      uploaded.forEach((attachment) => {
        if (attachment.previewUrl) URL.revokeObjectURL(attachment.previewUrl)
      })
      await Promise.allSettled(uploaded.map((attachment) => deleteChatImage(attachment.fileId)))
      setAttachmentError(error instanceof Error ? error.message : 'Could not attach the image.')
    } finally {
      setIsPreparingImages(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handlePaste = (event: ClipboardEvent<HTMLTextAreaElement>) => {
    const images = [...event.clipboardData.files].filter((file) => file.type.startsWith('image/'))
    if (!images.length) return
    event.preventDefault()
    void addFiles(images)
  }

  const removeAttachment = (attachment: ChatImageAttachment) => {
    onAttachmentsChange(attachments.filter((item) => item.fileId !== attachment.fileId))
    if (attachment.previewUrl) URL.revokeObjectURL(attachment.previewUrl)
    void deleteChatImage(attachment.fileId).catch(() => {
      // The image is no longer sent; a later server-side cleanup can reclaim it.
    })
  }

  return (
    <form className={`composer${isExpanded ? ' expanded' : ''}`} data-has-attachments={attachments.length > 0} onSubmit={handleSubmit}>
      {attachments.length ? (
        <div className="composer-attachments" aria-label="Images ready to send">
          {attachments.map((attachment) => (
            <figure key={attachment.fileId}>
              <img src={attachment.previewUrl ?? attachment.url} alt={attachment.name} />
              <button type="button" aria-label={`Remove ${attachment.name}`} onClick={() => removeAttachment(attachment)}>
                <span aria-hidden="true">×</span>
              </button>
            </figure>
          ))}
        </div>
      ) : null}
      <button
        className="composer-tool add-tool"
        type="button"
        disabled={isLoading || isPreparingImages || attachments.length >= MAX_CHAT_IMAGES}
        aria-label={isPreparingImages ? 'Preparing images' : 'Add images'}
        title="Add images"
        onClick={() => fileInputRef.current?.click()}
      >
        <span aria-hidden="true" />
      </button>
      <input
        ref={fileInputRef}
        className="sr-only"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        tabIndex={-1}
        onChange={(event) => void addFiles([...(event.target.files ?? [])])}
      />
      <label className="composer-input-wrap">
        <span className="sr-only">Visa question</span>
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          placeholder={t('chat.placeholder')}
          rows={1}
        />
      </label>
      <div className="composer-actions">
        {isLoading ? (
          <button className="composer-submit composer-stop" type="button" onClick={onStop} aria-label={t('chat.stop')} title={t('chat.stop')}>
            <span className="composer-stop-icon" aria-hidden="true" />
          </button>
        ) : (
          <button className="composer-submit" type="submit" disabled={(!value.trim() && !attachments.length) || isPreparingImages} aria-label={t('chat.ask')}>
            <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none">
              <path d="m4 12.6 15.6-7.2-4.4 15.2-3.1-6.1L4 12.6Z" fill="currentColor" />
              <path d="m12.2 14.4 7.1-8.7" stroke="#fff" strokeWidth="1.5" strokeLinecap="round" />
            </svg>
          </button>
        )}
      </div>
      {attachmentError ? <p className="composer-attachment-error" role="alert">{attachmentError}</p> : null}
    </form>
  )
})

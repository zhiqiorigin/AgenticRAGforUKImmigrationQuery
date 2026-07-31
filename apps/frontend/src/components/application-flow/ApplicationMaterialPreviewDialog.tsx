import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'

export type LocalMaterialPreview = {
  name: string
  type: string
  size: number
  url: string
}

type ApplicationMaterialPreviewDialogProps = {
  files: LocalMaterialPreview[]
  materialTitle: string
  onClose: () => void
}

function formatFileSize(size: number) {
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / (1024 * 1024)).toFixed(1)} MB`
}

function canPreviewAsImage(file: LocalMaterialPreview) {
  return file.type.startsWith('image/')
    || /\.(?:jpe?g|png)$/i.test(file.name)
}

function canPreviewAsPdf(file: LocalMaterialPreview) {
  return file.type === 'application/pdf' || /\.pdf$/i.test(file.name)
}

export function ApplicationMaterialPreviewDialog({
  files,
  materialTitle,
  onClose,
}: ApplicationMaterialPreviewDialogProps) {
  const [selectedIndex, setSelectedIndex] = useState(0)
  const selectedFile = files[selectedIndex] ?? files[0]

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose])

  if (!selectedFile) return null

  return createPortal(
    <div
      className="material-preview-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        className="material-preview-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="material-preview-title"
      >
        <header>
          <div>
            <span className="page-kicker">材料预览</span>
            <h2 id="material-preview-title">{materialTitle}</h2>
          </div>
          <button
            type="button"
            className="icon-close"
            aria-label="关闭材料预览"
            onClick={onClose}
            autoFocus
          >
            ×
          </button>
        </header>

        {files.length > 1 ? (
          <nav className="material-preview-file-list" aria-label="选择要预览的文件">
            {files.map((file, index) => (
              <button
                type="button"
                data-active={index === selectedIndex}
                onClick={() => setSelectedIndex(index)}
                key={`${file.name}-${index}`}
              >
                {file.name}
              </button>
            ))}
          </nav>
        ) : null}

        <div className="material-preview-meta">
          <strong>{selectedFile.name}</strong>
          <span>{formatFileSize(selectedFile.size)}</span>
        </div>

        <div className="material-preview-surface">
          {canPreviewAsImage(selectedFile) ? (
            <img src={selectedFile.url} alt={`${selectedFile.name} 文件预览`} />
          ) : canPreviewAsPdf(selectedFile) ? (
            <iframe src={selectedFile.url} title={`${selectedFile.name} PDF 预览`} />
          ) : (
            <div className="material-preview-unsupported">
              <strong>当前浏览器无法直接预览此文件</strong>
              <p>文件已经选择，你可以替换文件或等待后端下载功能接入。</p>
            </div>
          )}
        </div>
      </section>
    </div>,
    document.body,
  )
}

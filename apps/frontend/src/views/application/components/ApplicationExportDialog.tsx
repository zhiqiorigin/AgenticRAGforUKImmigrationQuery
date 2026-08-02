import { useEffect, useState } from 'react'
import {
  createApplicationExport,
  downloadApplicationExport,
  saveBlob,
} from '../../../api/endpoints/application-files.api'
import type { ApiError } from '../../../api/axiosClient'
import { buildApplicationFormExportSnapshot } from '../../../features/application/application-export'
import type { CaseWorkflow } from '../../../features/application/types'
import { getApplicationFlowTemplate } from '../applicationFlowTemplates'

type ApplicationExportDialogProps = {
  application: CaseWorkflow
  onClose: () => void
}

function exportErrorMessage(error: unknown) {
  return (error as ApiError)?.message || '申请准备文件生成失败，请稍后重试。'
}

export function ApplicationExportDialog({
  application,
  onClose,
}: ApplicationExportDialogProps) {
  const [generating, setGenerating] = useState<'pdf' | 'zip' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !generating) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [generating, onClose])

  const generate = async (format: 'pdf' | 'zip') => {
    setGenerating(format)
    setError(null)
    setSuccess(null)
    try {
      const form = buildApplicationFormExportSnapshot(
        application,
        getApplicationFlowTemplate(
          application.templateId,
          application.templateVersion,
        ),
      )
      const exportRecord = await createApplicationExport(application.id, {
        format,
        workflowVersion: application.version,
        workflow: application,
        form,
        includeManifest: false,
      })
      const blob = await downloadApplicationExport(exportRecord.downloadPath)
      saveBlob(blob, exportRecord.downloadName)
      setSuccess(
        format === 'pdf'
          ? '申请表 PDF 已经生成并开始下载。'
          : `完整准备包已经生成，共包含 ${exportRecord.fileCount} 份上传材料。`,
      )
    } catch (generateError) {
      setError(exportErrorMessage(generateError))
    } finally {
      setGenerating(null)
    }
  }

  return (
    <div
      className="drawer-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !generating) onClose()
      }}
    >
      <aside
        className="export-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="export-title"
      >
        <header>
          <div>
            <span className="page-kicker">正式版本 {application.version}</span>
            <h2 id="export-title">选择下载格式</h2>
          </div>
          <button
            type="button"
            className="icon-close"
            aria-label="关闭导出面板"
            disabled={Boolean(generating)}
            onClick={onClose}
            autoFocus
          >
            ×
          </button>
        </header>

        <div className="export-content">
          <p className="export-compact-intro">请选择需要下载的文件：</p>

          <div className="export-download-actions">
            <button
              type="button"
              className="export-download-choice"
              disabled={Boolean(generating)}
              onClick={() => void generate('pdf')}
            >
              <span>
                <strong>{generating === 'pdf' ? '正在生成 PDF…' : '下载申请表 PDF'}</strong>
                <small>按照当前表单的字段、属性和值生成</small>
              </span>
              <span aria-hidden="true">↓</span>
            </button>

            <button
              type="button"
              className="export-download-choice export-download-choice-primary"
              disabled={Boolean(generating)}
              onClick={() => void generate('zip')}
            >
              <span>
                <strong>{generating === 'zip' ? '正在生成 ZIP…' : '下载 ZIP 完整材料包'}</strong>
                <small>包括已上传的图片、PDF 原文件和申请表 PDF</small>
              </span>
              <span aria-hidden="true">↓</span>
            </button>
          </div>

          <p className="export-privacy-note">
            ZIP 可能包含个人敏感材料，请仅交给可信且获授权的人员。
          </p>

          {error ? <p className="form-error" role="alert">{error}</p> : null}
          {success ? <p className="export-success" role="status">{success}</p> : null}
        </div>
      </aside>
    </div>
  )
}

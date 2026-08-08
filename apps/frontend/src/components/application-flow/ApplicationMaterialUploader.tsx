import { useEffect, useRef, useState } from 'react'
import {
  deleteApplicationMaterialFile,
  downloadApplicationMaterialFile,
  saveBlob,
  uploadApplicationMaterialFiles,
  type ApplicationMaterialFileRecord,
} from '../../api/endpoints/application-files.api'
import type { ApiError } from '../../api/axiosClient'
import { fetchApplicationMaterialFiles, invalidateApplicationMaterialFiles } from '../../api/applicationQueries'
import {
  ApplicationMaterialPreviewDialog,
  type LocalMaterialPreview,
} from './ApplicationMaterialPreviewDialog'
import type { ApplicationFlowRendererProps, ResolvedFlowMaterial } from './types'

type ApplicationMaterialUploaderProps = ResolvedFlowMaterial & {
  caseId: string
  statusLabels: ApplicationFlowRendererProps['materialStatusLabels']
  resolveText: ApplicationFlowRendererProps['resolveText']
  onFileSelect: ApplicationFlowRendererProps['onMaterialFileSelect']
  onFilesCleared: ApplicationFlowRendererProps['onMaterialFilesCleared']
}

function formatFileSize(size: number) {
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / (1024 * 1024)).toFixed(1)} MB`
}

function fileErrorMessage(error: unknown) {
  return (error as ApiError)?.message || '材料文件操作失败，请稍后重试。'
}

export function ApplicationMaterialUploader({
  caseId,
  config,
  material,
  required,
  statusLabels,
  resolveText,
  onFileSelect,
  onFilesCleared,
}: ApplicationMaterialUploaderProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const previewUrlsRef = useRef<string[]>([])
  const [files, setFiles] = useState<ApplicationMaterialFileRecord[]>([])
  const [previewFiles, setPreviewFiles] = useState<LocalMaterialPreview[]>([])
  const [isPreviewOpen, setIsPreviewOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [busyFileId, setBusyFileId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    setIsLoading(true)
    setError(null)
    void fetchApplicationMaterialFiles(caseId, material.id)
      .then((storedFiles) => {
        setFiles(storedFiles)
        if (storedFiles.length && material.status !== 'ready') {
          onFileSelect(
            material.id,
            storedFiles.map((file) => file.originalName).join('、'),
          )
        }
      })
      .catch((requestError: unknown) => {
        if ((requestError as ApiError)?.code !== 'ERR_CANCELED') {
          setError(fileErrorMessage(requestError))
        }
      })
      .finally(() => setIsLoading(false))

    return () => controller.abort()
    // material.status is read inside the effect but only used to decide whether
    // to call onFileSelect; adding onFileSelect as a dep would re-fetch on every
    // render when the parent passes an inline function.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId, material.id, material.status])

  useEffect(() => () => {
    previewUrlsRef.current.forEach((url) => URL.revokeObjectURL(url))
  }, [])

  const replacePreviewFiles = (next: LocalMaterialPreview[]) => {
    previewUrlsRef.current.forEach((url) => URL.revokeObjectURL(url))
    previewUrlsRef.current = next.map((file) => file.url)
    setPreviewFiles(next)
  }

  const uploadFiles = async (selected: File[]) => {
    setIsUploading(true)
    setUploadProgress(0)
    setError(null)
    try {
      const uploaded = await uploadApplicationMaterialFiles(
        caseId,
        material.id,
        selected,
        setUploadProgress,
      )
      invalidateApplicationMaterialFiles(caseId, material.id)
      const nextFiles = [...uploaded, ...files]
      setFiles(nextFiles)
      onFileSelect(material.id, nextFiles.map((file) => file.originalName).join('、'))
    } catch (uploadError) {
      setError(fileErrorMessage(uploadError))
    } finally {
      setIsUploading(false)
      setUploadProgress(0)
    }
  }

  const previewFile = async (file: ApplicationMaterialFileRecord) => {
    setBusyFileId(file.id)
    setError(null)
    try {
      const blob = await downloadApplicationMaterialFile(
        caseId,
        material.id,
        file.id,
      )
      replacePreviewFiles([
        {
          name: file.originalName,
          type: file.mimeType,
          size: file.size,
          url: URL.createObjectURL(blob),
        },
      ])
      setIsPreviewOpen(true)
    } catch (previewError) {
      setError(fileErrorMessage(previewError))
    } finally {
      setBusyFileId(null)
    }
  }

  const downloadFile = async (file: ApplicationMaterialFileRecord) => {
    setBusyFileId(file.id)
    setError(null)
    try {
      const blob = await downloadApplicationMaterialFile(
        caseId,
        material.id,
        file.id,
      )
      saveBlob(blob, file.originalName)
    } catch (downloadError) {
      setError(fileErrorMessage(downloadError))
    } finally {
      setBusyFileId(null)
    }
  }

  const deleteFile = async (file: ApplicationMaterialFileRecord) => {
    setBusyFileId(file.id)
    setError(null)
    try {
      await deleteApplicationMaterialFile(caseId, material.id, file.id)
      invalidateApplicationMaterialFiles(caseId, material.id)
      const remainingFiles = files.filter((item) => item.id !== file.id)
      setFiles(remainingFiles)
      if (!remainingFiles.length) {
        onFilesCleared(material.id)
      } else {
        onFileSelect(
          material.id,
          remainingFiles.map((item) => item.originalName).join('、'),
        )
      }
    } catch (deleteError) {
      setError(fileErrorMessage(deleteError))
    } finally {
      setBusyFileId(null)
    }
  }

  return (
    <>
      <article
        className="flow-material-card"
        data-status={material.status}
        data-material-id={material.id}
      >
        <div className="flow-material-heading">
          <div>
            <span>{resolveText(material.category)} · {required ? '必须准备' : '视情况提供'}</span>
            <h4>{resolveText(material.title)}</h4>
          </div>
          <span className="flow-status-pill">{statusLabels[material.status]}</span>
        </div>
        <p>{resolveText(material.reason)}</p>
        <div className="flow-material-actions">
          <input
            ref={inputRef}
            hidden
            type="file"
            accept={config.accept.join(',')}
            multiple={config.multiple}
            onChange={(event) => {
              const input = event.currentTarget
              const selected = Array.from(input.files ?? [])
              input.value = ''
              if (selected.length) void uploadFiles(selected)
            }}
          />
          <button
            className="flow-upload-action"
            type="button"
            disabled={isUploading}
            onClick={() => inputRef.current?.click()}
          >
            {isUploading
              ? `正在上传 ${uploadProgress}%`
              : files.length
                ? '继续添加文件'
                : config.uploadLabel}
          </button>
        </div>

        {isLoading ? <p className="flow-file-loading">正在加载已上传文件…</p> : null}
        {files.length ? (
          <ul className="flow-uploaded-file-list" aria-label={`${resolveText(material.title)} 已上传文件`}>
            {files.map((file) => (
              <li key={file.id}>
                <div>
                  <strong>{file.originalName}</strong>
                  <span>
                    {formatFileSize(file.size)}
                    {' · '}
                    {file.scanStatus === 'clean' ? '安全扫描通过' : '开发环境未扫描'}
                  </span>
                </div>
                <div>
                  <button
                    type="button"
                    disabled={busyFileId === file.id}
                    onClick={() => void previewFile(file)}
                  >
                    查看
                  </button>
                  <button
                    type="button"
                    disabled={busyFileId === file.id}
                    onClick={() => void downloadFile(file)}
                  >
                    下载
                  </button>
                  <button
                    type="button"
                    className="danger-text-action"
                    disabled={busyFileId === file.id}
                    onClick={() => void deleteFile(file)}
                  >
                    删除
                  </button>
                </div>
              </li>
            ))}
          </ul>
        ) : null}

        {error ? <p className="form-error" role="alert">{error}</p> : null}
        <p className="flow-upload-notice">
          文件会安全保存到当前申请，并可在完整申请准备包中下载。上传不代表已经提交到 GOV.UK。
        </p>
      </article>

      {isPreviewOpen ? (
        <ApplicationMaterialPreviewDialog
          files={previewFiles}
          materialTitle={resolveText(material.title)}
          onClose={() => setIsPreviewOpen(false)}
        />
      ) : null}
    </>
  )
}

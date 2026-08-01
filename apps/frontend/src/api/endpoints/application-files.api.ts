import type { CaseWorkflow } from '../../features/application/types'
import type { ApplicationFormExportSnapshot } from '../../features/application/application-export'
import { axiosClient } from '../axiosClient'

export type ApplicationMaterialFileRecord = {
  id: string
  caseId: string
  materialId: string
  originalName: string
  mimeType: string
  size: number
  sha256: string
  scanStatus: 'clean' | 'unavailable'
  createdAt: string
  updatedAt: string
}

export type ApplicationExportRecord = {
  id: string
  caseId: string
  workflowVersion: number
  format: 'pdf' | 'zip'
  status: 'ready' | 'failed'
  downloadName: string
  fileCount: number
  size: number
  sha256: string
  createdAt: string
  expiresAt: string
  downloadPath: string
}

export function uploadApplicationMaterialFiles(
  caseId: string,
  materialId: string,
  files: File[],
  onProgress?: (percentage: number) => void,
) {
  const formData = new FormData()
  files.forEach((file) => formData.append('files', file))
  return axiosClient.post<
    ApplicationMaterialFileRecord[],
    ApplicationMaterialFileRecord[]
  >(`/cases/${caseId}/materials/${materialId}/files`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (event) => {
      if (!event.total) return
      onProgress?.(Math.round((event.loaded / event.total) * 100))
    },
    timeout: 120_000,
  })
}

export function listApplicationMaterialFiles(
  caseId: string,
  materialId?: string,
  signal?: AbortSignal,
) {
  const path = materialId
    ? `/cases/${caseId}/materials/${materialId}/files`
    : `/cases/${caseId}/materials/files`
  return axiosClient.get<ApplicationMaterialFileRecord[], ApplicationMaterialFileRecord[]>(
    path,
    { signal },
  )
}

export function downloadApplicationMaterialFile(
  caseId: string,
  materialId: string,
  fileId: string,
) {
  return axiosClient.get<Blob, Blob>(
    `/cases/${caseId}/materials/${materialId}/files/${fileId}`,
    { responseType: 'blob', timeout: 120_000 },
  )
}

export function deleteApplicationMaterialFile(
  caseId: string,
  materialId: string,
  fileId: string,
) {
  return axiosClient.delete<{ deleted: true; fileId: string }, { deleted: true; fileId: string }>(
    `/cases/${caseId}/materials/${materialId}/files/${fileId}`,
  )
}

export function createApplicationExport(
  caseId: string,
  input: {
    format: 'pdf' | 'zip'
    workflowVersion: number
    workflow: CaseWorkflow
    form: ApplicationFormExportSnapshot
    includeManifest?: boolean
  },
) {
  return axiosClient.post<ApplicationExportRecord, ApplicationExportRecord>(
    `/cases/${caseId}/exports`,
    input,
    { timeout: 120_000 },
  )
}

export function listApplicationExports(caseId: string, signal?: AbortSignal) {
  return axiosClient.get<ApplicationExportRecord[], ApplicationExportRecord[]>(
    `/cases/${caseId}/exports`,
    { signal },
  )
}

export function downloadApplicationExport(downloadPath: string) {
  return axiosClient.get<Blob, Blob>(downloadPath, {
    responseType: 'blob',
    timeout: 120_000,
  })
}

export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1_000)
}

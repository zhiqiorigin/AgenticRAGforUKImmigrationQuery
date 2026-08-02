import type {
  ApplicationFormDataV1,
  VisaCase,
  VisaCaseInput,
  VisaCaseListResponse,
  VisaCaseStatus,
} from '../../types/api'
import { axiosClient } from '../axiosClient'

export function createVisaCase(input: VisaCaseInput = {}) {
  return axiosClient.post<VisaCase, VisaCase>('/cases', input)
}

export function listVisaCases(
  input: { status?: VisaCaseStatus; limit?: number; offset?: number; signal?: AbortSignal } = {},
) {
  return axiosClient.get<VisaCaseListResponse, VisaCaseListResponse>('/cases', {
    params: {
      status: input.status,
      limit: input.limit,
      offset: input.offset,
    },
    signal: input.signal,
  })
}

export function getVisaCase(id: string, signal?: AbortSignal) {
  return axiosClient.get<VisaCase, VisaCase>(`/cases/${id}`, { signal })
}

export function updateVisaCase(
  id: string,
  input: VisaCaseInput & { status?: VisaCaseStatus },
) {
  return axiosClient.patch<VisaCase, VisaCase>(`/cases/${id}`, input)
}

export function getCaseFormData(id: string, signal?: AbortSignal) {
  return axiosClient.get<ApplicationFormDataV1, ApplicationFormDataV1>(
    `/cases/${id}/form-data`,
    { signal },
  )
}

export function updateCaseFormData(
  id: string,
  input: {
    baseApplicationRevision: number
    values: Record<string, string | null>
  },
) {
  return axiosClient.patch<ApplicationFormDataV1, ApplicationFormDataV1>(
    `/cases/${id}/form-data`,
    input,
  )
}

export function deleteVisaCase(id: string) {
  return axiosClient.delete<{ deleted: true; caseId: string }, { deleted: true; caseId: string }>(
    `/cases/${id}`,
  )
}

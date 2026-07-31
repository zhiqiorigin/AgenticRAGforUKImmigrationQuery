import type {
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

export function deleteVisaCase(id: string) {
  return axiosClient.delete<{ deleted: true; caseId: string }, { deleted: true; caseId: string }>(
    `/cases/${id}`,
  )
}

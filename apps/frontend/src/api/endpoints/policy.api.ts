import { axiosClient } from '../axiosClient'
import type {
  PolicyGraph,
  PolicyPage,
  PolicyPageListResponse,
  PolicyPageRelations,
  PolicySourceStatus,
} from '../../types/api'

export function listPolicyPages(
  input: { category?: string; limit?: number; offset?: number; signal?: AbortSignal } = {},
) {
  return axiosClient.get<PolicyPageListResponse, PolicyPageListResponse>('/policy/pages', {
    params: {
      category: input.category,
      limit: input.limit,
      offset: input.offset,
    },
    signal: input.signal,
  })
}

export function getPolicyPage(id: string, signal?: AbortSignal) {
  return axiosClient.get<PolicyPage, PolicyPage>(`/policy/pages/${id}`, { signal })
}

export function getPolicyPageRelations(id: string, signal?: AbortSignal) {
  return axiosClient.get<PolicyPageRelations, PolicyPageRelations>(`/policy/pages/${id}/relations`, { signal })
}

export function getPolicyGraph(signal?: AbortSignal) {
  return axiosClient.get<PolicyGraph, PolicyGraph>('/policy/graph', { signal })
}

export function getPolicyPageByUrl(url: string, signal?: AbortSignal) {
  return axiosClient.get<PolicyPage, PolicyPage>('/policy/by-url', {
    params: { url },
    signal,
  })
}

export function getPolicySourceStatus(signal?: AbortSignal) {
  return axiosClient.get<PolicySourceStatus, PolicySourceStatus>('/policy/source-status', { signal })
}

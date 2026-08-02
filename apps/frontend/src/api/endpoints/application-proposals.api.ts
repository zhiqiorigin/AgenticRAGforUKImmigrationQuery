import type {
  ApplicationProposal,
  ApplicationProposalApplyResponse,
  ApplicationProposalDecision,
} from '../../types/api'
import { axiosClient } from '../axiosClient'

export function listApplicationProposals(caseId?: string, signal?: AbortSignal) {
  return axiosClient.get<ApplicationProposal[], ApplicationProposal[]>(
    '/application-proposals',
    { params: { caseId }, signal },
  )
}

export function getApplicationProposal(id: string, signal?: AbortSignal) {
  return axiosClient.get<ApplicationProposal, ApplicationProposal>(
    `/application-proposals/${id}`,
    { signal },
  )
}

export function decideApplicationProposalChange(
  proposalId: string,
  changeId: string,
  input: {
    decision: Exclude<ApplicationProposalDecision, 'pending'>
    editedValue?: string | null
  },
) {
  return axiosClient.patch<ApplicationProposal, ApplicationProposal>(
    `/application-proposals/${proposalId}/changes/${changeId}`,
    input,
  )
}

export function rejectApplicationProposal(id: string) {
  return axiosClient.post<ApplicationProposal, ApplicationProposal>(
    `/application-proposals/${id}/reject`,
    {},
  )
}

export function applyApplicationProposal(
  id: string,
  idempotencyKey: string,
) {
  return axiosClient.post<
    ApplicationProposalApplyResponse,
    ApplicationProposalApplyResponse
  >(`/application-proposals/${id}/apply`, { idempotencyKey })
}

import { QueryClient } from '@tanstack/react-query'
import { listApplicationMaterialFiles } from './endpoints/application-files.api'
import { listApplicationProposals } from './endpoints/application-proposals.api'
import { getVisaCase, listVisaCases } from './endpoints/cases.api'
import { getConversation, getConversationMessages, listConversations } from './endpoints/conversations.api'
import { getPolicyGraph, getPolicyPage, listPolicyPages } from './endpoints/policy.api'
import type {
  ConversationListResponse,
  ConversationMessage,
  ConversationStatus,
  ConversationSummary,
  PolicyGraph,
  PolicyPage,
  PolicyPageListResponse,
  VisaCase,
  VisaCaseStatus,
} from '../types/api'

const APPLICATION_STALE_TIME_MS = 60_000

export const applicationQueryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false,
      gcTime: 10 * 60_000,
    },
  },
})

export const applicationQueryKeys = {
  caseLists: ['visa-cases', 'list'] as const,
  caseList: (input: { status?: VisaCaseStatus; limit: number; offset: number }) =>
    [...applicationQueryKeys.caseLists, input] as const,
  case: (caseId: string) => ['visa-cases', 'detail', caseId] as const,
  proposals: (caseId: string) => ['application-proposals', caseId] as const,
  materialFiles: (caseId: string) => ['application-material-files', caseId] as const,
  materialFilesByMaterial: (caseId: string, materialId: string) => ['application-material-files', caseId, materialId] as const,
  conversationLists: ['conversations', 'list'] as const,
  conversationList: (input: { status?: ConversationStatus; limit: number; offset: number }) => [...applicationQueryKeys.conversationLists, input] as const,
  conversation: (conversationId: string) => ['conversations', 'detail', conversationId] as const,
  conversationMessages: (conversationId: string) => ['conversations', 'messages', conversationId] as const,
  policyPageLists: ['policy-pages', 'list'] as const,
  policyPageList: (input: { category?: string; limit: number; offset: number }) => [...applicationQueryKeys.policyPageLists, input] as const,
  policyPage: (pageId: string) => ['policy-pages', 'detail', pageId] as const,
  policyGraph: ['policy-pages', 'graph'] as const,
}

export function fetchVisaCaseList(input: { status?: VisaCaseStatus; limit?: number; offset?: number } = {}) {
  const queryInput = { status: input.status, limit: input.limit ?? 100, offset: input.offset ?? 0 }
  return applicationQueryClient.fetchQuery({
    queryKey: applicationQueryKeys.caseList(queryInput),
    queryFn: ({ signal }) => listVisaCases({ ...queryInput, signal }),
    staleTime: APPLICATION_STALE_TIME_MS,
  })
}

export function fetchVisaCase(caseId: string) {
  return applicationQueryClient.fetchQuery({
    queryKey: applicationQueryKeys.case(caseId),
    queryFn: ({ signal }) => getVisaCase(caseId, signal),
    staleTime: APPLICATION_STALE_TIME_MS,
  })
}

export function fetchApplicationProposals(caseId: string) {
  return applicationQueryClient.fetchQuery({
    queryKey: applicationQueryKeys.proposals(caseId),
    queryFn: ({ signal }) => listApplicationProposals(caseId, signal),
    staleTime: APPLICATION_STALE_TIME_MS,
  })
}

export function fetchApplicationMaterialFiles(caseId: string, materialId?: string) {
  return applicationQueryClient.fetchQuery({
    queryKey: materialId
      ? applicationQueryKeys.materialFilesByMaterial(caseId, materialId)
      : applicationQueryKeys.materialFiles(caseId),
    queryFn: ({ signal }) => listApplicationMaterialFiles(caseId, materialId, signal),
    staleTime: APPLICATION_STALE_TIME_MS,
  })
}

export function cacheVisaCase(visaCase: VisaCase) {
  applicationQueryClient.setQueryData(applicationQueryKeys.case(visaCase.id), visaCase)
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.caseLists })
}

export function removeVisaCaseFromCache(caseId: string) {
  applicationQueryClient.removeQueries({ queryKey: applicationQueryKeys.case(caseId) })
  applicationQueryClient.removeQueries({ queryKey: applicationQueryKeys.proposals(caseId) })
  applicationQueryClient.removeQueries({ queryKey: applicationQueryKeys.materialFiles(caseId) })
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.caseLists })
}

export function invalidateApplicationProposals(caseId: string) {
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.proposals(caseId) })
}

export function invalidateApplicationMaterialFiles(caseId: string, materialId?: string) {
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.materialFiles(caseId) })
  if (materialId) void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.materialFilesByMaterial(caseId, materialId) })
}

export function fetchConversationList(input: { status?: ConversationStatus; limit?: number; offset?: number } = {}) {
  const queryInput = { status: input.status, limit: input.limit ?? 20, offset: input.offset ?? 0 }
  return applicationQueryClient.fetchQuery<ConversationListResponse>({
    queryKey: applicationQueryKeys.conversationList(queryInput),
    queryFn: ({ signal }) => listConversations({ ...queryInput, signal }),
    staleTime: 2 * 60_000,
  })
}

export function fetchConversation(conversationId: string) {
  return applicationQueryClient.fetchQuery<ConversationSummary>({
    queryKey: applicationQueryKeys.conversation(conversationId),
    queryFn: ({ signal }) => getConversation(conversationId, signal),
    staleTime: 2 * 60_000,
  })
}

export function fetchConversationMessages(conversationId: string) {
  return applicationQueryClient.fetchQuery<ConversationMessage[]>({
    queryKey: applicationQueryKeys.conversationMessages(conversationId),
    queryFn: ({ signal }) => getConversationMessages(conversationId, signal),
    staleTime: 2 * 60_000,
  })
}

export function cacheConversation(conversation: ConversationSummary) {
  applicationQueryClient.setQueryData(applicationQueryKeys.conversation(conversation.id), conversation)
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.conversationLists })
}

export function removeConversationFromCache(conversationId: string) {
  applicationQueryClient.removeQueries({ queryKey: applicationQueryKeys.conversation(conversationId) })
  applicationQueryClient.removeQueries({ queryKey: applicationQueryKeys.conversationMessages(conversationId) })
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.conversationLists })
}

export function invalidateConversationLists() {
  void applicationQueryClient.invalidateQueries({ queryKey: applicationQueryKeys.conversationLists })
}

export function fetchPolicyPageList(input: { category?: string; limit?: number; offset?: number } = {}) {
  const queryInput = { category: input.category, limit: input.limit ?? 100, offset: input.offset ?? 0 }
  return applicationQueryClient.fetchQuery<PolicyPageListResponse>({
    queryKey: applicationQueryKeys.policyPageList(queryInput),
    queryFn: ({ signal }) => listPolicyPages({ ...queryInput, signal }),
    staleTime: 5 * 60_000,
  })
}

export function fetchPolicyPage(pageId: string) {
  return applicationQueryClient.fetchQuery<PolicyPage>({
    queryKey: applicationQueryKeys.policyPage(pageId),
    queryFn: ({ signal }) => getPolicyPage(pageId, signal),
    staleTime: 5 * 60_000,
  })
}

export function fetchPolicyGraph() {
  return applicationQueryClient.fetchQuery<PolicyGraph>({
    queryKey: applicationQueryKeys.policyGraph,
    queryFn: ({ signal }) => getPolicyGraph(signal),
    staleTime: 5 * 60_000,
  })
}

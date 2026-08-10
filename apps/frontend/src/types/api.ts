export type ChatMode = 'agentic' | 'rag'

export type AgentProgressStage =
  | 'queued'
  | 'understanding_question'
  | 'retrieving_evidence'
  | 'reviewing_evidence'
  | 'generating_answer'
  | 'checking_answer'
  | 'preparing_citations'
  | 'completed'

export type PublicAgentStage =
  | 'scope_check'
  | 'understanding_question'
  | 'planning_response'
  | 'retrieving_evidence'
  | 'reviewing_evidence'
  | 'generating_answer'
  | 'checking_answer'
  | 'preparing_citations'
  | 'routing'
  | 'planning'
  | 'searching'
  | 'observing'
  | 'evaluating'
  | 'drafting'
  | 'verifying'
  | 'streaming'
  | 'completed'

export type PublicAgentTool =
  | 'route_search'
  | 'section_lookup'
  | 'fee_rule_lookup'
  | 'knowledge_base_search'
  | 'application_case_search'
  | 'application_context_read'
  | 'application_change_propose'
  | 'application_template_resolve'
  | 'success_pattern_search'
  | 'template_compare'

export type PublicActivityStatus = 'started' | 'completed' | 'failed' | 'skipped'

export type AgentRunStatus = 'running' | 'completed' | 'failed' | 'cancelled' | 'timed_out'

export type ConnectionStatus = 'idle' | 'connecting' | 'connected' | 'reconnecting' | 'done' | 'failed'

export type AgentActivity = {
  id: string
  kind: 'stage' | 'tool'
  name: PublicAgentStage | PublicAgentTool
  status: PublicActivityStatus
  label: string
  displayName?: string
  detail?: string
  firstSequence: number
  lastSequence: number
  startedAt: string
  updatedAt: string
}

export type AgentRun = {
  runId: string
  status: AgentRunStatus
  label: string
  startedAt: string
  updatedAt: string
  lastSequence: number
  activities: AgentActivity[]
  phase?: PublicAgentStage
  thinkingSteps: AgentThinkingStep[]
  retrievalStages: AgentRetrievalStage[]
  evidenceSourceCount: number
  verificationStatus: 'idle' | 'running' | 'retrying' | 'accepted'
  answerId?: string
}

export type AgentRetrievalStage = {
  stage: 'dense' | 'sparse' | 'fusion' | 'neural_rerank' | 'selection'
  status: 'completed' | 'degraded'
  candidateCount: number
}

export type AgentThinkingStep = {
  id: string
  iteration: number
  kind: 'goal' | 'action_reason' | 'evidence_gap' | 'observation' | 'next_step'
  text: string
  completed: boolean
}

type PublicAgentEventBase = {
  schemaVersion: 'agent-event.v1'
  runId: string
  sequence: number
  timestamp?: string
}

export type PublicAgentEvent =
  | (PublicAgentEventBase & { type: 'run_started'; label: string })
  | (PublicAgentEventBase & {
      type: 'activity'
      activityId: string
      kind: 'stage'
      name: PublicAgentStage
      status: PublicActivityStatus
      label: string
      displayName?: string
      detail?: string
    })
  | (PublicAgentEventBase & {
      type: 'activity'
      activityId: string
      kind: 'tool'
      name: PublicAgentTool
      status: PublicActivityStatus
      label: string
      displayName?: string
      detail?: string
    })
  | (PublicAgentEventBase & {
      type: 'answer_delta'
      delta: string
      offset?: number | null
    })
  | (PublicAgentEventBase & {
      type: 'agent.status'
      phase: PublicAgentStage
      label: string
    })
  | (PublicAgentEventBase & {
      type: 'thinking.started' | 'thinking.delta' | 'thinking.completed'
      stepId: string
      iteration: number
      summaryKind: AgentThinkingStep['kind']
      delta: string
      isFinal: boolean
    })
  | (PublicAgentEventBase & {
      type: 'retrieval.stage'
      stage: 'dense' | 'sparse' | 'fusion' | 'neural_rerank' | 'selection'
      status: 'completed' | 'degraded'
      candidateCount: number
    })
  | (PublicAgentEventBase & {
      type: 'evidence.updated'
      acceptedSourceCount: number
      remainingGapCount: number
    })
  | (PublicAgentEventBase & {
      type: 'verification.started' | 'verification.retrying' | 'verification.completed'
    })
  | (PublicAgentEventBase & {
      type: 'answer.started'
      answerId: string
      draftVersion: number
    })
  | (PublicAgentEventBase & {
      type: 'answer.completed'
      answerId: string
      answerHash: string
      characterCount: number
    })
  | (PublicAgentEventBase & {
      type: 'citations.updated'
      sourceIds: string[]
    })
  | (PublicAgentEventBase & { type: 'final'; response: QueryResponse })
  | (PublicAgentEventBase & {
      type: 'error'
      error: {
        status: 'failed' | 'cancelled' | 'timed_out'
        code: 'timeout' | 'cancelled' | 'upstream_error' | 'internal_error'
        message: string
        retryable: boolean
      }
    })

export type ChatProgress = {
  stage: AgentProgressStage
  label: string
  detail?: string
}

export type Citation = {
  id?: string
  sourceId: string
  title: string
  url: string
  policyPageId?: string
  category?: string | null
  sectionTitle?: string | null
  snippet: string
  score?: number
}

export type AgentState = {
  mode?: string
  needsClarification: boolean
  intent?: string | null
  selectedCategories: string[]
  selectedTopicSlug?: string | null
  selectedTopicName?: string | null
  selectedTopics: string[]
  selectedTool?: string | null
  matchedRuleId?: string | null
  extractedFacts: Record<string, unknown>
  missingFacts: string[]
  askedMissingFacts: string[]
  nextQuestion?: string | null
  verificationStatus?: string | null
  verificationChecks: string[]
  unsupportedClaims: string[]
  reflectionVerdict?: string | null
  evidenceSufficiency?: string | null
  nextAction?: string | null
  criticVerdict?: string | null
  evidenceGateVerdict?: string | null
  terminationReason?: string | null
  failureStage?: string | null
  retryCount: number
  revisionCount: number
  tokenUsage?: Record<string, number>
}

export type QueryResponse = {
  question: string
  answer: string
  citations: Citation[]
  retrievalCount: number
  conversationId?: string | null
  agentState: AgentState
  runId?: string
  applicationProposal?: ApplicationProposal | null
  applicationProposalUnavailable?: { code: string; message: string } | null
  selectedApplicationCaseRef?: string | null
  applicationTaskMode?: 'inspect' | 'compare_template' | 'propose_change' | 'clarify' | null
  applicationCaseSelection?: {
    type: 'case_selection_required'
    candidates: Array<{
      caseRef: string
      title: string
      route?: string | null
      stage?: string | null
      status: string
      updatedAt: string
    }>
    hasMore: boolean
  } | null
}

export type ApplicationProposalDecision = 'pending' | 'accept' | 'reject' | 'edited'
export type ApplicationProposalStatus =
  | 'pending_review'
  | 'partially_reviewed'
  | 'ready_to_apply'
  | 'accepted'
  | 'rejected'
  | 'conflicted'
  | 'stale'
  | 'expired'

export type ApplicationProposalChange = {
  id: string
  fieldId: string
  fieldLabel: string
  currentValue: string | null
  proposedValue: string | null
  editedValue: string | null
  reason: string
  severity: 'normal' | 'requires_confirmation' | 'conflict'
  decision: ApplicationProposalDecision
  citations: Array<{ title: string; url: string }>
}

export type ApplicationProposal = {
  id: string
  caseId: string
  conversationId?: string | null
  sourceMessageId: string
  runId: string
  status: ApplicationProposalStatus
  baseApplicationRevision: number
  templateId: string
  templateVersion: number
  sourceLabel: string
  expiresAt: string
  createdAt: string
  updatedAt: string
  changes: ApplicationProposalChange[]
}

export type ApplicationActionReceipt = {
  id: string
  type: 'changes_applied' | 'changes_rejected' | 'proposal_conflict' | 'proposal_stale' | 'apply_failed'
  proposalId: string
  caseId: string
  applicationTitle: string
  affectedFieldCount: number
  affectedFieldIds: string[]
  applicationRevision: number
  applicationVersion: number
  occurredAt: string
}

export type ApplicationProposalApplyResponse = {
  application: {
    applicationRevision: number
    applicationVersion: number
    formData: Record<string, string | null>
  }
  proposal: { id: string; status: 'accepted' }
  receipt: ApplicationActionReceipt
}

export type ConversationStatus = 'active' | 'archived'

export type ConversationSummary = {
  id: string
  pythonConversationId?: string | null
  userId?: string | null
  caseId?: string | null
  title: string
  mode: ChatMode
  status: ConversationStatus
  context: ConversationContext
  messageCount: number
  sortOrder: number
  createdAt: string
  updatedAt: string
  archivedAt?: string | null
}

export type ConversationMessage = {
  id: string
  conversationId: string
  role: 'user' | 'assistant' | 'system'
  text: string
  status: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  response?: QueryResponse
  error?: string
  kind: 'chat' | 'application_action'
  applicationActionReceiptId?: string
  applicationAction?: ApplicationActionReceipt
  attachments?: ChatImageAttachment[]
  createdAt: string
  updatedAt: string
}

export type ConversationListResponse = {
  items: ConversationSummary[]
  total: number
  limit: number
  offset: number
}

export type VisaCaseStatus = 'active' | 'archived'

export type VisaCase = {
  id: string
  userId: string
  title: string
  status: VisaCaseStatus
  route?: string
  nationality?: string
  location?: string
  stage?: string
  dependants?: number
  knownFacts: Record<string, unknown>
  missingFacts: string[]
  workflow?: Record<string, unknown>
  workflowVersion?: number
  applicationRevision: number
  applicationVersion: number
  createdAt: string
  updatedAt: string
  archivedAt?: string | null
}

export type VisaCaseInput = {
  title?: string
  route?: string
  nationality?: string
  location?: string
  stage?: string
  dependants?: number
  knownFacts?: Record<string, unknown>
  workflow?: Record<string, unknown>
}

export type ApplicationFormDataV1 = {
  schemaVersion: 1
  templateId: string
  templateVersion: number
  applicationRevision: number
  applicationVersion: number
  values: Record<string, string | null>
}

export type VisaCaseListResponse = {
  items: VisaCase[]
  total: number
  limit: number
  offset: number
}

export type PolicyPage = {
  id: string
  title: string
  url: string
  category?: string | null
  subcategory?: string | null
  pageType?: string | null
  content?: string
  contentHash?: string
  createdAt?: string
  lastCrawledAt?: string
  lastUpdatedAt?: string
}

export type PolicyPageListResponse = {
  items: PolicyPage[]
  total: number
  limit: number
  offset: number
}

export type PolicyPageRelations = {
  pageId: string
  parent: PolicyPage | null
  children: PolicyPage[]
  related: PolicyPage[]
}

export type PolicyGraph = {
  corpus: {
    knowledgeBaseId?: string | null
    versionLabel?: string | null
    totalDocuments: number
  }
  nodes: Array<{
    id: string
    label: string
    type: 'category' | 'page'
    parentId?: string | null
    category?: string | null
    url?: string
    childCount: number
    depth: number
  }>
  edges: Array<{
    id: string
    source: string
    target: string
    relationshipType: 'contains' | 'related'
  }>
}

export type PolicySourceStatus = {
  source: 'govuk'
  status: 'available' | 'empty' | 'unavailable'
  pageCount: number
  activeKnowledgeBaseId?: string | null
  versionLabel?: string | null
  sourceBaseUrl?: string | null
  lastCheckedAt: string
  note: string
}

export type HealthStatus = 'ok' | 'degraded' | 'unavailable'

export type BffHealth = {
  status: 'ok'
  service: string
  uptimeSeconds: number
  timestamp: string
}

export type PythonHealth = {
  status: HealthStatus
  service: 'python'
  reachable: boolean
  latencyMs: number
  timestamp: string
  upstream?: unknown
  error?: {
    code: string
    message: string
  }
}

export type MonitoringSnapshot = {
  service: string
  startedAt?: string
  uptimeSeconds?: number
  totalRequests: number
  totalErrors: number
  errorRate: number
  routes: Array<{
    method: string
    path: string
    count: number
    errorCount: number
    avgDurationMs: number
    maxDurationMs: number
    lastStatusCode?: number | null
    lastSeenAt?: string | null
    errorRate: number
  }>
  chat?: Array<{
    status: string
    count: number
    lastSeenAt: string | null
  }>
  upstream?: Array<{
    service: string
    operation: string
    count: number
    errorCount: number
    timeoutCount: number
    cancelledCount: number
    avgDurationMs: number
    maxDurationMs: number
    lastStatusCode: number | null
    lastSeenAt: string | null
    errorRate: number
  }>
  recentRequests?: Array<{
    method: string
    path: string
    statusCode: number
    durationMs: number
    ok: boolean
    timestamp: string
  }>
  note?: string
}

export type MetricsSnapshot = MonitoringSnapshot

export type ChatImageAttachment = {
  id?: string
  fileId: string
  url: string
  name: string
  mediaType: 'image/jpeg' | 'image/png' | 'image/webp'
  size: number
  width?: number
  height?: number
  dataUrl?: string
  /** Ephemeral local preview used only before the message is sent. */
  previewUrl?: string
}

export type Message = {
  id: string
  role: 'user' | 'assistant' | 'system'
  text: string
  createdAt?: string
  response?: QueryResponse
  status?: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  progress?: ChatProgress
  agentRun?: AgentRun
  error?: string
  applicationAction?: ApplicationActionReceipt
  attachments?: ChatImageAttachment[]
}

export type ConversationContext = {
  category?: string
  priorIntent?: string
  knownFacts: Record<string, unknown>
  missingFacts?: string[]
  conversationId?: string
}

export type WorkspaceView = 'overview' | 'assistant' | 'materials' | 'policy' | 'review' | 'operations'

export type Locale = 'en' | 'zh-CN'

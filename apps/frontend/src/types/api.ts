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
  contentHash?: string
  createdAt?: string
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
  nodes: Array<{
    id: string
    label: string
    type: 'category' | 'page'
    category?: string | null
    url?: string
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

export type Message = {
  id: string
  role: 'user' | 'assistant'
  text: string
  response?: QueryResponse
  status?: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  progress?: ChatProgress
  error?: string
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

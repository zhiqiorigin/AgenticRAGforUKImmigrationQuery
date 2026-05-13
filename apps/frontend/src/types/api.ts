export type ChatMode = 'agentic' | 'rag'

export type Citation = {
  source_id: string
  title: string
  url: string
  category?: string | null
  section_title?: string | null
  snippet: string
  score: number
}

export type AgentState = {
  mode: string
  needs_clarification: boolean
  intent?: string | null
  selected_categories: string[]
  selected_namespace?: string | null
  selected_tool?: string | null
  matched_rule_id?: string | null
  extracted_facts: Record<string, unknown>
  missing_facts: string[]
  next_question?: string | null
  verification_status?: string | null
  verification_checks: string[]
  unsupported_claims: string[]
}

export type QueryResponse = {
  question: string
  answer: string
  citations: Citation[]
  retrieval_count: number
  agent_state: AgentState
}

export type MetricsSnapshot = {
  service: string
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
    errorRate: number
  }>
}

export type Message = {
  id: string
  role: 'user' | 'assistant'
  text: string
  response?: QueryResponse
  status?: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  error?: string
}

export type ConversationContext = {
  category?: string
  prior_intent?: string
  known_facts: Record<string, unknown>
}

export type WorkspaceView = 'overview' | 'assistant' | 'materials' | 'policy' | 'review' | 'operations'

export type Locale = 'en' | 'zh-CN'

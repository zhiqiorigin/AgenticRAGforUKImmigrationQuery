export type ApplicationStage = 'exploring' | 'preparing' | 'needs_review' | 'ready' | 'submitted'

export type WorkflowField = {
  id: string
  section: string
  label: string
  type: 'text' | 'date' | 'country' | 'boolean' | 'textarea'
  value: string
  required: boolean
  status: 'confirmed' | 'missing' | 'uncertain' | 'conflict'
  help?: string
  source: 'template' | 'user' | 'conversation'
  updatedAt: string
}

export type WorkflowStepStatus = 'not_started' | 'in_progress' | 'blocked' | 'completed' | 'not_applicable'

export type WorkflowStep = {
  id: string
  title: string
  description: string
  phase: string
  status: WorkflowStepStatus
  targetDate?: string
  blockedReason?: string
  materialIds: string[]
  source: 'template' | 'user' | 'ai'
  note?: string
}

export type WorkflowMaterialStatus = 'not_started' | 'in_progress' | 'needs_review' | 'ready' | 'not_applicable'

export type WorkflowMaterial = {
  id: string
  title: string
  category: string
  requirement: 'required' | 'conditional'
  reason: string
  status: WorkflowMaterialStatus
  stepIds: string[]
  note: string
  source: 'template' | 'user' | 'ai'
  citations: Array<{ title: string; url: string }>
  updatedAt: string
}

export type WorkflowChangeDecision = 'pending' | 'accept' | 'reject' | 'edited'

export type WorkflowChange = {
  id: string
  targetType: 'field' | 'step' | 'material'
  targetId?: string
  operation: 'add' | 'update' | 'remove' | 'reorder'
  severity: 'normal' | 'requires_confirmation' | 'conflict'
  title: string
  currentValue?: string
  proposedValue?: string
  editedValue?: string
  reason: string
  impact?: string
  decision: WorkflowChangeDecision
  citations: Array<{ title: string; url: string }>
}

export type WorkflowProposal = {
  id: string
  baseWorkflowVersion: number
  sourceConversationId?: string
  sourceMessageId?: string
  sourceLabel: string
  status: 'pending_review' | 'partially_reviewed' | 'accepted' | 'rejected' | 'stale'
  changes: WorkflowChange[]
  createdAt: string
}

export type WorkflowVersion = {
  version: number
  summary: string
  source: 'created' | 'user_edit' | 'ai_proposal' | 'restore'
  createdAt: string
}

export type ApplicationActivity = {
  id: string
  label: string
  detail: string
  createdAt: string
}

export type CaseWorkflow = {
  id: string
  title: string
  route: string
  routeSlug: string
  goal: string
  stage: ApplicationStage
  version: number
  templateId: string
  templateVersion: number
  fields: WorkflowField[]
  steps: WorkflowStep[]
  materials: WorkflowMaterial[]
  proposals: WorkflowProposal[]
  versions: WorkflowVersion[]
  activities: ApplicationActivity[]
  updatedAt: string
}

export type CreateApplicationInput = {
  route: 'student' | 'skilled-worker' | 'family' | 'visitor' | 'unknown'
  location: 'inside' | 'outside' | 'unknown'
  goal: string
}

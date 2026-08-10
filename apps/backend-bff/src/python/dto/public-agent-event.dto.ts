import { PythonAgenticResponse } from './python-agentic-response.dto';

export const PUBLIC_AGENT_EVENT_SCHEMA_VERSION = 'agent-event.v1' as const;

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
  | 'completed';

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
  | 'template_compare';

export type PublicActivityStatus =
  | 'started'
  | 'completed'
  | 'failed'
  | 'skipped';

interface PublicAgentEventBase {
  schemaVersion: typeof PUBLIC_AGENT_EVENT_SCHEMA_VERSION;
  runId: string;
  sequence: number;
  timestamp: string;
}

export interface PublicRunStartedEvent extends PublicAgentEventBase {
  type: 'run_started';
  label: string;
}

export interface PublicStageActivityEvent extends PublicAgentEventBase {
  type: 'activity';
  activityId: string;
  kind: 'stage';
  name: PublicAgentStage;
  status: PublicActivityStatus;
  label: string;
  displayName?: string;
  detail?: string | null;
}

export interface PublicToolActivityEvent extends PublicAgentEventBase {
  type: 'activity';
  activityId: string;
  kind: 'tool';
  name: PublicAgentTool;
  status: PublicActivityStatus;
  label: string;
  displayName?: string;
  detail?: string | null;
}

export type PublicActivityEvent =
  | PublicStageActivityEvent
  | PublicToolActivityEvent;

export interface PublicAnswerDeltaEvent extends PublicAgentEventBase {
  type: 'answer_delta';
  delta: string;
  offset?: number | null;
}

export interface PublicStatusEvent extends PublicAgentEventBase {
  type: 'agent.status';
  phase: PublicAgentStage;
  label: string;
}

export interface PublicThinkingEvent extends PublicAgentEventBase {
  type: 'thinking.started' | 'thinking.delta' | 'thinking.completed';
  stepId: string;
  iteration: number;
  summaryKind:
    | 'goal'
    | 'action_reason'
    | 'evidence_gap'
    | 'observation'
    | 'next_step';
  delta: string;
  isFinal: boolean;
}

export interface PublicRetrievalStageEvent extends PublicAgentEventBase {
  type: 'retrieval.stage';
  stage: 'dense' | 'sparse' | 'fusion' | 'neural_rerank' | 'selection';
  status: 'completed' | 'degraded';
  candidateCount: number;
}

export interface PublicEvidenceUpdatedEvent extends PublicAgentEventBase {
  type: 'evidence.updated';
  acceptedSourceCount: number;
  remainingGapCount: number;
}

export interface PublicVerificationEvent extends PublicAgentEventBase {
  type:
    | 'verification.started'
    | 'verification.retrying'
    | 'verification.completed';
}

export interface PublicAnswerStartedEvent extends PublicAgentEventBase {
  type: 'answer.started';
  answerId: string;
  draftVersion: number;
}

export interface PublicAnswerCompletedEvent extends PublicAgentEventBase {
  type: 'answer.completed';
  answerId: string;
  answerHash: string;
  characterCount: number;
}

export interface PublicCitationsUpdatedEvent extends PublicAgentEventBase {
  type: 'citations.updated';
  sourceIds: string[];
}

export interface PublicFinalEvent<TResponse = PythonAgenticResponse>
  extends PublicAgentEventBase {
  type: 'final';
  response: TResponse;
}

export interface PublicErrorEvent extends PublicAgentEventBase {
  type: 'error';
  error: {
    status: 'failed' | 'cancelled' | 'timed_out';
    code: 'timeout' | 'cancelled' | 'upstream_error' | 'internal_error';
    message: string;
    retryable: boolean;
  };
}

export type PublicAgentEvent<TResponse = PythonAgenticResponse> =
  | PublicRunStartedEvent
  | PublicActivityEvent
  | PublicStatusEvent
  | PublicThinkingEvent
  | PublicRetrievalStageEvent
  | PublicEvidenceUpdatedEvent
  | PublicVerificationEvent
  | PublicAnswerStartedEvent
  | PublicAnswerDeltaEvent
  | PublicCitationsUpdatedEvent
  | PublicAnswerCompletedEvent
  | PublicFinalEvent<TResponse>
  | PublicErrorEvent;

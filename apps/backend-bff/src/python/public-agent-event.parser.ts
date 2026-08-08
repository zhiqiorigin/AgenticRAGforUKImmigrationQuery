import {
  PUBLIC_AGENT_EVENT_SCHEMA_VERSION,
  PublicActivityStatus,
  PublicAgentEvent,
  PublicAgentStage,
  PublicAgentTool,
} from './dto/public-agent-event.dto';

const STAGES = new Set<PublicAgentStage>([
  'scope_check',
  'understanding_question',
  'planning_response',
  'retrieving_evidence',
  'reviewing_evidence',
  'generating_answer',
  'checking_answer',
  'preparing_citations',
  'routing',
  'planning',
  'searching',
  'observing',
  'evaluating',
  'drafting',
  'verifying',
  'streaming',
  'completed',
]);
const TOOLS = new Set<PublicAgentTool>([
  'route_search',
  'section_lookup',
  'fee_rule_lookup',
  'knowledge_base_search',
  'application_case_search',
  'application_context_read',
  'application_change_propose',
]);
const ACTIVITY_STATUSES = new Set<PublicActivityStatus>([
  'started',
  'completed',
  'failed',
  'skipped',
]);
const ERROR_STATUSES = new Set(['failed', 'cancelled', 'timed_out']);
const ERROR_CODES = new Set([
  'timeout',
  'cancelled',
  'upstream_error',
  'internal_error',
]);
const BASE_KEYS = new Set([
  'schemaVersion',
  'runId',
  'sequence',
  'timestamp',
  'type',
]);
const KEYS_BY_TYPE = {
  run_started: new Set([...BASE_KEYS, 'label']),
  activity: new Set([
    ...BASE_KEYS,
    'activityId',
    'kind',
    'name',
    'status',
    'label',
    'displayName',
    'detail',
  ]),
  answer_delta: new Set([...BASE_KEYS, 'delta', 'answerId', 'offset']),
  'agent.status': new Set([...BASE_KEYS, 'phase', 'label']),
  thinking: new Set([
    ...BASE_KEYS,
    'stepId',
    'iteration',
    'summaryKind',
    'delta',
    'isFinal',
  ]),
  'retrieval.stage': new Set([
    ...BASE_KEYS,
    'stage',
    'status',
    'candidateCount',
  ]),
  'evidence.updated': new Set([
    ...BASE_KEYS,
    'acceptedSourceCount',
    'remainingGapCount',
  ]),
  verification: new Set([...BASE_KEYS]),
  'answer.started': new Set([...BASE_KEYS, 'answerId', 'draftVersion']),
  'answer.completed': new Set([
    ...BASE_KEYS,
    'answerId',
    'answerHash',
    'characterCount',
  ]),
  'citations.updated': new Set([...BASE_KEYS, 'sourceIds']),
  final: new Set([...BASE_KEYS, 'response']),
  error: new Set([...BASE_KEYS, 'error']),
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

function hasExactKeys(
  value: Record<string, unknown>,
  allowed: Set<string>,
): boolean {
  return Object.keys(value).every((key) => allowed.has(key));
}

function hasValidBase(value: Record<string, unknown>): boolean {
  return (
    value.schemaVersion === PUBLIC_AGENT_EVENT_SCHEMA_VERSION &&
    typeof value.runId === 'string' &&
    value.runId.length > 0 &&
    typeof value.sequence === 'number' &&
    Number.isInteger(value.sequence) &&
    value.sequence >= 0 &&
    typeof value.timestamp === 'string' &&
    !Number.isNaN(Date.parse(value.timestamp))
  );
}

export function parsePublicAgentEvent(value: unknown): PublicAgentEvent {
  if (!isRecord(value) || !hasValidBase(value)) {
    throw new Error('Invalid public Agent event base fields');
  }

  switch (value.type) {
    case 'run_started':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.run_started) ||
        typeof value.label !== 'string' ||
        !value.label
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'activity': {
      const isStage =
        value.kind === 'stage' &&
        typeof value.name === 'string' &&
        STAGES.has(value.name as PublicAgentStage);
      const isTool =
        value.kind === 'tool' &&
        typeof value.name === 'string' &&
        TOOLS.has(value.name as PublicAgentTool);
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.activity) ||
        typeof value.activityId !== 'string' ||
        !value.activityId ||
        (!isStage && !isTool) ||
        typeof value.status !== 'string' ||
        !ACTIVITY_STATUSES.has(value.status as PublicActivityStatus) ||
        typeof value.label !== 'string' ||
        !value.label ||
        (value.displayName !== undefined &&
          typeof value.displayName !== 'string') ||
        (value.detail !== undefined &&
          value.detail !== null &&
          typeof value.detail !== 'string')
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    }
    case 'answer_delta':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.answer_delta) ||
        typeof value.delta !== 'string' ||
        (value.answerId !== undefined &&
          value.answerId !== null &&
          typeof value.answerId !== 'string') ||
        (value.offset !== undefined &&
          value.offset !== null &&
          typeof value.offset !== 'number')
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'citations.updated':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['citations.updated']) ||
        !Array.isArray(value.sourceIds) ||
        !value.sourceIds.every((item) => typeof item === 'string')
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'agent.status':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['agent.status']) ||
        typeof value.phase !== 'string' ||
        !STAGES.has(value.phase as PublicAgentStage) ||
        typeof value.label !== 'string' ||
        !value.label
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'thinking.started':
    case 'thinking.delta':
    case 'thinking.completed':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.thinking) ||
        typeof value.stepId !== 'string' ||
        !value.stepId ||
        typeof value.iteration !== 'number' ||
        !Number.isInteger(value.iteration) ||
        value.iteration < 1 ||
        typeof value.summaryKind !== 'string' ||
        ![
          'goal',
          'action_reason',
          'evidence_gap',
          'observation',
          'next_step',
        ].includes(value.summaryKind) ||
        typeof value.delta !== 'string' ||
        typeof value.isFinal !== 'boolean'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'retrieval.stage':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['retrieval.stage']) ||
        typeof value.stage !== 'string' ||
        !['dense', 'sparse', 'fusion', 'neural_rerank', 'selection'].includes(
          value.stage,
        ) ||
        !['completed', 'degraded'].includes(String(value.status)) ||
        typeof value.candidateCount !== 'number'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'evidence.updated':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['evidence.updated']) ||
        typeof value.acceptedSourceCount !== 'number' ||
        typeof value.remainingGapCount !== 'number'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'verification.started':
    case 'verification.retrying':
    case 'verification.completed':
      if (!hasExactKeys(value, KEYS_BY_TYPE.verification)) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'answer.started':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['answer.started']) ||
        typeof value.answerId !== 'string' ||
        !value.answerId ||
        typeof value.draftVersion !== 'number'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'answer.completed':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE['answer.completed']) ||
        typeof value.answerId !== 'string' ||
        !value.answerId ||
        typeof value.answerHash !== 'string' ||
        value.answerHash.length !== 64 ||
        typeof value.characterCount !== 'number'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'final':
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.final) ||
        !isRecord(value.response)
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    case 'error': {
      if (
        !hasExactKeys(value, KEYS_BY_TYPE.error) ||
        !isRecord(value.error) ||
        !hasExactKeys(
          value.error,
          new Set(['status', 'code', 'message', 'retryable']),
        ) ||
        typeof value.error.status !== 'string' ||
        !ERROR_STATUSES.has(value.error.status) ||
        typeof value.error.code !== 'string' ||
        !ERROR_CODES.has(value.error.code) ||
        typeof value.error.message !== 'string' ||
        !value.error.message ||
        typeof value.error.retryable !== 'boolean'
      ) {
        break;
      }
      return value as unknown as PublicAgentEvent;
    }
  }

  throw new Error('Invalid public Agent event payload');
}

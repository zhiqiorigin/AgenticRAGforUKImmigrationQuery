export const TELEMETRY_SCHEMA_VERSION = 'telemetry.v1' as const;
export const AGENT_RUN_SCHEMA_VERSION = 'agent-run.v1' as const;

export const PRODUCT_EVENT_NAMES = [
  // Accepted during the client migration; new frontend code no longer emits it.
  'api.request.completed',
  'api.request.slow',
  'api.request.failed',
  'sse.started',
  'sse.completed',
  'sse.failed',
  'sse.cancelled',
  'chat.message.sent',
  'conversation.created',
  'conversation.selected',
  'application.saved',
  'application.step.completed',
  'application.proposal.reviewed',
  'attachment.added',
  'citation.opened',
  'route.error',
  'web_vital',
  'sse.performance',
  'navigation.changed',
] as const;

export type ProductEventName = (typeof PRODUCT_EVENT_NAMES)[number];

export const AGENT_TERMINAL_STATUSES = [
  'completed',
  'failed',
  'cancelled',
  'client_disconnect',
  'timeout',
  'upstream_error',
] as const;

export type AgentTerminalStatus = (typeof AGENT_TERMINAL_STATUSES)[number];

export const OBSERVABILITY_ERROR_CODES = [
  'validation',
  'unauthorized',
  'forbidden',
  'not_found',
  'timeout',
  'cancelled',
  'client_disconnect',
  'upstream_error',
  'tool_failure',
  'retrieval_failure',
  'model_failure',
  'internal_error',
] as const;

export const SAFE_EVENT_DIMENSIONS = new Set([
  'route',
  'operation',
  'method',
  'status',
  'statusCode',
  'errorType',
  'mode',
  'source',
  'proposalAction',
  'metricName',
  'rating',
  'durationMs',
  'score',
  'quality',
  'unit',
  'retryCount',
  'attachmentCount',
  'citationCount',
  'phase',
  'navigationType',
  'firstByteMs',
]);

const FORBIDDEN_KEY =
  /(question|answer|prompt|instruction|form|value|file|filename|attachmentname|image|snippet|content|reasoning|thought|token|secret|password)/i;

export function sanitizeTelemetryDimensions(
  dimensions: Record<string, unknown> | undefined,
): Record<string, string | number | boolean> {
  if (!dimensions) return {};
  const safe: Record<string, string | number | boolean> = {};
  for (const [key, value] of Object.entries(dimensions)) {
    if (!SAFE_EVENT_DIMENSIONS.has(key) || FORBIDDEN_KEY.test(key)) continue;
    if (typeof value === 'string') safe[key] = value.slice(0, 120);
    if (typeof value === 'number' && Number.isFinite(value)) safe[key] = value;
    if (typeof value === 'boolean') safe[key] = value;
  }
  return safe;
}

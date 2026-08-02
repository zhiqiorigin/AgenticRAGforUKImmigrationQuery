# Round 2 Implementation Plan

## Architecture

```text
Frontend telemetry ----> BFF ingestion ----------> PostgreSQL product events
Frontend product APIs -> BFF HTTP/SSE -----------> PostgreSQL run/usage ledger
                              |                         ^
                              v                         |
                         Python Agent -- usage summary--+

BFF OTLP ------------\
                      > OpenTelemetry Collector -> Prometheus / Tempo / Grafana
Python OTLP ---------/
```

## Gate A: Contracts, Correlation, and Privacy

Likely files:

- `apps/backend-bff/src/common/interceptors/index.ts`
- `apps/backend-bff/src/python/python-backend.client.ts`
- `apps/backend-python/app/main.py`
- new shared BFF/Python observability DTOs

Work:

- Define versioned telemetry event, Agent run, model-call usage, and error
  taxonomy contracts.
- Create one request ID at the BFF boundary and propagate `traceparent`,
  `tracestate`, request ID, and run ID.
- Replace body/response logging with structured allow-listed fields.
- Define a single redaction policy and forbidden-content tests.

Outcome:

- One correlation chain and no sensitive body logging.

## Workstream B: Python Agent and Model Instrumentation

Likely files:

- `apps/backend-python/app/core/model_providers/protocols.py`
- `apps/backend-python/app/core/model_providers/adapters/*`
- `apps/backend-python/app/core/agent_core/*`
- `apps/backend-python/app/core/agent_core/runtime/`
- `apps/backend-python/app/schemas/chat.py`
- `apps/backend-python/app/schemas/agent_events.py`

Work:

- Add an instrumented provider boundary that normalizes usage and timing.
- Preserve usage from final streaming chunks.
- Record route, Agent step, Tool, retrieval, model call, retry, and terminal
  status spans.
- Emit a private run-usage summary on success and failure.
- Observe existing run limits and termination reasons without changing Agent
  budgets or execution behavior.
- Keep internal telemetry separate from public thinking/activity events.

Outcome:

- Accurate per-call and per-run usage across all Agent workflows.

## Workstream C: BFF Persistence and Query Contracts

Likely files:

- `apps/backend-bff/src/monitoring/`
- `apps/backend-bff/src/chat/`
- `apps/backend-bff/src/python/dto/`
- `apps/backend-bff/src/database/migrations/`
- new monitoring entities/repositories

Work:

- Add `agent_runs`, `llm_usage_records`, `product_events`, and durable
  `audit_logs`.
- Upsert model usage by `runId + callId`.
- Calculate cost with a versioned price catalog and decimal-safe values.
- Persist failed/cancelled/timed-out/disconnected runs.
- Add bounded telemetry ingestion and read-only operations query APIs.
- Strip private observability fields from public Chat/SSE responses.
- Add retention/aggregation jobs.

Proposed APIs:

```text
POST /telemetry/events
GET  /operations/overview
GET  /operations/timeseries
GET  /operations/agent-runs
GET  /operations/agent-runs/:runId
GET  /operations/token-usage
GET  /operations/product-funnel
GET  /operations/errors
```

Outcome:

- Durable, queryable, privacy-safe monitoring data behind BFF.

## Workstream D: Frontend Telemetry

Likely files:

- new `apps/frontend/src/features/telemetry/`
- `apps/frontend/src/api/axiosClient.ts`
- `apps/frontend/src/api/client.ts`
- `apps/frontend/src/api/sse/chatStreamClient.ts`
- `apps/frontend/src/store/useChatStore.ts`
- `apps/frontend/src/store/useApplicationStore.ts`
- `apps/frontend/src/routes/ErrorBoundary.tsx`

Work:

- Define a typed event catalog and route normalizer.
- Implement a bounded batch queue with retry/backoff and unload flushing.
- Instrument Axios, legacy Fetch, SSE lifecycle, ErrorBoundary, and Web Vitals.
- Emit explicit Chat, Conversation, Application, proposal, attachment, and
  citation events at action boundaries.
- Prevent telemetry recursion and never show telemetry failures to product users.

Outcome:

- Reliable client behavior and experience telemetry without content capture.

## Workstream E: Frontend Monitoring Centre

Likely files:

- new `apps/frontend/src/views/operations/`
- `apps/frontend/src/routes/router.tsx`
- `apps/frontend/src/layouts/Sidebar.tsx`
- `apps/frontend/src/api/endpoints/operations.api.ts`
- `apps/frontend/src/types/api.ts`
- translation dictionaries and product styles

Page structure:

```text
Operations
├── Global range / refresh / freshness
├── Health and warning strip
├── Overview
│   ├── Requests
│   ├── Error rate
│   ├── P95 latency
│   ├── Agent success
│   ├── Tokens
│   └── Estimated cost
├── Agents and Tokens
│   ├── Trends and model/handler breakdown
│   ├── Tool/retrieval health
│   └── Paginated run table + sanitized detail drawer
├── Product
│   ├── Chat funnel
│   └── Application/proposal funnel
└── Errors
    ├── Grouped errors
    └── Trace/run correlation
```

Interaction:

- Cache the last successful query and retain it during background refresh.
- Show stale-data and partial-source states explicitly.
- Use accessible charts with table alternatives.
- Keep filtering server-side and page all high-volume tables.
- Never expose raw prompts, answers, form values, attachment names, or trace
  payloads.

Access:

- During Round 2, hide the navigation item and reject APIs unless an explicit
  development operations flag is enabled.
- During Round 3, replace the flag with operator/admin authorization.

Outcome:

- A useful product-native monitoring surface without replacing Grafana.

## Workstream F: Collector, Dashboards, and Alerts

Likely files:

- `docker-compose.yml`
- new deployment/observability configuration
- environment examples and operations documentation

Work:

- Add OpenTelemetry Collector, Prometheus, Tempo, and Grafana for local/dev.
- Export service, HTTP, Agent, model, Tool, retrieval, and SSE metrics.
- Add overview and Agent/Token Grafana dashboards.
- Define initial alerts and runbooks.
- Add sampling, backpressure, and fail-open behavior for telemetry transport.

Outcome:

- End-to-end operational diagnostics independent of the product page.

## Verification Plan

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test
cd apps/backend-python
python -m pytest tests/test_model_usage_observability.py tests/test_application_agent_round1.py tests/test_chat_image_attachments.py -q
```

Additional gates:

- Run TypeORM migrations from an empty database and an upgraded Round 1 database.
- Browser QA `/workspace/operations` at desktop and mobile widths.
- Test monitoring of success, timeout, cancel, disconnect, upstream error, and
  missing usage without running the separate Agentic RAG evaluation pipeline.
- Prove telemetry retries do not block or recursively instrument themselves.
- Inspect stored/logged data for forbidden sensitive content.
- Correlate one end-to-end run by request ID, run ID, and trace ID.

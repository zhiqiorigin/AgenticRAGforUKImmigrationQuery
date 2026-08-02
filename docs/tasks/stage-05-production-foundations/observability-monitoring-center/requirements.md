# Round 2 Requirements

## Functional Requirements

### Correlation

- Every frontend-originated request has one request ID.
- Every Agent request has one stable run ID.
- BFF propagates W3C trace context and the request/run identifiers to Python.
- Logs, traces, usage records, product events, and errors can be correlated.
- IDs are detail fields, never high-cardinality metric labels.

### Agent and Token Usage

- Python measures every model call, including routing, ReAct iterations,
  application workflows, answer generation, verification, vision, and retries.
- Both non-streaming and streaming providers report normalized usage.
- Usage distinguishes input, output, cached input, reasoning, and total tokens
  where the provider supplies them.
- Missing provider usage is explicit and never silently treated as verified zero.
- Each call records provider, model, operation, latency, status, and retry index.
- Each Agent run records totals, duration, handler, route, iterations, tool
  counts, terminal status, and termination reason.
- BFF calculates estimated monetary cost from a versioned pricing table.
- Local Ollama calls retain Token and performance measurements even if monetary
  cost is zero.

### Product Telemetry

- Frontend emits only catalogued product, performance, and error events.
- Events are batched and do not block navigation, chat, saving, or uploads.
- BFF derives trusted user and tenant context; the frontend cannot submit it.
- Event IDs are idempotent and duplicate batches do not duplicate records.
- Chat, Application, Conversation, proposal, attachment, citation, API, SSE,
  route error, and Web Vital flows have defined events.

### Monitoring APIs

- Frontend operations APIs are BFF-owned, read-only, filtered, paginated, and
  bounded by a maximum time range.
- APIs provide overview, time-series, Agent runs, run detail, product funnel,
  Token/cost breakdown, and grouped error responses.
- API responses include `generatedAt`, requested range, timezone, and data
  freshness.
- Raw prompts, answers, form values, file names, images, and internal reasoning
  are never returned.

### Monitoring Page

- `/workspace/operations` renders a real monitoring page.
- It provides 24-hour, 7-day, and 30-day presets plus manual refresh.
- It contains Overview, Agents and Tokens, Product, and Errors sections.
- It handles loading, partial, empty, stale, permission-denied, and error states.
- Charts have accessible tabular summaries and do not rely on color alone.
- Run IDs can be copied, but user content and raw traces are not displayed.
- The page uses cached prior data during background refresh to avoid flicker.
- Ordinary product users cannot access the page.

## Data Requirements

- BFF PostgreSQL stores `agent_runs`, `llm_usage_records`, `product_events`,
  durable `audit_logs`, and optional hourly/daily aggregates.
- Token and monetary fields use integer/decimal-safe types, not floating-point
  currency.
- `runId + callId` and telemetry `eventId` have unique constraints.
- All timestamps are UTC.
- Retention is explicit by data class.
- Raw high-frequency spans and metric samples are not stored in business tables.

## Privacy and Safety Requirements

- Request and response bodies are not logged by default.
- No question, answer, prompt, system instruction, form value, file name,
  attachment data, citation snippet, or chain-of-thought is stored in telemetry.
- Error messages are classified and sanitized before persistence.
- Metric labels never contain user, tenant, case, conversation, request, or run
  IDs.
- The frontend page is development-flag protected until Round 3 roles exist.
- Telemetry failure must degrade silently from the product user's perspective
  while remaining visible to operators.

## Operations Requirements

- BFF and Python export OTLP telemetry independently.
- Prometheus-compatible histograms support P50/P95/P99 aggregation.
- Alerts cover error rate, latency, upstream timeout, SSE disconnect, Agent
  failure, Tool failure, and abnormal Token growth.
- Grafana remains the deep infrastructure and trace diagnostic surface.

## Verification Requirements

- Frontend build and browser QA pass at desktop and mobile widths.
- BFF build, tests, migration tests, authorization tests, and telemetry
  idempotency tests pass.
- Focused Python tests verify Token normalization, streaming usage, failed runs,
  and redaction. The existing dedicated Agentic RAG evaluation pipeline is out
  of scope for Round 2 monitoring verification.
- End-to-end tests correlate one request through frontend, BFF, Python,
  PostgreSQL, and trace output.
- Privacy tests prove forbidden content is absent from logs and telemetry.

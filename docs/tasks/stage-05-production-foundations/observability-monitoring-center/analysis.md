# Round 2 Current-State Analysis

## Scope Inspected

- Frontend routes, sidebar, Axios client, legacy Fetch client, SSE client,
  Zustand Chat/Application stores, monitoring API, and ErrorBoundary.
- BFF request/logging interceptors, monitoring module, Python client, Chat
  service, audit service, auth guard, database registration, and response mapper.
- Python active Agent Core service, model-provider protocols/adapters, legacy
  Agent V2 tracing, public event stream, settings, and application startup.
- Stage 05 task records and local deployment composition.

## Existing Capability

### Frontend

- `MonitoringSnapshot` and a BFF monitoring API client already exist but have no
  consuming view.
- `/workspace/operations` is reserved but redirects to Overview.
- Axios normalizes API errors; SSE has retry and terminal-state handling.
- Chat and Application stores have clear business-action boundaries suitable
  for explicit events.
- A router ErrorBoundary exists but does not report errors.

### BFF

- `TrafficMonitoringService` measures route counts, average/max latency, Chat
  lifecycle, Python upstream outcomes, and recent requests.
- Monitoring and audit data are process-local and disappear on restart.
- Request ID and logging interceptors exist.
- Chat already creates stable run IDs and persists conversations.
- PostgreSQL/TypeORM migrations are the established persistence mechanism.
- All routes currently use a fixed development user; roles do not exist.

### Python

- The active runtime is `agent_core`.
- Active run traces include route, iteration count, duration, prompt version,
  and tool-catalog version.
- The legacy `agent_v2` tracing module can extract LangChain usage metadata, but
  that path is not the current runtime.
- Current provider streaming interfaces emit text only, making streaming usage
  easy to lose.
- Public Agent events already provide run and activity lifecycle semantics.

## Problems Found

1. Current BFF monitoring is not durable, multi-instance safe, percentile
   capable, or suitable as a production source of truth.
2. `LoggingInterceptor` logs sanitized request bodies and response objects;
   attachment data is redacted, but questions, answers, and application context
   can still be exposed.
3. Request ID generation is duplicated across interceptors and can diverge from
   the response ID.
4. BFF does not propagate trace context/request ID to Python.
5. The current Agent Core does not populate reliable per-call Token usage even
   though public DTO fields exist.
6. Success-only final summaries would lose usage when a stream fails or the
   client disconnects.
7. The frontend has both Axios and a legacy Fetch client, so instrumentation in
   only one path will undercount requests.
8. Rendering telemetry from component rerenders would create duplicates;
   instrumentation belongs at API and business-action boundaries.
9. The operations route cannot be safely exposed in production until roles
   exist.
10. Sending all spans/events through BFF or storing them all in PostgreSQL would
    create coupling, load, retention, and cardinality problems.
11. An average latency is insufficient for user experience; the design needs
    histograms and percentiles.
12. Token cost is model- and time-dependent and requires versioned pricing.

## Decisions

- Use a hybrid pipeline: business telemetry and usage ledger through BFF;
  service metrics/traces directly to an OpenTelemetry Collector.
- Keep PostgreSQL as the canonical source for product events, audit, Agent run
  summaries, and Token/cost allocation.
- Keep Prometheus/Tempo as the source for high-frequency operational detail.
- Expose only curated, aggregate monitoring data through BFF operations APIs.
- Never make frontend-originated Token or cost data authoritative.
- Add a temporary explicit development gate for the monitoring page and replace
  it with operator/admin authorization in Round 3.

## Data Retention Starting Point

- Audit and billable usage ledger: 12 months, subject to final policy.
- Product events: 90 days raw, then aggregate.
- Successful traces: sampled, 14 to 30 days.
- Failed traces: 100% capture, 30 days.
- Structured application logs: 14 days.
- Hourly/daily aggregates: 12 to 24 months.

These values are initial operational defaults and must remain configurable.

## Baseline Verification

No implementation verification was run during planning. Required commands and
acceptance gates are recorded in `plan.md` and `tasks.md`.

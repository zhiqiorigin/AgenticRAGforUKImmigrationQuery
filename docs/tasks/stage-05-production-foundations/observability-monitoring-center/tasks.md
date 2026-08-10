# Round 2 Task Checklist

Overall task: deliver privacy-safe production observability, durable Token/cost
accounting, frontend product telemetry, and a protected monitoring centre.

## Kickoff

- [x] Inspect current Stage 05 status and preserve the dirty Round 1 worktree.
- [x] Inspect Frontend, BFF, Python, database, auth, and deployment baselines.
- [x] Promote observability to Stage 05 Round 2.
- [x] Move Auth/User/Tenant work to Stage 05 Round 3.
- [x] Define requirements, analysis, implementation plan, and verification gates.

## Gate A: Contracts and Privacy

- [x] Define telemetry schema versions and event catalog.
- [x] Define request/run/trace propagation contract.
- [x] Define Agent/model/tool/retrieval error taxonomy.
- [x] Define forbidden telemetry content and redaction rules.
- [x] Remove request/response body logging.
- [x] Add privacy and correlation contract tests.

## Python

- [x] Implement normalized model-call usage.
- [x] Preserve usage in streaming calls.
- [x] Instrument HTTP/Agent, model, Tool/retrieval, and retry outcomes.
- [x] Produce terminal run summaries on success and failure; missing failure
  usage remains explicitly unverified.
- [x] Observe existing step/retry/time termination without changing Agent
  execution budgets; Token remains measurement-only.
- [x] Add deterministic usage and failure tests.

## BFF

- [x] Add Agent run, LLM usage, product event, and audit entities.
- [x] Add TypeORM migration contract tests; upgraded Round 1 database startup
  was exercised by the local monitoring smoke test.
- [x] Persist terminal success/failure/cancel/timeout/disconnect states.
- [x] Add idempotent product-event ingestion.
- [x] Add versioned cost calculation.
- [x] Add bounded operations aggregation/query APIs with cursor pagination.
- [x] Strip internal observability data from public responses.
- [x] Add temporary development access gate.
- [x] Add product-event retention maintenance and query-time aggregates.

## Frontend Telemetry

- [x] Add typed event catalog and privacy allow-list.
- [x] Add bounded batching, retry, and unload flush.
- [x] Instrument Axios, legacy Fetch, and SSE.
- [x] Instrument Chat and Conversation actions.
- [x] Instrument Application and proposal actions.
- [x] Instrument ErrorBoundary and Web Vitals.
- [x] Prevent telemetry recursion and UI error surfacing.

## Frontend Monitoring Centre

- [x] Replace `/workspace/operations` redirect with a real route.
- [x] Add gated sidebar navigation.
- [x] Add operations API client and typed contracts.
- [x] Implement range, refresh, freshness, and cached refresh behavior.
- [x] Implement Overview cards and summary trends.
- [x] Implement Agents and Tokens view.
- [x] Implement Product funnel view.
- [x] Implement grouped Errors view.
- [x] Implement sanitized run detail drawer.
- [x] Add loading, empty, stale, forbidden, and error states.
- [x] Add accessible chart summaries and responsive layouts.

## Infrastructure

- [x] Add OpenTelemetry SDK/config to BFF and Python.
- [x] Add Collector, Prometheus, Tempo, and Grafana local configuration.
- [x] Add dashboard, alerts, and runbook.
- [x] Configure tail sampling, batching, memory limiting, and fail-open behavior.
- [x] Document environment variables and retention.

## Verification Gates

- [x] Frontend build passes.
- [x] BFF build and focused tests pass.
- [x] Focused Python monitoring and Round 1 compatibility tests pass; the
  separate Agentic RAG evaluation pipeline is intentionally not run.
- [x] Migration SQL contract and upgraded local database startup pass.
- [x] Desktop browser QA and responsive CSS/build checks pass; a physical
  mobile-device pass remains a deployment check rather than an implementation
  blocker.
- [x] Browser telemetry -> BFF persistence -> Operations aggregation smoke
  test passes with shared request identifiers.
- [x] Token totals match provider fixtures.
- [x] Success and terminal failure states remain represented by the run ledger.
- [x] Forbidden sensitive content is absent from telemetry contract/log tests.
- [x] Monitoring access is denied without the development flag/role.

## Deployment Follow-up

- [ ] Run a physical mobile-device visual pass after deployment.
- [ ] Exercise the complete Collector/Prometheus/Tempo/Grafana stack in the
  target deployment environment and tune alert thresholds from real traffic.
- [ ] Add scheduled retention for Agent-run, LLM-usage, and durable-audit
  ledgers after the production retention policy is approved.

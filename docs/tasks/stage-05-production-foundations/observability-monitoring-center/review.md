# Round 2 Review

Date: 2026-08-02

## Scope

This review covers only the Stage 05 Round 2 monitoring implementation:
frontend product telemetry and Operations UI, BFF correlation and durable
monitoring APIs, Python runtime/model/tool measurements, and the local
OpenTelemetry stack. It does not review or modify Agentic RAG answer quality,
routing, retrieval, execution budgets, or the separate evaluation pipeline.

## Findings

### Critical

None found.

### High

None found.

### Medium

None blocking the monitoring implementation.

### Low and deployment follow-up

- The frontend production build reports the existing large main-chunk warning
  (approximately 828 kB). The Operations route is functional, but route-level
  code splitting remains a future performance improvement.
- Desktop browser QA and responsive layout checks passed. A physical mobile
  device pass remains a deployment check.
- Product-event retention is implemented. Scheduled cleanup for Agent-run,
  LLM-usage, and durable-audit ledgers requires an approved production
  retention policy.
- Docker Compose configuration parses successfully, but the complete
  Collector/Prometheus/Tempo/Grafana stack still needs deployment-environment
  startup and alert-threshold tuning.
- Monitoring access is intentionally protected by an explicit development
  flag until Round 3 supplies real operator/admin authorization.

## Verification

- `pnpm --filter ./apps/frontend build`: passed.
- `pnpm --filter ./apps/backend-bff build`: passed.
- `pnpm --filter ./apps/backend-bff test`: passed, 26 suites and 80 tests.
- Focused Python monitoring and compatibility tests: passed, 24 tests.
- `docker compose config --quiet`: passed; the local Docker configuration
  emitted a user-profile access warning unrelated to the Compose definition.
- Browser smoke test: telemetry ingestion, PostgreSQL persistence, Operations
  aggregation, access gating, range changes, and sanitized empty/detail states
  were exercised successfully.

The full Python suite was not used as the completion gate because it exceeded
the bounded local runtime. The dedicated Agentic RAG evaluation pipeline was
intentionally not run, per project scope and user direction.

## Privacy and behavior audit

- Request and response bodies are not written by the monitoring logger.
- Product events accept only allow-listed dimensions and are fail-open.
- Internal usage summaries are removed by the BFF before public Chat/SSE
  responses and conversation persistence.
- The monitoring work does not change Agent routing, retrieval, answers,
  workflow decisions, retry/step limits, or execution budgets.

## Result

Round 2 monitoring implementation is complete and ready for an
environment-gated rollout. The unchecked items in `tasks.md` are operational
deployment follow-ups, not missing monitoring product functionality.

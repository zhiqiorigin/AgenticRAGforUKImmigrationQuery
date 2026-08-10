# Observability Runbook

Start PostgreSQL and the local diagnostics stack with `docker compose up -d`.
Grafana is available at `http://localhost:3002` (local default `admin/admin`),
Prometheus at `http://localhost:9090`, and Tempo at `http://localhost:3200`.

Enable the product monitoring page only in a trusted development session:

```text
apps/backend-bff/.env: DEV_OPERATIONS_ENABLED=true
apps/frontend/.env:    VITE_OPERATIONS_ENABLED=true
```

The BFF flag and operator/admin role are authoritative. The frontend flag only
hides navigation. Never enable the development gate on a public deployment.

## First response checks

- High error rate: inspect grouped Operations errors, then correlate run ID and
  request ID in Tempo. Do not search logs by prompt or user content.
- Agent timeout: check Python upstream latency, Tool/retrieval spans, model
  latency, Token growth, and budget termination reason.
- Client disconnect: distinguish user navigation from upstream interruption.
- Token anomaly: compare model, handler, route, cached Token use, retry count,
  and recent deployment version. Pricing changes affect cost only, not tokens.

Telemetry transport is fail-open. A Collector outage must not fail Chat,
Application saves, uploads, or proposal decisions. PostgreSQL remains the
durable ledger for Agent runs, usage allocation, product events, and audit.

## Retention defaults

- Audit and usage ledger: 12 months.
- Product events: 90 days raw, then aggregate.
- Failed traces: 30 days; sampled successful traces: 14 days.
- Prometheus metrics: 30 days locally; production retention is configurable.

# Stage 05 Round 2: Observability Monitoring Centre

Date: 2026-08-02

## Goal

Make system reliability, Agent execution, Token usage, estimated cost, product
behavior, and failures measurable without exposing visa application content or
internal reasoning. Present curated operational data in a protected
`/workspace/operations` product page while retaining Grafana for deep operator
diagnostics.

## Status

Status: completed baseline; final operational rollout remains environment-gated.

Current working branch: `codex/stage-05-application-optimization`.

Recommended implementation branch: `codex/stage-05-observability-monitoring`.
The branch was not created during kickoff because the current worktree contains
uncommitted Round 1 work.

The monitoring implementation was kept on the current branch to preserve the
dirty Round 1 worktree. It does not change Agent routing, retrieval, answer
quality, workflow behavior, or execution budgets. The separate Agentic RAG
evaluation pipeline is intentionally outside this round.

## Ownership

- Frontend owns product interaction and client-experience measurements.
- BFF owns trusted user/case/conversation correlation, durable usage and audit
  records, telemetry ingestion, aggregation, access control, and monitoring APIs.
- Python owns Agent, model, retrieval, and tool execution measurements.
- OpenTelemetry Collector owns transport of high-volume traces and metrics.
- PostgreSQL stores durable business telemetry and usage ledgers, not raw
  high-volume traces.

## Deliverables

- One versioned telemetry contract and privacy policy.
- End-to-end request, run, and trace correlation.
- Durable Agent-run and per-model-call Token/cost records.
- Durable, allow-listed product events and audit records.
- OpenTelemetry metrics and traces for BFF and Python.
- A protected monitoring page with overview, Agent/Token, product, and error
  views.
- Alert definitions and documented retention.

Review and verification evidence are recorded in `review.md`. Remaining
deployment-only checks are tracked in `tasks.md` and do not include the
separate Agentic RAG evaluation pipeline.

## Monitoring Page

The existing `/workspace/operations` redirect becomes an actual route.

The page contains:

1. Overview: request volume, error rate, P95 latency, Agent success, Tokens, and
   estimated cost.
2. Agents and Tokens: run trends, model/handler breakdowns, Tool failures, and a
   paginated run table with a sanitized detail drawer.
3. Product: Chat and Application funnels, retry/cancel rates, proposal
   acceptance, and save failures.
4. Errors: grouped sanitized errors, affected operation, first/last occurrence,
   and trace/run identifiers.

The frontend never connects directly to PostgreSQL, Python, Prometheus, Tempo,
or Grafana. It reads curated BFF operations APIs.

## Security Gate

The repository does not yet have real roles. During Round 2, the route must be
hidden and rejected unless an explicit development operations flag is enabled.
Round 3 replaces this temporary gate with `operator`/`admin` authorization.

## Next Round

Round 3 implements real users, authentication, roles, and tenant isolation and
then binds monitoring access and aggregation to tenant/operator scope.

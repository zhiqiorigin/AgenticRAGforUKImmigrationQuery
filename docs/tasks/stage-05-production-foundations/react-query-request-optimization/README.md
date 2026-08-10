# React Query Request Optimisation

## Status

Implementation complete; exploratory before/after request measurements recorded.
The next gate is a test-run-scoped, repeatable comparison before claiming a
production-wide result.

## Objective

Establish a repeatable, comparable request baseline, migrate eligible frontend
server-state reads to TanStack React Query, and measure the effect on real user
flows without compromising data freshness or mutation consistency.

## Scope

- `apps/frontend` Axios endpoint functions, request consumers, query provider,
  query keys, read queries, and mutation invalidation.
- Existing frontend telemetry and operations monitoring views.
- A flow-based before/after measurement record.

## Success Criteria

- Each selected flow has an identical scripted baseline and comparison run.
- Metrics distinguish application API calls from telemetry transport calls.
- Results are segmented by route, HTTP method, flow, build/version, and
  cold/warm cache state.
- Query cache behaviour has explicit stale times and mutations invalidate or
  update all affected cached queries.

## Implemented Slice

- Added a shared `QueryClientProvider` and React Query dependency.
- Migrated application, conversation, policy-library, and material-list reads
  to stable query keys.
- Added route-specific freshness windows, cancellation signals, in-flight
  deduplication, and no automatic retry.
- Kept caches consistent after relevant application, conversation, proposal,
  and material mutations.
- Added protected frontend-monitoring aggregation by API route and method.

## Out Of Scope

- Changing BFF/Python API contracts or policy-answer behaviour.
- Caching SSE streaming responses with React Query.
- Claiming a performance improvement solely from an overall API-call total.

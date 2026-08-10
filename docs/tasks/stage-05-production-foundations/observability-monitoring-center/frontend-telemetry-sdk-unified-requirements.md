# Frontend Telemetry SDK Unified Requirements

Date: 2026-08-10

## 1. Goal

Upgrade the frontend telemetry implementation into one small, privacy-safe SDK.
Business code and browser observers must only produce typed events; one SDK
controls context, filtering, buffering, persistence, and delivery to the BFF.

The SDK measures product completion, reliability, and client experience. It is
not an analytics recorder, session replay tool, or replacement for backend
OpenTelemetry traces and metrics.

## 2. Scope and Boundaries

### In scope

- Typed frontend product, reliability, navigation, and performance events.
- One SDK queue shared by all collectors.
- In-memory queue with `sessionStorage` recovery for unsent safe events.
- Same-origin delivery to `/api/bff/telemetry/events`.
- BFF validation, privacy filtering, idempotency, rate limiting, and storage.
- Operations-page aggregates based on accepted events.

### Out of scope

- Full click autocapture, DOM text capture, heatmaps, or session replay.
- Recording visa application data, prompts, answers, files, or attachments.
- Replacing BFF/Python OpenTelemetry, Prometheus, Tempo, or server audit logs.
- Third-party analytics or error-monitoring vendor adoption in this stage.

## 3. Event Categories

### 3.1 Product outcome events

Capture only completed or terminal business outcomes, emitted from Store,
service, or command functions rather than every UI button.

- `chat.message.sent`
- `application.saved`
- `application.step.completed`
- `application.proposal.reviewed`

### 3.2 Reliability events

Collect automatically at shared integration boundaries.

- `api.request.failed`
- `api.request.slow`
- `sse.failed`
- `sse.cancelled`
- `route.error`

Successful API requests are not recorded as individual product events. BFF
traffic metrics remain the authoritative source for complete request volume.

### 3.3 Performance and navigation events

Collect automatically through browser APIs and the router integration.

- Web Vitals: LCP, INP, CLS.
- Load diagnostics: TTFB and FCP.
- Responsiveness diagnostics: longest Long Task per page.
- Network experience: slow API duration; SSE time-to-first-byte and terminal
  duration.
- SPA navigation: normalized route transition and navigation type.
- Hash changes only when the hash is on an explicit allow-list of product
  anchors. Never send raw hashes, query parameters, IDs, or opaque state.

## 4. Collection Rules

1. Product collectors run after the relevant command succeeds or reaches a
   terminal business result; they are not global `click` listeners.
2. Reliability collectors run from Axios/fetch, SSE, and ErrorBoundary shared
   integration points.
3. Performance collectors are initialized once per document. They observe
   browser Performance APIs and emit at most one final value per metric/page,
   except for an explicitly bounded worst-value update.
4. Router instrumentation is the source of page navigation. `hashchange` is a
   secondary source for allow-listed in-page anchors only.
5. Every collector calls the SDK public API and must never POST directly.

## 5. Public SDK Contract

The frontend exposes a small stable API:

```ts
telemetry.init(config)
telemetry.track(event)
telemetry.setContext(context)
telemetry.flush({ reason: 'pagehide' })
telemetry.setEnabled(enabled)
```

The event contract, event names, permitted dimensions, priority, schema
version, and sampling policy must live in a shared workspace package consumed
by both the frontend and BFF. Event dimensions use a discriminated typed map;
callers cannot attach arbitrary strings or object payloads.

## 6. Required Event Context and Privacy

Each accepted frontend event may contain only:

- event ID, schema version, event name, and occurrence time;
- anonymous session ID;
- normalized route;
- optional request ID or agent run ID;
- allow-listed primitive dimensions required by the event.

The following must never enter the client queue, `sessionStorage`, request
payload, BFF database, or telemetry logs:

- question, answer, prompt, instruction, reasoning, or model output;
- form values, visa facts, document content, file names, and attachment names;
- names, email addresses, phone numbers, addresses, credentials, cookies,
  authorization headers, query parameters, or opaque URL hashes.

The client performs best-effort allow-list filtering. The BFF repeats the
filter and remains authoritative.

## 7. Queue, Persistence, and Delivery

### Queue

- One queue for every collector in a browser tab.
- Maximum 1,000 events in memory and `sessionStorage`.
- Expire events older than 24 hours before restoration or delivery.
- Keep an internal, non-exported reason for drops: disabled, invalid, sampled,
  capacity, expired, or storage unavailable.

### Delivery triggers

- Send when the queue reaches 50 events or an encoded batch reaches 10 KB.
- Send one final best-effort batch on `visibilitychange` to hidden or
  `pagehide`, using `sendBeacon` with a keepalive fetch fallback.
- Do not run a five-second polling flush.
- Do not run an autonomous high-frequency retry loop. Failed batches remain
  persisted and are reconsidered on a later threshold or page-exit delivery.
- Development defaults to disabled. Production is enabled unless explicitly
  disabled by configuration.

### Transport

- Use the same-origin `/api` path in both development and production.
- Vite proxies `/api` to the local BFF in development.
- The BFF enables CORS preflight caching only for genuinely cross-origin
  deployments; normal local operation must produce no telemetry `OPTIONS`.

## 8. BFF Ingestion Requirements

- Validate schema, event name, dimension types, event count, and request byte
  size before persistence.
- Accept at most 50 events per batch and enforce a documented payload limit.
- Use `eventId` uniqueness for idempotent ingestion.
- Return accepted, duplicate, and rejected counts without echoing event data.
- Apply per-session and per-client rate limits.
- Sanitize dimensions again server-side, then store only permitted fields.
- Retain event data according to the configured product-telemetry retention
  policy; aggregate for the protected operations page.
- Instrument ingestion through normal server observability, but never emit a
  frontend telemetry event about telemetry delivery.

## 9. SDK Configuration

```ts
type TelemetryConfig = {
  enabled: boolean
  maxQueueEvents: number
  maxBatchEvents: number
  maxBatchBytes: number
  eventTtlMs: number
  slowApiThresholdMs: number
  slowSseFirstByteThresholdMs: number
  allowedHashAnchors: readonly string[]
  sampling: Record<string, number>
}
```

The initial deployment uses full capture for the listed critical outcomes,
reliability events, and performance metrics. Sampling may later reduce
high-volume performance events, but failures are not sampled out.

## 10. Verification and Acceptance

### Unit tests

- Typed event validation and forbidden-dimension rejection.
- Queue capacity, TTL eviction, `sessionStorage` recovery, and corruption.
- Event/byte batch splitting and idempotent failure restoration.
- Disabled development mode emits no browser network request.
- Page-exit Beacon and keepalive fallback behavior.

### Integration tests

- BFF rejects invalid, oversized, and rate-limited batches.
- Duplicate event IDs do not create duplicate rows.
- Server-side privacy filtering removes forbidden dimensions.
- Accepted events appear correctly in the operations aggregate API.

### Browser acceptance

- Local development produces no telemetry requests by default.
- With telemetry enabled, requests occur only at batch threshold or page exit.
- Local same-origin `/api` requests do not create CORS `OPTIONS` requests.
- A single page produces bounded Web Vital events and no raw user content.

## 11. Implementation Order

1. Move the event contract into a shared package and reduce the catalog to the
   approved three categories.
2. Split the SDK into core, privacy, queue-store, transport, context, and
   collector modules.
3. Replace API-success events with slow-request and failure instrumentation.
4. Add router navigation and allow-listed hash instrumentation.
5. Strengthen BFF payload limits, rate limits, and ingestion result contract.
6. Add unit, BFF integration, and browser network verification.

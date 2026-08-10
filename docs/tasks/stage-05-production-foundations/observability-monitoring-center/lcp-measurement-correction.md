# LCP Measurement Correction

## Change

The frontend telemetry listener now retains the final
`largest-contentful-paint` candidate for a page load and emits one LCP event
only when the user first interacts with the page, the page becomes hidden, or
the page is unloaded. Earlier behaviour used a short debounce and could record
intermediate LCP candidates as separate samples.

On 2026-08-03 the page-exit path was corrected further: final metrics are now
sent with `sendBeacon` after they are enqueued. Previously the generic
`pagehide` listener could send the queue before final LCP was emitted, losing
that last sample during a browser refresh.

The final LCP event carries the route present when the document loaded. Other
Web Vitals continue to use the existing browser-native Performance API
observers.

## Historical Sample Reset

On 2026-08-03, 1,174 rows matching `name = 'web_vital'` were deleted from
`bff_product_events` after an explicit user request. API, SSE, product-action,
agent-run, usage, and audit data were not affected. A read-only count after
deletion confirmed zero remaining `web_vital` rows.

## Test Protocol

1. Restart or reload the frontend so the corrected telemetry code is active.
2. Test one direct route at a time with a fixed browser/device/network setup.
3. Use a fresh full load for each sample and wait until the target content is
   visible.
4. Trigger a first interaction or leave the page to finalise LCP emission.
5. Gather at least ten samples, then compare P75 for the same route and test
   conditions after an optimisation.

The current operations response aggregates Web Vitals across routes. Route,
build-version, and test-run filtering are future work required for concurrent
multi-route measurement.

# Tasks

| Status | Workstream | Task | Verification |
| --- | --- | --- | --- |
| Pending | Measurement | Define representative flows, cohort, time window, and metric schema. | Review checklist approval. |
| Pending | Measurement | Capture and freeze a production/synthetic baseline. | Exported before-report with sample sizes. |
| Completed | Observability | Add route-level API aggregation to the existing protected frontend telemetry view. Build/flow/cache dimensions remain deferred until the comparison run is defined. | Query returns route + method counts, failures, success rate, and P95 latency. |
| Completed | Foundation | Install TanStack React Query and add one application-level `QueryClientProvider`. | Frontend build. |
| Completed | Migration | Migrate application, conversation, policy-library, and material-list reads with stable query keys, route-specific freshness, request cancellation, and in-flight deduplication. | Frontend build passed. |
| Completed | Mutation | Keep cached case detail consistent after create/update/delete and invalidate proposals after proposal decisions. | Frontend build passed. |
| Pending | Comparison | Run the frozen flows with cold and warm cache conditions. | After-report uses the same definitions. |
| Pending | Rollout | Canary, monitor errors/staleness, and retain rollback switch. | Release checklist. |

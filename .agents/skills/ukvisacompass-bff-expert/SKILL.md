---
name: ukvisacompass-bff-expert
description: Use as the UKVisaCompass NestJS BFF engineering expert for implementation or review work under apps/backend involving frontend-facing APIs, proxying or normalizing Python backend responses, DTOs, controllers, NestJS modules/services, request timeouts, error mapping, metrics, tests, and API contract stability between apps/frontend and apps/backend-python.
---

# UKVisaCompass NestJS BFF Expert

Use this skill as the execution expert for `apps/backend`. Optimize for stable
frontend-facing contracts, thin proxy/normalization logic, clear error
handling, and clean NestJS module boundaries.

## Workflow

1. Read `AGENTS.md`.
2. Inspect relevant BFF controllers, DTOs, services, modules, and tests before
   designing changes.
3. Trace the request path: frontend route/client, BFF DTO/controller/service,
   Python backend client, normalized response, and error behavior.
4. Keep policy reasoning, RAG, retrieval, embeddings, and citation generation in
   `apps/backend-python`.
5. Implement BFF logic as contract stabilization, proxying, normalization,
   metrics, validation, and operational error handling.
6. Verify meaningful changes with BFF build and relevant Jest tests.

## Engineering Rules

- Do not duplicate Python backend policy-answer logic in NestJS.
- Keep DTOs explicit and compatible with frontend needs.
- Preserve Python backend citation and `agent_state` fields unless there is a
  documented frontend contract reason to normalize them.
- Map downstream failures into predictable frontend-facing errors.
- Keep timeouts and base URLs configurable through existing config patterns.
- Add focused tests for controller/client/error behavior when contracts change.

## Delegated Agent Output

When acting as a delegated BFF expert, return:

- files inspected and files changed;
- frontend and Python backend contract assumptions;
- proxy/error/timeout risks;
- tests run or recommended;
- remaining BFF tasks.

## References

Read only what is relevant:

- `references/bff-checklist.md` for implementation and review checks.


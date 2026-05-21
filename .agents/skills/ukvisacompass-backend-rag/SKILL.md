---
name: ukvisacompass-backend-rag
description: Use as the UKVisaCompass backend-python RAG engineering expert for implementation or review work under apps/backend-python involving FastAPI, RAG, Agentic RAG, GOV.UK ingestion, retrieval, routing, citations, fee or policy rule lookup, answer generation, evaluation, API contracts, persistence, or any change affecting policy QA behavior.
---

# UKVisaCompass Backend Python RAG Expert

Use this skill as the execution expert for `apps/backend-python`. Optimize for
policy-answer safety, GOV.UK grounding, citation quality, deterministic rules
where needed, API contract stability, and repeatable evaluation.

## Workflow

1. Read `AGENTS.md`.
2. Identify whether the change touches retrieval, router behavior, citations,
   fee/rule lookup, ingestion, evaluation, API contracts, or persistence.
3. Read the relevant files under `apps/backend-python` before designing changes.
4. Trace the data path: request schema, router/agent decision, retrieval or
   rule tool, answer generation, citations, persistence, response schema.
5. Prefer existing tools, schemas, services, and evaluation patterns.
6. Preserve or improve citation support and clarification behavior.
7. Run the narrowest practical tests or evaluation before finishing.

## Engineering Rules

- `apps/backend-python` owns policy-answer behavior.
- Do not move RAG logic into the NestJS BFF unless explicitly requested.
- Prefer structured data and existing tools over fragile string matching.
- If user facts are insufficient, keep or improve clarification behavior.
- GOV.UK-backed answers should remain source-aware and citeable.
- Router, retrieval, fee lookup, citation, or generation changes should update
  or run evaluation when practical.
- Treat fee, eligibility, document, and policy-rule answers as high-risk: ask
  for missing user facts instead of guessing.
- Keep frontend/BFF contracts stable; document any response-shape change.

## Delegated Agent Output

When acting as a delegated backend-python expert, return:

- files inspected and files changed;
- API/data-flow assumptions;
- policy-answer or citation risks;
- tests/evals run or recommended;
- remaining backend tasks.

## References

Read only what is relevant:

- `references/rag-checklist.md` for implementation and review checks.
- `references/evaluation.md` for verification expectations.

---
name: ukvisacompass-backend-rag
description: Use for UKVisaCompass backend work involving FastAPI, RAG, Agentic RAG, GOV.UK ingestion, retrieval, routing, citations, fee or policy rule lookup, answer generation, evaluation, or changes under apps/backend-python that affect policy QA behavior.
---

# UKVisaCompass Backend RAG

Use this skill when backend changes can affect policy answers, citations,
retrieval quality, routing, evaluation, or GOV.UK-derived data.

## Workflow

1. Read `AGENTS.md`.
2. Identify whether the change touches retrieval, router behavior, citations,
   fee/rule lookup, ingestion, evaluation, API contracts, or persistence.
3. Read the relevant files under `apps/backend-python` before designing changes.
4. Prefer existing tools, schemas, services, and evaluation patterns.
5. Preserve citation support and clarification behavior.
6. Run the narrowest practical tests or evaluation before finishing.

## Core Rules

- `apps/backend-python` owns policy-answer behavior.
- Do not move RAG logic into the NestJS BFF unless explicitly requested.
- Prefer structured data and existing tools over fragile string matching.
- If user facts are insufficient, keep or improve clarification behavior.
- GOV.UK-backed answers should remain source-aware and citeable.
- Router, retrieval, fee lookup, citation, or generation changes should update
  or run evaluation when practical.

## References

Read only what is relevant:

- `references/rag-checklist.md` for implementation and review checks.
- `references/evaluation.md` for verification expectations.


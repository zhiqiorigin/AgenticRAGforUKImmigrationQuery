# Stage 02: Backend Python RAG Rebuild

Date: 2026-05-21

## Stage Goal

Stabilize `apps/backend-python` as the policy-answer backend before reconnecting
the frontend and BFF. This stage should turn the current Agentic RAG prototype
into a reliable Python backend baseline with stable API contracts, reliable
GOV.UK citations, repeatable ingestion/evaluation, and documented setup.

## Current Status

Status: planning checkpoint ready for upload.

## Branch

`stage-02-backend-rebuild`

The backend already contains a substantial Agentic RAG implementation:

- FastAPI app with health, chat, document, import-run, and knowledge-base APIs.
- Standard RAG query path with vector retrieval and citation building.
- Agentic query path with router, fact extraction, tool selection, structured
  fee rules, citation verification, and conversation memory.
- GOV.UK ingestion/extraction modules and import scripts.
- Evaluation scripts for LLM baseline, RAG baseline, Agentic RAG, comparison,
  and blind human review set generation.
- Focused unit tests for routing, fee rules, citation verification,
  conversation memory, endpoint behavior, and evaluation summaries.

## Verified Baseline

Command run from `apps/backend-python`:

```powershell
python -m pytest
```

Result: 44 passed, 17 warnings.

Warnings to handle during this stage:

- Pydantic class-based `Config` is deprecated.
- FastAPI `@app.on_event` startup/shutdown is deprecated in favor of lifespan.
- SQLAlchemy datetime defaults use `datetime.utcnow`, which is deprecated in
  Python 3.12 guidance.

## Main Gaps

- `README.md` and `app/evaluation/README.zh-CN.md` contain mojibake and are
  out of date compared with the real Agentic RAG implementation.
- Alembic is configured, but there are no migration version files; database
  setup currently relies on `Base.metadata.create_all`.
- Python API contract for later frontend/BFF integration needs to be locked
  down:
  `/api/chat/agentic`, response shape, citation shape, `agent_state`, errors,
  and conversation reuse.
- There is no streaming endpoint yet.
- Structured fee rules cover only a small first set of routes.
- Evaluation smoke cases exist, but the final dev/final benchmark split is not
  established.
- Retrieval quality still depends on local vector data, category filters, and
  heuristic title boosts; this needs repeatable verification.

## Stage Deliverables

- Updated backend setup and evaluation documentation.
- Stable Python backend API contract notes for Stage 03 frontend/BFF
  integration.
- Database migration baseline or a clearly documented migration decision.
- Hardened Agentic RAG behavior for current supported visa categories.
- Expanded smoke/dev evaluation cases for backend regression.
- Verification record covering unit tests and, when practical, Agentic RAG
  evaluation.

## Planning Checkpoint

This upload records the Stage 02 planning baseline and agent workflow updates.
Implementation work under `apps/backend-python` has not started in this
checkpoint.

## Next Stage

After this stage, proceed to Stage 03: frontend and BFF integration.

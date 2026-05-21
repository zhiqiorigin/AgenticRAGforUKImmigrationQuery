# Stage 02 Backend Rebuild Tasks

Overall task: stabilize `apps/backend-python` so Stage 03 can connect the BFF
and frontend to a reliable Agentic RAG backend.

## Current Baseline

- [x] Inspect Stage 01 records and next-stage notes.
- [x] Inspect `apps/backend-python` structure and key RAG/agent files.
- [x] Run Python backend tests.
- [x] Record current progress and Stage 02 plan.
- [x] Audit Stage 02 scope and defer BFF work to Stage 03.
- [x] Create Stage 02 development branch: `stage-02-backend-rebuild`.
- [x] Prepare Stage 02 planning checkpoint for upload.

## Documentation And Setup

- [ ] Rewrite `apps/backend-python/README.md` so it matches the current
      Agentic RAG backend.
- [ ] Fix or replace mojibake evaluation documentation.
- [ ] Document `.env` requirements for database, LLM, embedding provider, CORS,
      and ports.
- [ ] Document local startup, ingestion, test, and evaluation commands.
- [ ] Document generated-data and secrets rules for backend work.

## API Contract

- [ ] Document `POST /api/chat/agentic` request and response contract.
- [ ] Document citation fields and how the UI should display them.
- [ ] Document `agent_state` semantics for clarification, selected tool,
      verification status, and unsupported claims.
- [ ] Confirm error contract for invalid and missing `conversation_id`.
- [ ] Decide streaming endpoint scope and record whether it is Stage 02 or
      Stage 03 work.

## Persistence And Migrations

- [ ] Decide migration policy: Alembic baseline migration vs local-only
      `create_all`.
- [ ] Add an Alembic baseline migration if production-like setup is needed now.
- [ ] Confirm PostgreSQL + pgvector setup instructions.
- [ ] Check model defaults for timezone-aware datetime use.

## Agentic RAG Behavior

- [ ] Expand fee rules beyond the current first set where product scope needs
      deterministic answers.
- [ ] Add tests for any new fee rules.
- [ ] Review fact extraction coverage for family, student, work, visitor,
      dependants, IHS, priority service, and ILR/settlement.
- [ ] Harden clarification ordering so repeated questions are avoided.
- [ ] Review citation verifier behavior for vector retrieval answers, not only
      fee-rule answers.
- [ ] Keep wrong-fee regression checks in evaluation summaries.

## Retrieval And GOV.UK Ingestion

- [ ] Run or document GOV.UK extraction/import flow.
- [ ] Verify document chunks include title, URL, category, section title, and
      source snippets needed by citations.
- [ ] Validate category/namespace filters against actual imported data.
- [ ] Review title boost heuristics for similar visa routes.
- [ ] Add targeted retrieval tests where mocks can cover ranking/filtering
      behavior without requiring a live vector database.

## Evaluation

- [ ] Keep the fast smoke set for regression.
- [ ] Split evaluation cases into smoke/dev/final sets.
- [ ] Add broader dev cases for graduate, health and care worker, dependants,
      IHS surcharge, priority service, settlement/ILR, refusals, and misleading
      assumptions.
- [ ] Run Agentic RAG evaluation when local model/vector data are available.
- [ ] Generate/update comparison notes after evaluation.
- [ ] Keep blind human review workflow for final answer-quality evidence.

## Verification Gates

- [ ] `python -m pytest` passes from `apps/backend-python`.
- [ ] Agentic RAG smoke evaluation runs or blocker is documented.
- [ ] Backend docs are readable and current.
- [ ] Python API contract notes are ready for Stage 03 BFF/frontend integration.
- [ ] Residual risks are recorded before Stage 03.

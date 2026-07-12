# Stage 02 Review

Date: 2026-07-12

## Completed Scope

- Rebuilt the Python Agentic RAG workflow around bounded retrieval, evidence review, reflection, citations, and runtime tracing.
- Extended retrieval with dense, BM25, hybrid, reranking, route-aware recovery, and evidence-selection controls.
- Added the Chapter 5 evaluation datasets, frozen-output workflow, scoring, report generation, and model-runtime safeguards.
- Migrated the BFF work into `apps/backend-bff` and aligned frontend integration and documentation for Stage 03.

## Verification

- Passed: `pnpm --filter ./apps/frontend build`.
- Passed: `pnpm --filter ./apps/backend-bff build`.
- Python suite: `314 passed, 2 failed` from `python -m pytest`.

## Residual Findings

- `test_agent_v2_retries_retrieval_once_when_initial_evidence_missing` expects non-zero token usage from the legacy `AgentV2Supervisor` path, but currently receives zero usage.
- `test_govuk_evidence_250_v3_agentic_no_retrieval_slice_is_valid` references a missing `govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl` fixture.

These are not resolved in this checkpoint. Stage 03 should either restore the missing fixture and update the legacy expectation, or retire the obsolete test path after confirming its replacement contract.

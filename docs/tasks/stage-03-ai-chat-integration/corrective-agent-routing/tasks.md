# Stage 03 Corrective Agent Routing Tasks

Overall task: implement bounded, evidence-based corrective routing for Agentic
RAG without weakening the accepted-evidence boundary.

## Current Baseline

- [x] Inspect repository and dirty-worktree state.
- [x] Inspect current Agent v2 graph, contracts, retrieval tools, and tests.
- [x] Define the scoped-retrieval and diagnostic-fallback architecture.
- [x] Create the Stage 03 corrective-routing task documents.

## Contracts and Policies

- [x] Add Retrieval Reflection tool and decision contracts.
- [x] Add validation for evidence-backed suggested topics.
- [x] Preserve the minimal Agent 1 and answer Reflection contracts.

## Graph and Runtime

- [x] Make initial retrieval topic-scoped.
- [x] Add global diagnostic preparation and pass isolation.
- [x] Add Retrieval Reflection and conditional feedback routing.
- [x] Add bounded route retry and state invalidation.
- [x] Preserve bounded retrieval and answer revisions.
- [x] Expose corrective trace fields in the final response.

## Verification Gates

- [x] Contract and validator tests pass.
- [x] Graph routing and retry-budget tests pass.
- [x] Existing Agent v2 focused regression tests pass.
- [x] Residual behavioral and evaluation risks are recorded.

## Verification Record

- Focused workflow suite: `71 passed`.
- Full Python suite: `382 passed, 1 failed`.
- The full-suite failure is unrelated to this stage: the repository does not
  contain `app/evaluation/cases/govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl`,
  which is required by `test_chapter5_dataset_validation.py`.
- A live-model integrated evaluation remains necessary before reporting route
  recovery or retrieval recovery rates in the thesis.

## Live Evaluation Follow-up

- [x] Run all D1 test cases with live retrieval comparison (`80` cases).
- [x] Run all D2 test cases (`140` cases).
- [x] Run the integrated D3 workflow (`80` cases).
- [x] Inspect route errors and corrective-branch activation.
- [ ] Improve evidence-gate detection of topically related but question-irrelevant evidence.
- [ ] Re-run D3 and report route/retrieval recovery rates after that change.

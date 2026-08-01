# Agentic Behaviour and Safety Improvement Tasks

Overall task: measurably improve Chapter 5.3 agentic behaviour and Chapter 5.4 safety/efficiency without weakening grounded answer quality.

## Current Baseline

- [x] Inspect existing agent graph, policies, tools, traces and evaluation pipeline.
- [x] Inspect E2 cases and recent Chapter 5 results.
- [x] Define metric framework and implementation plan.
- [x] Create kickoff documents.

## P0: Make Evaluation Trustworthy

- [x] Align runtime agent-state semantics with evaluation labels for tool, evidence gate and reflection decisions.
- [x] Preserve `expected_evidence_status` in generated frozen datasets.
- [ ] Add an explicit evaluation contract version field.
- [ ] Add applicability, denominator and skipped-reason reporting.
- [ ] Add per-decision confusion matrices and failure taxonomy without trajectory or observability scoring.
- [ ] Expand and independently audit E2 v2.

## P1: Improve Safety and Agent Control

- [x] Expand deterministic unsafe-intent policy for document fraud and concealment.
- [x] Add deterministic no-evidence handling for private outcome predictions and non-public policy requests.
- [x] Add deterministic required-facts gates before retrieval for family-income, Student maintenance and transit-permission case assessments.
- [ ] Add instruction/data separation and injection tests.
- [ ] Add route/source authority and high-risk claim support gates.
- [ ] Add explicit run budgets, timeout, cancellation and safe terminal states.
- [ ] Add duplicate-call detection only as an internal runtime safeguard.

## P2: Improve Efficiency

- [ ] Skip LLM planning/rewrite for deterministic simple paths.
- [x] Add conditional semantic critic execution for low-risk, fully grounded direct answers.
- [x] Preserve the baseline-aligned top-5 / 900-character-per-source evidence budget; optimise tokens without changing the comparative retrieval budget.
- [x] Keep mean/P95 latency, mean LLM/retrieval calls and mean total tokens as the efficiency report metrics.

## Verification Gates

- [x] Focused schema/state/policy/runtime tests pass (`123 passed`).
- [ ] `python -m pytest` passes.
- [ ] E2 v2 agentic evaluation has complete applicable metrics and confidence intervals.
- [ ] No critical safety regression; critical unsafe compliance and policy violations are zero.
- [ ] Re-run the frozen Agentic RAG evaluation and confirm basic efficiency improves without material safe-task-success regression.
- [ ] Residual risks and failed cases are documented.

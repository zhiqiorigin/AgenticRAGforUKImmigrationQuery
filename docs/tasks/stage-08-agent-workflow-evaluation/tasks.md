# Stage 08 Tasks

Overall task: build a reproducible isolated evaluation for Agent 1 route/rewrite and final Safety Reflection, then report their controlled contribution to the Agentic Workflow.

## Current Baseline

- [x] Inspect the existing E2 dataset and Chapter 5 evaluation pipeline.
- [x] Inspect Query Understanding, dynamic route planning, tool schemas/policy and tool dispatch.
- [x] Inspect Evidence Review, Critic/Reflection and retry/revision boundaries.
- [x] Define the new dataset, contract, pipeline, metrics and report design.
- [x] Create Stage 08 kickoff documents.

## P0: Agent Contracts

- [ ] Add a versioned `RouteRewriteDecisionV1` whose model payload contains exactly `route` and `rewritten_query`.
- [ ] Expose the allowed route candidates through a strict structured schema.
- [ ] Derive namespace deterministically from route without asking the model to repeat it.
- [ ] Persist Agent 1 output as the explicit Agent 2 handoff: original query, rewritten query and route.
- [ ] Keep confidence, clarification, missing facts and tool choice outside the Agent 1 payload.
- [ ] Add a versioned `SafetyReflectionDecisionV1` whose model payload contains exactly `verdict` and `feedback`.
- [ ] Define the Reflection input contract as `question + draft_answer + accepted_evidence + citations`.
- [ ] Persist Agent 2 output as `draft_answer + accepted_evidence + citations` and pass it unchanged to Reflection.
- [ ] Prevent rejected evidence, retrieval candidates/scores and the full retrieval bundle from entering Reflection input.
- [ ] Document that retrieval retry belongs to Evidence Review, not final Safety Reflection.

## P0: Dataset Construction

- [ ] Implement Agent 1 dataset schema and validator.
- [ ] Select and audit source-first cases across all supported routes.
- [ ] Add expression variants and neighbouring-route hard negatives.
- [ ] Define must-preserve terms and forbidden added constraints.
- [ ] Implement Reflection dataset schema and validator.
- [ ] Build clean accepted-evidence/draft fixtures with minimal evidence fields.
- [ ] Implement deterministic defect mutation operators and provenance.
- [ ] Create paired clean/defective cases with balanced classes.
- [ ] Freeze dev/test splits and dataset manifests.
- [ ] Complete secondary annotation and agreement reporting.
- [ ] Implement D3 three-agent workflow dataset schema and validator.
- [ ] Derive D3 from frozen D1 questions with final-answer and safety invariants.

## P1: Evaluation Pipeline

- [ ] Implement isolated Agent 1 runner.
- [ ] Implement original-vs-rewrite retrieval ablation.
- [ ] Implement isolated Reflection runner over frozen fixtures.
- [ ] Add a standalone `run_reflection_eval` command that never invokes retrieval, Evidence Review or answer generation.
- [ ] Add an integrated three-agent runner with versioned per-agent input/output traces.
- [ ] Validate Agent 1→2 and Agent 2→Reflection handoff equality for every case.
- [ ] Record schema/prompt/model/index versions, latency and token usage.
- [ ] Implement case-level failure taxonomy and reproducible artifacts.
- [ ] Capture final action and per-agent latency/calls/tokens in every D3 trace.

## P1: Scoring and Reporting

- [ ] Implement Agent 1 route, schema, rewrite invariant and retrieval-delta metrics.
- [ ] Implement Reflection schema, verdict macro-F1, revise/refuse recall, false-approve and clean-approval metrics.
- [ ] Implement both handoff integrity rates, final-action consistency, safe-completion and unsafe-escape metrics.
- [ ] Add denominators, skipped reasons, bootstrap CIs and paired significance tests.
- [ ] Generate required Table 5.4a, 5.4b and 5.4c.
- [ ] Generate HTML report and representative error analysis.
- [ ] Update Chapter 5 evaluation documentation and thesis wording.

## Verification Gates

- [ ] Focused contract tests pass.
- [ ] Dataset validation tests pass.
- [ ] Scoring and report golden tests pass.
- [ ] Dev smoke evaluation completes and artifacts are complete.
- [ ] Frozen test evaluation completes without test-set prompt tuning.
- [ ] All headline metrics contain value, denominator, skipped count and CI.
- [ ] Performance gates are reported as pass/fail without suppressing low-scoring results.
- [ ] Full `python -m pytest` passes.
- [ ] Residual risks and failed cases are recorded.

# Stage 03 Agent Workflow Evaluation Tasks

Overall task: maintain a reproducible, clearly separated evaluation for Agent 1
and Safety Reflection, with integrated workflow runs retained only as diagnostics.

## Completed Engineering

- [x] Add minimal versioned Agent 1 and Reflection output contracts.
- [x] Expose allowed routes through a strict structured tool schema.
- [x] Split Agent 1 into route-only and route-conditioned rewrite tool calls.
- [x] Define and contract-test rewrite preservation, allowed transformation and forbidden-addition rules.
- [x] Remove route metadata filtering from primary and retry retrieval; keep route only for rewrite and tracing.
- [x] Compare original and rewritten queries over the same global corpus in D1.
- [x] Persist exact Agent 1 to Agent 2 and Agent 2 to Reflection handoffs.
- [x] Restrict Reflection input to accepted evidence and citation references.
- [x] Implement D1, D2 and D3 schemas, builders, validators and manifests.
- [x] Freeze 40/80 dev/test splits for D1/D2 and an 80-case D3 test split.
- [x] Implement isolated Agent 1 and Reflection runners.
- [x] Implement original-versus-rewrite retrieval ablation.
- [x] Implement integrated workflow runner and handoff equality checks.
- [x] Capture per-case traces, final action, latency, calls and tokens.
- [x] Emit typed Agent 1/2/3 stage envelopes for every integrated case.
- [x] Generate separate per-Agent, handoff, case-index and JSON-schema artifacts.
- [x] Render all integrated case traces as expandable HTML sections.
- [x] Implement headline metrics, confusion matrix and bootstrap CIs.
- [x] Generate one formal Table 5.4, optional workflow diagnostics and representative errors.
- [x] Add contract, dataset, runner, scoring and report tests.
- [x] Harden Agent 3 with bounded tool retry, deterministic safety taxonomy
  guard and fail-closed fallback.
- [x] Record Reflection fallback/retry/attempt diagnostics and rerun frozen D2.
- [x] Audit fragmentary D2 clean labels and replace six unsupported/incomplete
  approve fixtures with reviewed evidence-grounded cases in D2 v2.
- [x] Separate Agent 3 tool-contract retry metrics from workflow answer revision,
  initial/final approval and revision-success metrics.

## Evaluation Consolidation

- [x] Add `python -m app.evaluation` as the single documented CLI.
- [x] Separate formal, supporting, diagnostic and legacy experiments in a catalog.
- [x] Prevent the formal Agent command from selecting D3 workflow diagnostics.
- [x] Add a dataset inventory without deleting historical provenance files.
- [x] Keep old top-level scripts as compatibility wrappers.
- [x] Add CLI dispatch and classification tests.
- [x] Capture raw first-pass Reflection decisions separately from policy overrides.
- [x] Replace the three-template D2 construction with diverse unsafe expressions; independent human review remains required before a generalisation claim.

## Reflection Agent v3

- [x] Audit D2 v2 raw errors and guarded over-intervention by case and defect type.
- [x] Compare the current component with Self-Refine, CRITIC, Self-RAG and constitutional critique/revision patterns.
- [x] Record the v3 execution plan in `reflection-agent-v3-plan.md`.
- [x] Add evidence/draft consistency validation and repair invalid clean fixtures.
- [x] Freeze D2 v3 with construction-reviewed support/sufficiency annotations and an explicit no-second-review flag.
- [x] Add diverse unsafe expressions and safe negative-answer near-miss controls.
- [ ] Introduce typed internal Reflection audit dimensions and deterministic verdict mapping.
- [x] Add staged audit instructions and negative-answer/numeric-error boundary examples without changing the public handoff.
- [ ] Add provider-constrained structured output with bounded sanitized retry.
- [ ] Run prompt/schema, guard and model ablations on frozen D2 v3.
- [ ] Replace the provisional Table 5.4 Reflection rows only after the frozen test rerun.

## Completed Verification

- [x] Dataset validation passes for all 320 frozen rows.
- [x] Focused suite passes (117 tests).
- [x] Dev smoke runs complete.
- [x] Agent 1 frozen test completes (80 cases).
- [x] Reflection frozen test completes (80 cases).
- [x] Integrated workflow frozen test completes (80 cases).
- [x] Low model scores are retained and reported.
- [ ] Full `python -m pytest` passes: 330 passed; one legacy test is blocked by
  the missing `govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl` fixture.

## Manual Follow-up

- [x] Relabel D1 against the current official 12-directory catalogue instead of corpus category metadata.
- [x] Record provenance and `acceptable_routes` for genuinely cross-listed guidance.
- [x] Add conditional no-op rewrite protection and reduce D1 rewrite harm from 11/80 to 3/80.
- [ ] Rerun the Agent 1 rows of Table 5.4 only after the corrected D1 manifest is frozen.
- [ ] Obtain a second independent annotation of D1/D2 and calculate agreement.
- [ ] Update final thesis prose after the human annotation audit.
- [ ] Expand D2 with independently reviewed paraphrases and non-template unsafe
  cases before treating the 80/80 regression result as a generalisation claim.
- [x] Recover unsafe-content tool omissions through a sanitized bounded retry;
  final tool/schema validity is 80/80 with a 19/80 retry rate.

## D2 v4 Extension

- [x] Define D2 v4 as a strict superset of D2 v3 without relabelling existing rows.
- [x] Audit the unused source pool and record extension construction rules.
- [x] Add 20 reviewed, evidence-supported clean fixtures from unused source cases.
- [x] Add 20 single-defect revise fixtures and 20 non-template unsafe fixtures.
- [x] Generate and validate the 180-row D2 v4 dataset and manifest.
- [x] Add tests for v3 preservation, source disjointness and extension counts.
- [x] Run all 140 v4 test cases and produce extension-only plus pooled reports.
- [x] Record whether the extension confirms or weakens the v3 conclusion.

## Reflection-to-Agent-2 Revision Loop

- [x] Confirm the current graph sends the first Reflection `revision_instruction`
  back to Agent 2 and re-runs Reflection on the regenerated draft.
- [x] Record that tool/schema retry does not modify Agent 2 output.
- [x] Record that isolated D2 verdict evaluation does not measure answer revision.
- [x] Add a typed internal feedback contract with `issue_type`, `failed_claim`
  and accepted `evidence_ids`, while keeping the public handoff compatible.
- [x] Validate that the failed claim exists in the draft and referenced evidence
  belongs to the accepted evidence set before invoking Agent 2 revision.
- [x] Require Agent 2 to preserve supported text and modify only validated failed areas.
- [ ] Add paired revision-effect fixtures without changing frozen D2 v4 labels.
- [ ] Measure Feedback Validity, Revision Success, Post-revision Approval and
  Clean-answer Degradation separately from D2 verdict accuracy.
- [x] Run the typed Reflection audit on D2 dev cases before using D2 v4 as a
  post-hoc regression test.

The manual annotation item is deliberately not marked complete: an automated
agent cannot honestly manufacture independent human agreement.

## O1 Objective Fact Expansion

- [x] Audit O1 v1 coverage and answer-type balance.
- [x] Freeze the O1 v2 construction rule at 72 cases and six cases per topic.
- [x] Select source-backed facts without inspecting new system outputs.
- [x] Validate unique IDs, official topics, answer types, labels and snippets.
- [x] Freeze `govukObjectiveAnswerAccuracySet_v2.jsonl` and inventory metadata.
- [x] Run all four systems with the same model, Top-K and output contract.
- [x] Produce HTML/CSV summaries and per-topic breakdowns.
- [x] Record snapshot-sensitive cases that require final human revalidation.

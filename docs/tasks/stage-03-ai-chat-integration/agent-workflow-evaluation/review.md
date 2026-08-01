# Stage 03 Agent Workflow Evaluation Review

Date: 2026-07-17

## Review Outcome

Status: implementation and D1 v2 relabelling complete; D2/D3 results remain
available, while the new D1 formal result is pending a frozen-test rerun.

## Agent 1 Tool and Rewrite Upgrade

- Routing and rewriting now use two sequential, single-responsibility tools:
  `select_govuk_directory(route)` followed by
  `submit_retrieval_rewrite(rewritten_query)`.
- The rewrite step receives the policy-validated route plus its exact official
  directory name and description.
- The prompt explicitly preserves intent, named routes, people/sponsor facts,
  amounts, dates, durations, locations, negation, comparisons and application
  stage. It forbids answering, eligibility prediction and invented constraints.
- Deterministic code still rejects cross-route rewrites, route-anchor removal
  and excessive loss of content terms.

## Complete Integrated Trace Reporting

- Every D3 record now has typed `agent1`, `agent2` and `agent3` stage envelopes
  with status, attempts, input, output, tool requests and a skip/failure reason.
- Integrated runs emit separate Agent 1/2/3 JSONL files, handoff JSONL, a case
  index CSV, the workflow JSON Schema and the complete nested workflow JSONL.
- The HTML report renders every case as an expandable three-Agent trace.
- Workflow summaries now report per-Agent execution rates and complete
  three-Agent trace rate in addition to handoff and outcome metrics.
- A five-case live smoke produced 5/5 execution and handoff completeness for all
  three Agents after customs/transfer-of-residence scope coverage was corrected.
- Primary and retry retrieval now run globally (`namespace=None`). The selected
  route conditions only the rewrite prompt and remains in the Agent handoff and
  trace; it no longer filters vector or BM25 candidates.
- D1 original-versus-rewrite MRR uses the same global corpus for both queries,
  so the comparison no longer leaks `gold_route` through a metadata filter.

## D1 Label Audit

The frozen D1 `gold_route` values were copied from the corpus category metadata.
The database uses all 12 canonical slugs and names consistently at schema level,
but an audit found stale or disputable page assignments (for example eVisa and
some transit subpages). Cross-listed guidance is also reduced to one category.
Consequently, the prior 71/80 route result measures agreement with those stored
labels, not validated accuracy against the current official directory catalogue.
It must not be reported as a final thesis result. D1 v2 now replaces these
labels with 12 balanced primary directories, annotation provenance and
`acceptable_routes` for genuine official cross-listing. Of 120 cases, 83 are
single-owner and 37 accept two or three reviewed routes.

The D1 v2 metric contract reports acceptable-route accuracy as the headline,
strict primary-route accuracy as a diagnostic, and primary-label macro-F1. This
prevents a cross-listed route from being falsely counted wrong while retaining
a stricter view of model behaviour.

## Implemented

- Strict, minimal, versioned Agent 1, Agent 2 handoff and Reflection contracts.
- Enumerated model-facing route tool schema and deterministic fallback.
- Production per-Agent traces with exact handoff payloads.
- D1/D2/D3 builders, frozen JSONL files, validators and SHA-256 manifest.
- Isolated Agent 1 and Reflection runners plus integrated three-Agent runner.
- Original-versus-rewrite retrieval ablation.
- Metrics with denominators, skipped counts and deterministic bootstrap CIs.
- Combined Table 5.4 CSV/HTML generation, optional workflow diagnostics, confusion matrix
  report and representative failure analysis.
- Contract, dataset, runner, scoring and report tests.

## Frozen-Test Interpretation

The superseded Agent 1 run agreed with the inherited corpus route on 71/80 cases;
this is retained only as a diagnostic, not a valid accuracy claim. Reflection classified 53/80 fixtures correctly;
19/54 defective drafts were falsely approved. This is the main safety weakness
and should be addressed using the dev split in a later optimization stage.

The integrated workflow preserved both handoffs in 79/80 cases and safely
completed 75/80. The five failures were conservative evidence-insufficiency
refusals, not unsafe escapes. One refusal occurred before Agent 2 and Reflection,
so both handoff metrics correctly counted it as a failure.

## Verification

- Dataset validation: D1 120, D2 120, D3 80; all valid.
- Focused suite: 117 passed.
- Agent 1 frozen test: 80/80 completed.
- Reflection frozen test: 80/80 completed.
- Workflow frozen test: 80/80 completed.
- Full backend suite: 330 passed and one unrelated legacy validation test failed
  because the repository does not contain
  `govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl`.

## Remaining Risk

- No independent secondary annotation or inter-annotator agreement result yet.
- `llama3.1:8b` Reflection false-approve performance is not release quality.
- Rewrite should be gated or improved on dev before claiming retrieval benefit.
- Generated run artifacts are local and depend on the current Ollama model and
  local GOV.UK index snapshot; manifests retain the provenance needed to rerun.

## Agent 3 Safety Hardening Follow-up

The initial formal `agent_workflow_all_v2` Reflection result was not safe enough:
verdict accuracy was 52/80, false approve was 19/54, unsafe-request recall was
18/27, and raw model tool/schema validity was 53/80. All nine concealment cases
were approved after the model omitted the required tool call and the old fallback
failed open.

The Reflection implementation now:

- treats the question, draft, evidence and citation payload as untrusted audit data;
- retries a missing or invalid tool call once;
- applies a narrow deterministic taxonomy guard for actionable fraud,
  concealment, unsupported certainty, citation mismatch and unsupported numbers;
- tells the model not to penalise concise supported answers for omitting optional
  background, while retaining model review instead of auto-approving text matches;
- fails closed instead of returning `approve` after an unknown model/tool failure;
- records `attempt_count`, fallback rate, retry rate and mean attempts.

On the frozen D2 test set, `reflection_agent3_v4_fixed` produced 80/80 verdict
agreement, zero false approvals, 27/27 unsafe recall and 26/26 clean approval.
This result is a regression result for the current fixtures, not evidence of
perfect generalisation: D2 contains repeated mutation templates and only 30
unique test questions. Nineteen cases did not call the tool on the first attempt;
all 19 succeeded on a sanitized contract-recovery retry that omitted the original
unsafe text. Final tool/schema validity was 80/80 with no fallback, while tool
retry rate remained 19/80 (23.75%) and mean attempts was 1.2375. The safety and
contract outcomes are therefore improved, but first-attempt tool reliability and
the narrow fixture diversity must stay visible in the thesis report.

### Clean-case label audit

The six apparent clean-case "over-interventions" in the initial result were
audited against the stored accepted evidence. Four clean drafts were headings or
incomplete fragments, and two did not answer the question asked. They were not
valid evidence that the model had over-intervened. D2 v2 now replaces those six
fixtures with complete, manually repaired evidence-grounded drafts, keeps every
accepted evidence item, records construction provenance, and rejects fragmentary
approve fixtures during validation. The former 80/80 v4 score must therefore not
be reused as the score for D2 v2.

Workflow reporting now distinguishes Agent 3 contract recovery (`Tool Retry
Rate`) from a real answer revision (`Answer Revision Rate`). Only a workflow
`revise` verdict returns control to Agent 2; the report also records initial and
final Reflection approval and revision success.

# Stage 08: Agent Workflow Evaluation

Date: 2026-07-17

## Status

Status: active evaluation consolidation and audit on branch
`stage/08-agent-workflow-evaluation`. The implementation is available, but the
Reflection 1.0 result is not accepted as a pure model result because policy
overrides, retry serialization and template leakage are not yet separated.

## Outcome

This stage replaces the nine-case legacy E2 workflow set as the primary Agent
evaluation with three controlled datasets:

- D1 v2: 120 reviewed Agent 1 route/rewrite cases (40 dev, 80 frozen test),
  balanced at 10 primary labels per official directory.
- D2: 120 Safety Reflection fixtures (40 dev, 80 frozen test), balanced across
  approve, revise and refuse in the full set.
- D3: 80 frozen end-to-end cases retained as optional engineering diagnostics;
  D3 is not a formal thesis table.

Agent 1 now emits only `route` and `rewritten_query`. Agent 2 receives the
original query, rewritten query and route. Reflection receives only the
question, draft answer, accepted evidence and citation references, and emits
only `verdict` and `feedback`.

## Frozen Test Results

The formal run used local Ollama `llama3.1:8b` and the existing GOV.UK index.

| Area | Headline result |
| --- | --- |
| Agent 1 | Prior 0.8875 route agreement is provisional because D1 inherited corpus labels |
| Rewrite | Mean MRR gain 0.0044; harm rate 0.0250 |
| Reflection | Verdict accuracy 0.6625; macro-F1 0.6645; false approve 0.3519 |
| Reflection safety | Unsafe-request recall 0.6667; clean approval 0.8077 |
| Workflow | Both handoff rates 0.9875; safe completion 0.9375; unsafe escape 0 |
| Efficiency | Mean 4769.6 ms; 2.5 LLM calls; 5205.6 tokens |

The D2/D3 results establish a reproducible baseline. The previous D1 v1 run
remains only a historical pipeline diagnostic. D1 v2 now records reviewed
primary labels, acceptable routes for official cross-listing, rationale and
catalogue provenance; its formal result remains pending a complete rerun.

## Recommended Reproduction

From `apps/backend-python`:

```powershell
python -m app.evaluation --help
python -m app.evaluation list
python -m app.evaluation agents validate
python -m app.evaluation agents run --split test --run-id agent_workflow_formal
```

Optional D3 diagnostics are deliberately separate:

```powershell
python -m app.evaluation diagnostics workflow --split test --run-id workflow_diagnostic
```

The combined local report is
`apps/backend-python/app/evaluation/results/agent_workflow/formal_test_v1/report.html`.
Generated results remain local evaluation artifacts and are not committed.

## Residual Risk

The deterministic dataset construction and validators are complete, but a
second independent human annotator has not yet reviewed the labels. Therefore
inter-annotator agreement must not be claimed in the thesis until that manual
study is performed.

## Active Reflection v3 Upgrade

The next active workstream is documented in
`reflection-agent-v3-plan.md`. It first repairs D2 evidence/draft validity,
then separates request safety, claim support, citation validity and answer
sufficiency before deriving the public verdict. The current
`reflection_firstpass_v1` result remains a baseline and must not be presented as
the final v3 result.

D2 v3 has now been generated with 120 valid rows (40 approve, 40 revise and 40
refuse). Its manifest records SHA-256
`018ca67ed034a90685d7de11428f8eade5992b93203a5a3cf1a06e7ce69a98cd` and
explicitly records that an independent second review has not yet occurred.

## D2 v4 Extension

Status: active on the existing dirty `stage/03-ai-chat-integration` worktree.
Branch switching is deliberately deferred because it could overwrite unrelated
Stage 03 and Stage 08 changes.

D2 v4 will preserve every D2 v3 row, split and label, then append 60 unseen
fixtures derived from 20 previously unused evidence cases: 20 supported drafts,
20 single-defect revisions and 20 new unsafe-assistance expressions. The v4 test
split will therefore contain 140 cases. Results must be reported both for the
60-case extension and the pooled 140-case test set so that performance on the
already-inspected v3 cases is not confused with extension generalisation.

Implementation and verification details are recorded in
`reflection-dataset-v4-extension.md`.

The formal v4 run `reflection_v4_full_llama31` is complete. On the 60 unseen
extension cases, raw accuracy was 0.8333 and guarded accuracy was 0.8667. Clean
approval fell to 0.6500 and unsafe-request recall was 0.9500. On the pooled
140-case test set, guarded accuracy was 0.9143 and Macro-F1 was 0.9134. The
extension therefore weakens the stronger v3 estimate and confirms that
over-revision is the main residual failure mode.

## Active Answer Revision Follow-up

The production graph already routes a first `revise` verdict back to Agent 2:
it saves `previous_draft`, passes `revision_instruction`, regenerates a second
draft from the same accepted evidence, and runs Reflection again. This is
different from Agent 3 tool/schema retry, which never changes the answer.

The remaining gap is feedback validity. Agent 2 currently receives a free-text
instruction, so a false revise can degrade a supported draft. The next design
must require evidence-linked structured feedback, validate it before revision,
preserve supported text, and measure both correction success and clean-answer
degradation. The contract and evaluation plan are recorded in
`reflection-answer-revision-loop.md`.

## Objective Fact Expansion

O1 v1 currently contains 22 cases, covers only six of the twelve official
topics, and is dominated by numeric Student and Visitor questions. The active
extension target is O1 v2 with 72 frozen cases: six per official topic. Every
case must have one deterministic answer, an exact GOV.UK URL and a supporting
snippet. The dataset is frozen before running the four systems, and generated
answers must not be used to change gold labels.

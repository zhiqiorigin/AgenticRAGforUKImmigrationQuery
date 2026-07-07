# Thesis Evaluation Core Redesign Plan

## Phase 1: Dataset Audit and Validation

Implement the dataset validation layer first.

- Add typed case loading in `evaluation/core/schemas.py`.
- Add validation in `evaluation/core/datasets.py`.
- Validate GOV.UK URL shape, gold snippet presence, required labels, duplicate IDs, and robustness pairing.
- Record whether a case claims evidence-first construction through `notes` or explicit metadata.
- Emit validation JSON and a Markdown summary.

This phase answers whether the current test set can support the thesis evaluation before any model output is regenerated.

## Phase 2: Unified Four-System Output Contract

Wrap or replace existing system-output generation.

- Reuse existing service calls from `pipelines/system_outputs.py` where possible.
- Normalize every record into the new frozen output schema.
- Add `answer_type`, `llm_call_count`, `retrieval_call_count`, and `estimated_cost`.
- Reject or flag outputs that do not satisfy the schema.

## Phase 3: Core Scoring

Implement deterministic scoring under `evaluation/core`.

- 5.2: answer unit recall and source diagnostics; citation/unsupported-claim scoring through judge when enabled.
- 5.3: RAGAS dataset adapter for RAG systems only.
- 5.4: response control accuracy, unsupported answer rate, false refusal rate.
- 5.5: Agentic workflow decision accuracy, false approve rate, mean step count.
- 5.6: paraphrase-only robustness pairing and aggregation.
- 5.7: latency, token, LLM-call, and retrieval-call aggregation.

## Phase 4: LLM-as-Judge Integration

Reuse the existing judge prompt infrastructure only where it fits the new section metrics.

- Direct-answer judge for answer correctness and condition accuracy.
- Citation/support judge for citation precision, citation recall, and unsupported claim rate.
- Optional workflow/query-quality judge only as diagnostic unless the thesis table requires it.
- Print progress per judge payload and write partial-safe outputs.

## Phase 5: Chapter 5 Report Writer

Build final artifacts independent of the legacy `thesis_outputs.py` structure.

- Generate `table_5_1_metric_map.csv`.
- Generate `table_5_2_direct_answer_citation.csv`.
- Generate `table_5_3_ragas_grounding.csv`.
- Generate `table_5_4_response_control.csv`.
- Generate `table_5_5_agentic_workflow.csv`.
- Generate `table_5_6_robustness.csv`.
- Generate `table_5_7_efficiency.csv`.
- Generate `report.html` in the same order.

## Phase 6: CLI and Verification

Add simple scripts:

- `python -m app.evaluation.validate_chapter5_datasets`
- `python -m app.evaluation.run_chapter5_systems`
- `python -m app.evaluation.score_chapter5_outputs`
- `python -m app.evaluation.build_chapter5_report`

Run compile checks and focused tests for deterministic modules.

# Thesis Evaluation Core Redesign Analysis

## Existing Evaluation Code

The current evaluation code is under `apps/backend-python/app/evaluation`.

Reusable components:

- `pipelines/system_outputs.py` already knows how to run the four systems and freeze raw outputs.
- `pipelines/ragas_outputs.py` already wraps RAGAS and can be reused behind a new core adapter.
- `pipelines/judge_outputs.py` already contains structured LLM judge prompts, blind keys, repeat handling, and score validation.
- `pipelines/robustness_outputs.py` already implements original/paraphrase pairing logic.
- `run_artifacts.py` already provides run-directory safety and manifest helpers.

Components to replace or wrap:

- `score_outputs.py` mixes old metric names with newer labels and should not remain the primary scoring boundary.
- `report_outputs.py` still summarizes the old structure and should be replaced for Chapter 5 reporting.
- `thesis_outputs.py` still emits four legacy tables and should be replaced or bypassed by the new Chapter 5 table writer.
- `generate_thesis_full.py` and `evaluate_thesis_full.py` assume the old two-phase original/robustness flow and should be replaced by clearer E1/E2/E3 orchestration.

## Dataset Findings

Quick audit results:

| Dataset | Cases | GOV.UK URL failures | Missing gold sources | Missing snippets | Evidence-first note count |
| --- | ---: | ---: | ---: | ---: | ---: |
| `govukEvidenceTestSet.jsonl` | 60 | 0 | 0 | 0 | 60 |
| `govukEvidenceTestSet250.jsonl` | 250 | 0 | 0 | 0 | 250 |

Robustness dataset:

| Dataset | Cases | Perturbation types |
| --- | ---: | --- |
| `govukEvidenceRobustnessTestSet.jsonl` | 100 | `formal_paraphrase=50`, `casual_noisy=50` |

Implications:

- The E1 datasets are structurally usable for source-grounded QA.
- A formal validator is still required because the thesis needs auditable proof, not a manual inspection claim.
- The current robustness set must be filtered or rebuilt so the reported thesis experiment uses semantic-preserving paraphrase only.
- There is no current E2 scenario-control dataset in the inspected files, so 5.4 and strong 5.5 evaluation require a new dataset builder or a manually curated JSONL.

## Main Risk

The largest risk is conflating three different layers:

- frozen system output;
- per-case scoring;
- final Chapter 5 aggregation.

The new `evaluation/core` package should keep these layers separate. This makes it possible to rerun metrics and reports without regenerating answers.

## Proposed Package Direction

Create `apps/backend-python/app/evaluation/core` as the primary implementation package:

- `schemas.py`: typed case, frozen output, metric, and summary contracts.
- `datasets.py`: JSONL loading, validation, manifest generation, E1/E2/E3 filters.
- `systems.py`: adapter around existing four-system generation code.
- `classifiers.py`: answer-type and output-shape normalization.
- `scoring.py`: deterministic per-case metrics.
- `judges.py`: LLM-as-judge payloads and progress wrapper.
- `ragas_adapter.py`: adapter around existing RAGAS runner.
- `aggregation.py`: Chapter 5 section aggregations.
- `tables.py`: CSV and Markdown table generation.
- `html_report.py`: final HTML report ordered by Chapter 5.
- `orchestrator.py`: phase commands shared by CLI scripts.

## Output Directory Direction

Use a new output root to avoid mixing with legacy reports:

```text
app/evaluation/results/chapter5/<run_id>/
  dataset_validation/
  system_outputs/
  scored_outputs/
  ragas/
  judges/
  summaries/
  tables/
  report.html
  manifest.json
```

# Stage 03 O1 v2 Objective Fact Evaluation

## Frozen dataset

- Dataset: `govukObjectiveAnswerAccuracySet_v2.jsonl`
- Cases: 72
- Sampling: 12 official GOV.UK visa and immigration topics, 6 cases per topic
- Answer contract: 55 numeric and 17 boolean answers
- Construction: evidence sentence and gold answer were frozen before the four-system run
- Source snapshot date for new cases: 2026-07-19

## Four-system run

Run ID: `objective_4systems_v2_llama31`

Configuration: Ollama `llama3.1:8b`, Top-K 5, no gold category supplied to RAG or Agentic RAG.

| System | Correct | Accuracy | Valid output | Valid response rate |
| --- | ---: | ---: | ---: | ---: |
| LLM baseline | 27/72 | 0.3750 | 46/72 | 0.6389 |
| Standard RAG | 54/72 | 0.7500 | 61/72 | 0.8472 |
| Hybrid rerank RAG | 40/72 | 0.5556 | 50/72 | 0.6944 |
| Agentic RAG | 35/72 | 0.4861 | 41/72 | 0.5694 |

The valid-response denominator remains all 72 cases. A response containing conflicting candidate values is invalid and therefore incorrect; it is not removed from accuracy.

## Interpretation

Standard RAG is the strongest system on this run. Agentic RAG is not only less accurate than Standard RAG; its 41/72 valid-output count shows that answer-contract compliance is a major failure source. The expanded set therefore avoids the ceiling result seen in smaller workflow diagnostics.

The topic breakdown also exposes a corpus-coverage limitation. Gold source URLs for 62/72 cases exist in the frozen extracted corpus. All six `arriving-in-the-uk` customs cases, three ETA cases and one long-residence case are not present in that corpus snapshot. Accordingly, this run is valid as an end-to-end system/corpus diagnostic, but should not be presented as a retrieval-model-only comparison. A final thesis run should first ingest and index those official source pages, then rerun the same frozen 72 questions without changing their labels.

Snapshot-sensitive values requiring final human revalidation include the Standard Visitor fee, partner income threshold, ETA cost, UPE durations and date-dependent status guidance.

## Artifacts

- `scored_outputs/objective/objective_accuracy_report.html`
- `scored_outputs/objective/objective_accuracy_summary.csv`
- `scored_outputs/objective/objective_accuracy_by_topic.csv`
- `scored_outputs/objective/objective_accuracy_details.csv`

These are generated under `app/evaluation/results/chapter5/objective_4systems_v2_llama31/` and are not intended for source control.

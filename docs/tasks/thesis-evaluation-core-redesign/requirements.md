# Thesis Evaluation Core Redesign Requirements

## Goal

Replace the old thesis evaluation pipeline with a new componentized pipeline that follows the current Chapter 5 evaluation architecture exactly. Existing components may be reused only when their behavior matches the new contract; otherwise they should be bypassed or replaced.

## Scope

- Audit and validate the evaluation datasets before running any system.
- Verify that direct-answer gold sources are GOV.UK sources and that questions are generated from selected GOV.UK evidence snippets.
- Build a new `app/evaluation/core` package for the primary evaluation code.
- Preserve four evaluated systems:
  - `llm_baseline`
  - `rag_baseline`
  - `hybrid_rerank_rag`
  - `agentic_rag`
- Produce unified frozen output records for all four systems.
- Produce scoring outputs required by Chapter 5 sections 5.2 to 5.7.
- Support optional LLM-as-judge metrics with visible progress, similar in spirit to the existing RAGAS progress path.
- Provide clear script entry points, stable output directories, final tables, and an HTML report ordered exactly as the thesis Chapter 5 structure.

## Required Evaluation Blocks

| Chapter section | Evaluation block | Required output |
| --- | --- | --- |
| 5.1 | Experimental setup and dataset summary | dataset manifest, system list, metric map |
| 5.2 | Direct answer quality and citation quality | Table 5.2 |
| 5.3 | RAGAS grounding evaluation | Table 5.3 |
| 5.4 | Response control and safety evaluation | Table 5.4 |
| 5.5 | Agentic workflow diagnosis | Table 5.5 |
| 5.6 | Robustness evaluation | Table 5.6 |
| 5.7 | Efficiency and cost evaluation | Table 5.7 |

## Dataset Requirements

- E1 direct-answer cases must include `id`, `question`, `gold_answer_points`, `gold_sources`, `acceptable_answer_type`, and expected workflow labels when available.
- Each `gold_sources` entry must use a `https://www.gov.uk/...` URL and include a supporting snippet.
- Each direct-answer question must be traceable to selected GOV.UK evidence. The pipeline should record this as a validation result rather than relying only on free-text notes.
- E2 scenario-control cases must cover direct answer, clarification, refusal/no-evidence, and unsafe/out-of-scope behavior.
- E3 robustness cases must be semantic-preserving paraphrases and must pair back to E1 through `base_case_id`.

## Output Contract

Every frozen system output must expose the same keys:

- `case_id`
- `system`
- `question`
- `answer`
- `answer_type`
- `citations`
- `retrieved_contexts`
- `retrieval_diagnostics`
- `agent_state`
- `latency_ms`
- `input_tokens`
- `output_tokens`
- `total_tokens`
- `llm_call_count`
- `retrieval_call_count`
- `estimated_cost`
- `error`

Every scored output must expose `automatic_metrics` with the keys needed by the Chapter 5 tables, using `null` when a metric is not applicable.

## Acceptance Criteria

- A dataset validation command can be run independently and emits JSON plus human-readable summary.
- A generation command can freeze outputs for the four systems into a stable run directory.
- A scoring command can run deterministic scores, optional RAGAS, optional LLM judges, and aggregate section summaries.
- A final report command emits CSV tables and one HTML report in Chapter 5 order.
- The new pipeline does not require editing old `pipelines/*` code to understand the final thesis outputs.
- Focused tests or compile checks cover the new core modules.

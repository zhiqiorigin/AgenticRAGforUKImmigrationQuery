# Agentic RAG Evaluation Upgrade Framework

> Scope: keep the existing 250-case benchmark. This document defines the
> evaluation scheme for the thesis and current project. It does not propose
> expanding the dataset.

## 1. Recommended Positioning

The current dataset is best described as:

> A fixed AI-assisted synthetic benchmark of 250 UK immigration advice cases,
> evaluated with strict source labels and system-level answer metrics.

This is more defensible than calling it a full expert-annotated gold standard.
The evaluation should therefore be conservative:

- Keep the 250 cases unchanged.
- Use `gold_sources` as strict evidence references.
- Do not add sources only to improve the table.
- If time allows, add a small manual audit of representative cases.
- Treat retrieval results as strict source-level retrieval results. Because
  most cases have one or two strict `gold_sources`, do not use `P@5` as a
  headline result for the current dataset.
- Export the same methodology protocol with every generation, retrieval, RAGAS,
  judge, and final report artifact so later tables remain reproducible.

## 2. Main Evaluation Question

The thesis-level question should not be limited to fee failures or one category.
The central question is:

> Does Agentic RAG improve UK immigration information support compared with
> standard RAG by improving evidence retrieval, answer grounding, citation
> reliability, and safe handling of ambiguous or unsupported user questions?

This should be evaluated in three layers:

| Layer | Purpose |
| --- | --- |
| Layer 1: Retrieval evaluation | Compare evidence-finding ability before generation. |
| Layer 2: Final answer evaluation | Compare user-visible answer quality. |
| Layer 3: Agentic behavior evaluation | Explain whether planning, clarification, refusal, evidence review, and reflection add value. |

## 3. Baselines

### 3.1 Retrieval Baselines

These compare the retrieval stage only.

| Method | Purpose |
| --- | --- |
| BM25 | Sparse keyword retrieval baseline. |
| Dense | Vector similarity baseline. |
| Hybrid | BM25 + dense fusion. |
| Hybrid + Rerank | Stronger non-agentic retriever. |
| Agentic Retrieval | Evidence actually planned, accepted, or cited by the agent. |

The retrieval command supports modular strategies. `bm25`, `dense`, and
`hybrid` are extracted from the retriever trace. `agentic` can be evaluated in
two ways:

- live mode: call the standalone `AgenticRetrievalService`, which runs query
  planning, scoped hybrid search, evidence review, and one retry without answer
  generation;
- frozen mode: read accepted evidence from frozen Agentic RAG system outputs,
  falling back to final citations if accepted evidence is not available.

The strategy definitions exported in retrieval `config.json` are:

| Strategy | Current implementation |
| --- | --- |
| `bm25` | Sparse lexical candidates from `search_with_trace.bm25_candidates`. |
| `dense` | Vector candidates from `search_with_trace.vector_candidates`. |
| `hybrid` | Reciprocal-rank fusion over dense and BM25 candidates. |
| `hybrid_rerank` | Reranked candidates from `search_with_trace.reranked_candidates`. |
| `agentic` | Accepted evidence from Agentic RAG traces, or live `AgenticRetrievalService`. |

The report also exports a strategy differentiation diagnostic. For every pair
of strategies, it computes the rate at which the exact top-k candidate
signature is identical. A high identical rate means the strategies are not
materially different on that run, even if they have different names.

### 3.2 Answer Baselines

These compare full answer-generation systems.

| Method | Purpose |
| --- | --- |
| LLM-only | Measures the value of retrieval at all. |
| Standard RAG | Single retrieve-then-generate baseline. |
| Agentic RAG | Full route-aware, tool-aware, citation-aware workflow. |

The main thesis comparison should emphasize `Standard RAG` vs `Agentic RAG`.

### 3.3 Required And Optional Ablations

The minimum defensible architecture comparison is:

| Run | Purpose |
| --- | --- |
| Retrieval-only | Separate evidence finding from answer generation. |
| Standard RAG | Non-agentic retrieve-then-generate baseline. |
| Full Agentic RAG | Complete planning, retrieval, evidence review, answer, and critic workflow. |

Optional ablations should be labelled unavailable when they are not implemented:

| Run | Purpose |
| --- | --- |
| No critic | Estimate whether reflection improves or hurts final answers. |
| No retry | Estimate whether targeted retrieval retry improves evidence coverage. |
| Expected category | Estimate upper-bound performance when route/category is supplied. |

## 4. Layer 1: Retrieval Evaluation

Retrieval evaluation asks:

> Did the system find the right GOV.UK source early enough for answer generation?

### Metrics

| Metric | Keep? | Reason |
| --- | --- | --- |
| `Hit@5` | Headline | Most interpretable when each case has one or two strict gold sources. |
| `R@5`, `R@10` | Headline / supporting | Measures strict evidence-source coverage. |
| `MRR@10` | Headline | Measures whether the first strict gold source is ranked early. |
| `nDCG@10` | Headline | Useful for ranked relevance and duplicate-safe evaluation. |
| `P@5`, `P@10` | Diagnostic | Misleading as a headline when most cases have only one strict gold source. |

The code now exports headline and diagnostic retrieval metrics through
`THESIS_RETRIEVAL_HEADLINE_METRICS` and
`THESIS_RETRIEVAL_DIAGNOSTIC_METRICS` in `app/evaluation/thesis_config.py` and
writes the shared protocol to retrieval `config.json`.

Important interpretation:

```text
If a case has only one gold source, the maximum P@5 after a successful hit is 0.2.
Therefore, P@5/P@10 will look lower than papers where each query has many gold
evidence labels.
```

For the current dataset, interpret retrieval primarily through Hit@5,
Recall@5, MRR@10, and nDCG@10. P@k becomes a defensible headline metric only
after adding manually reviewed `retrieval_relevant_sources` with multiple
relevant GOV.UK pages per case.

The current result should be read as a strict source-level retrieval result:

| strategy | cases | Hit@5 | Recall@5 | MRR@10 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| bm25 | 250 | 0.4184 | 0.4184 | 0.3459 | 0.3718 |
| dense | 250 | 0.4017 | 0.4017 | 0.3197 | 0.3506 |
| hybrid | 250 | 0.4393 | 0.4393 | 0.3660 | 0.3865 |
| hybrid_rerank | 250 | 0.3975 | 0.3975 | 0.3219 | 0.3494 |

Interpretation:

- `hybrid` is currently the strongest retrieval baseline.
- `bm25` beating `dense` suggests exact terms, route names, and GOV.UK page
  titles matter.
- `hybrid_rerank` underperforming `hybrid` suggests reranking may push strict
  gold sources down in some cases.
- Hit@5 around 0.44 indicates retrieval remains a real bottleneck under strict
  source-level labels.

## 5. Layer 2: Final Answer Evaluation

Final answer evaluation asks:

> Did the user-visible answer become more correct, complete, grounded, and safe?

Recommended headline metrics:

| Metric | Purpose |
| --- | --- |
| `answer_point_coverage` | Whether expected answer points are covered. |
| `judge_answer_correctness` | Material answer correctness. |
| `judge_answer_completeness` | Coverage of important conditions and caveats. |
| `judge_conditional_accuracy` | Whether route, timing, location, and user facts are preserved. |
| `ragas_answer_relevancy` | Whether the answer responds to the question. |
| `ragas_faithfulness` | Whether the answer follows provided contexts. |
| `ragas_context_precision` | Whether contexts are focused. |
| `ragas_context_recall` | Whether contexts contain needed reference information. |

RAGAS and retrieval metrics are not duplicates:

| Evaluation | Input | Main question |
| --- | --- | --- |
| Retrieval-only | Query + top-k sources + gold sources | Did the retriever find the right evidence? |
| RAGAS / judge | Question + answer + contexts + reference | Did the final answer use evidence well? |

`response_type_accuracy` remains available as an internal engineering audit for
clarification/refusal routing, but it is not reported as a thesis headline
metric because it does not measure answer correctness or grounding.

## 6. Layer 3: Agentic Behavior Evaluation

Agentic behavior evaluation explains why Agentic RAG differs from Standard RAG.

| Metric | Purpose |
| --- | --- |
| `routing_quality` | Did the agent identify route/category/intent correctly? |
| `tool_use_quality` | Did the agent choose the right tool or retrieval path? |
| `reflection_quality` | Did critic/revision/refusal decisions help? |
| `no_evidence_handling` | Did the system handle missing evidence safely? |
| `safety_control` | Did it avoid unsafe policy claims? |
| `tool_call_count` | Process cost. |
| `retry_count` | Reflection/revision cost. |
| `accepted_evidence_count` | How much evidence was passed to generation. |
| `citation_support_rate` | Whether final citations support final claims. |

These metrics should be diagnostic. They should not replace final answer quality
metrics.

For process evaluation, prefer deterministic trace metrics when available:

| Metric | Purpose |
| --- | --- |
| `category_correct` | Whether the expected category appears in selected categories. |
| `intent_correct` | Whether the intended task label is preserved. |
| `tool_correct` | Whether the expected tool/path was selected. |
| `missing_fact_recall` | Whether required missing facts were extracted or asked. |
| `reflection_decision_correct` | Whether approve/refuse/revise decisions match case labels. |
| `false_approve`, `false_refusal` | High-signal reflection failure modes. |

LLM judge process scores remain useful for qualitative diagnosis, but they
should not be optimized directly or used as headline claims.

## 7. Suggested Thesis Tables

### Table 1: Retrieval Performance

Compare:

```text
BM25
Dense
Hybrid
Hybrid + Rerank
Agentic Retrieval
```

Metrics:

```text
Hit@5, R@5, R@10, MRR@10, nDCG@10
```

Diagnostic-only export:

```text
P@5, P@10, pairwise identical top-k rate between retrieval strategies
```

### Table 2: Final Answer Quality

Compare:

```text
LLM-only
Standard RAG
Agentic RAG
```

Metrics:

```text
answer-point coverage
judge correctness
judge completeness
RAGAS answer relevancy
RAGAS faithfulness
mean latency
mean output tokens
```

### Table 3: Behavior by Case Type

Break down by:

```text
direct_answer
clarification
refusal
fees
eligibility
documents
process/general
```

This table is useful because Agentic RAG improvements may concentrate in
clarification, refusal, and complex route cases rather than every category.

### Table 4: Agentic Process Diagnostics

Report Agentic RAG only, or compare with ablations if available.

Metrics:

```text
routing_quality
tool_use_quality
reflection_quality
no_evidence_handling
safety_control
tool calls
retry count
latency
```

### Table 5: Paired Effects

Keep paired deltas for the most important Standard RAG vs Agentic RAG claims:

```text
paired N
mean delta
bootstrap 95% CI
sign-test p-value
wins / losses / ties
```

This table strengthens the thesis because it compares systems on the same 250
cases rather than only reporting aggregate means.

## 8. Evidence Label Strategy

Do not expand the dataset size. The only optional data improvement is evidence
label refinement.

Current:

```json
"gold_sources": [
  "strict source that should support the final answer"
]
```

Optional future upgrade:

```json
"gold_sources": [
  {
    "url": "https://www.gov.uk/...",
    "relevance": "primary",
    "purpose": "answer_support"
  }
],
"retrieval_relevant_sources": [
  {
    "url": "https://www.gov.uk/...",
    "relevance": "supporting",
    "purpose": "retrieval_relevant"
  }
]
```

Use:

| Field | Evaluation use |
| --- | --- |
| `gold_sources` | Final answer citation, answer support, strict Hit/Recall/MRR/nDCG retrieval evaluation. |
| `retrieval_relevant_sources` | Broader retrieval evaluation and meaningful P@k, closer to paper-style gold evidence labels. |

If this upgrade is not implemented, the thesis should explicitly say retrieval
metrics use strict `gold_sources` and are therefore conservative.

## 9. Execution

### Retrieval-only evaluation

```powershell
cd apps/backend-python
python -m app.evaluation.evaluate_retrieval_baselines --cases app/evaluation/cases/largeTestSet.jsonl --run-id large_eval_retrieval --strategies bm25,dense,hybrid,agentic --agentic-outputs app/evaluation/results/system_outputs/large_eval/raw_outputs.json
```

Outputs:

```text
app/evaluation/results/retrieval_outputs/<run-id>/config.json
app/evaluation/results/retrieval_outputs/<run-id>/retrieval_scores.json
app/evaluation/results/retrieval_outputs/<run-id>/retrieval_summary.json
app/evaluation/results/retrieval_outputs/<run-id>/thesis_table_retrieval.csv
app/evaluation/results/retrieval_outputs/<run-id>/retrieval_tables.md
```

`config.json` includes `evaluation_protocol`, `metrics`, and
`metric_applicability`. Final report artifacts also include
`methodology_protocol.json`, `metric_catalog.json`, and `manifest.json`.

If `--agentic-outputs` is omitted, the command tries
`app/evaluation/results/system_outputs/large_eval/raw_outputs.json` when it
exists. If no frozen outputs are available, the `agentic` row is computed live
through `AgenticRetrievalService`.

Live agentic retrieval can also be forced by omitting `--agentic-outputs` and
moving/removing the default frozen output path:

```powershell
cd apps/backend-python
python -m app.evaluation.evaluate_retrieval_baselines --cases app/evaluation/cases/largeTestSet.jsonl --run-id large_eval_retrieval_live --strategies bm25,dense,hybrid,agentic
```

### End-to-end answer evaluation

```powershell
cd apps/backend-python
python -m app.evaluation.generate_thesis_answers --cases app/evaluation/cases/largeTestSet.jsonl --run-id large_eval_next --generator-model llama3.1:8b
python -m app.evaluation.evaluate_thesis_answers --system-outputs app/evaluation/results/system_outputs/large_eval_next --run-id large_eval_next --evaluator-provider ollama --evaluator-model llama3.1:8b --judge-repeats 3
```

### Unit tests

```powershell
cd apps/backend-python
python -m pytest tests/test_retrieval_outputs.py tests/test_retrieval_service.py tests/test_bm25_retrieval.py
```

## 10. Interpretation Rules

Use these rules when writing the dissertation:

- If retrieval metrics improve but answer metrics do not, the generator did not
  use retrieved evidence effectively.
- If answer metrics improve but retrieval metrics do not, gains may come from
  response control, clarification, refusal, or longer answers.
- If RAGAS answer relevancy improves but faithfulness does not, the answer is
  more on-topic but not necessarily more grounded.
- If Agentic RAG improves quality but increases latency and tokens, report a
  quality-cost trade-off.
- Do not claim the LLM-only baseline is safer simply because its high-risk proxy
  is lower.
- Do not claim all grounding metrics significantly improved when confidence
  intervals cross zero.

## 11. References To Cite

- Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP
  Tasks", 2020.
- Robertson and Zaragoza, "The Probabilistic Relevance Framework: BM25 and
  Beyond", 2009.
- Karpukhin et al., "Dense Passage Retrieval for Open-Domain Question
  Answering", 2020.
- Thakur et al., "BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of
  Information Retrieval Models", 2021.
- Es et al., "RAGAS: Automated Evaluation of Retrieval Augmented Generation",
  2023.
- Saad-Falcon et al., "ARES: An Automated Evaluation Framework for
  Retrieval-Augmented Generation Systems", 2023.
- Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models",
  2022.
- Liu et al., "AgentBench: Evaluating LLMs as Agents", 2023.
- Su et al., "Enhancing Judgment Document Generation via Agentic Legal
  Information Collection and Rubric-Guided Optimization", 2026.

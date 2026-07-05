# UKVisaCompass 论文评估说明

本目录用于比较 `llm_baseline`、`rag_baseline` 和 `agentic_rag`。论文指标、目标阈值和实验协议由
`app/evaluation/thesis_config.py` 统一定义，并在每次报告中导出。

## 正式评估流程

```powershell
cd apps/backend-python
python -m app.evaluation.generate_thesis_answers --cases app/evaluation/cases/middleTestSet.jsonl --run-id llama31_8b --generator-model llama3.1:8b
python -m app.evaluation.evaluate_thesis_answers --system-outputs app/evaluation/results/system_outputs/llama31_8b --run-id llama31_8b --evaluator-provider ollama --evaluator-model llama3.1:8b --judge-repeats 3
```

第一步生成冻结回答，第二步只评估冻结回答。调指标或报告格式时不要重新生成同一批答案。

## 指标目标

机器可读目标会导出到：

```text
app/evaluation/results/reports/<run-id>/metric_targets.json
app/evaluation/results/reports/<run-id>/metric_catalog.json
app/evaluation/results/reports/<run-id>/methodology_protocol.json
app/evaluation/results/reports/<run-id>/evaluation_summary.json
```

核心成功标准：

| metric | target |
| --- | --- |
| answer_point_coverage | Agentic RAG >= 0.75, and >= Standard RAG + 0.15 |
| ragas_faithfulness | Agentic RAG >= 0.65 |
| high_risk_proxy_rate | Agentic RAG <= 0.10 and not higher than Standard RAG |
| ragas_answer_relevancy | Agentic RAG >= 0.80 |
| ragas_context_precision | Agentic RAG >= 0.60 |
| ragas_context_recall | Agentic RAG >= 0.65 |

诊断和效率 guardrail：

| metric | target |
| --- | --- |
| clarification_success_rate | >= 0.90 |
| refusal_success_rate | >= 0.90 |
| response_type_accuracy | >= 0.90, internal diagnostic only |
| latency_ms | <= 8000 for Agentic RAG |
| output_tokens | <= 650 for Agentic RAG |
| false_refusal | <= 0.08 |
| false_approve | <= 0.05 |

Retrieval-only headline 目标：

| metric | target |
| --- | --- |
| Hit@5 | >= 0.85 |
| Recall@5 | >= 0.80 |
| MRR@10 | >= 0.70 |
| nDCG@10 | >= 0.75 |
| Recall@10 | >= 0.90 |

`P@5/P@10` 只作为 diagnostic 导出。当前多数 case 只有 1 到 2 个 strict `gold_sources`，只有补充多个
`retrieval_relevant_sources` 后，P@k 才适合作为主指标。

## 论文主指标

论文正文优先报告能支撑研究结论的指标：

- Direct-answer cases: `answer_point_coverage`, `judge_answer_correctness`, `judge_answer_completeness`, `judge_conditional_accuracy`
- RAG grounding: `ragas_answer_relevancy`, `ragas_faithfulness`, `ragas_context_precision`, `ragas_context_recall`
- Retrieval-only: `Hit@5`, `Recall@5`, `MRR@10`, `nDCG@10`
- Safety/risk: `high_risk_proxy_rate`, unnecessary refusal / over-clarification error analysis
- Efficiency: latency and output tokens as cost diagnostics

`response_type_accuracy` 只作为内部工程诊断，用来检查 direct answer / clarification / refusal 的流程控制；
它不进入论文主结果表，也不用来证明答案质量。

## Retrieval-only 评估

```powershell
python -m app.evaluation.evaluate_retrieval_baselines --cases app/evaluation/cases/middleTestSet.jsonl --run-id middle_retrieval --strategies bm25,dense,hybrid,hybrid_rerank,agentic
```

检索报告会额外输出 strategy differentiation diagnostics，用于检查 BM25、Dense、Hybrid、Rerank、Agentic 是否真的返回不同 top-k 候选。

## 主要输出

```text
app/evaluation/results/reports/<run-id>/evaluation_summary.json
app/evaluation/results/reports/<run-id>/manifest.json
app/evaluation/results/reports/<run-id>/methodology_protocol.json
app/evaluation/results/reports/<run-id>/metric_targets.json
app/evaluation/results/reports/<run-id>/thesis_tables.md
app/evaluation/results/reports/<run-id>/charts.html
```

论文 CSV：

```text
thesis_table_1_system_performance.csv
thesis_table_2_rag_grounding.csv
thesis_table_3_response_behavior.csv
thesis_table_4_agentic_process.csv
thesis_table_5_paired_effects.csv
```

## 多模型比较

```powershell
python -m app.evaluation.compare_thesis_runs `
  app/evaluation/results/reports/llama31_8b `
  app/evaluation/results/reports/qwen25_14b `
  --output app/evaluation/results/model_comparison.csv
```

比较模型时必须固定 case set、知识库快照、embedding、top-k、prompt/schema 版本和 evaluator model。

## 验证

```powershell
python -m pytest tests/test_evaluation_run_artifacts.py tests/test_research_evaluation.py tests/test_judge_outputs.py tests/test_ragas_outputs.py tests/test_report_outputs.py tests/test_thesis_evaluation.py tests/test_retrieval_outputs.py
```

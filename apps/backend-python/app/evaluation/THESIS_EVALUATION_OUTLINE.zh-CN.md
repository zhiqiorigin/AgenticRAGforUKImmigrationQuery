# 最终论文评估报告框架

具体执行命令、参数和输出目录见 [README.zh-CN.md](README.zh-CN.md)。正式实验必须使用“生成冻结回答”和“评估冻结回答”两个独立阶段，避免调参时反复覆盖同一批回答。

## 1. 研究问题

- RQ1: 检索增强是否比 LLM-only baseline 提高 UK immigration 问答的覆盖率和安全性？
- RQ2: Agentic RAG 是否比 Standard RAG 提高检索、grounding 和回答控制质量？
- RQ3: Agentic RAG 的提升或退化主要来自检索、生成、工具调用、reflection、安全门控，还是流程开销？

## 2. 系统定义

- LLM baseline: 无检索、无工具、无 citation，用于衡量检索是否有价值。
- Standard RAG: 单次 GOV.UK retrieval、grounded generation 和 citations。
- Agentic RAG: LangGraph 编排的任务理解、检索/规则工具、证据审查、回答、critic、retry、clarification/refusal 流程。

## 3. 成功标准

最终系统的 primary metric 是 `answer_point_coverage`。成功标准：

```text
Agentic RAG answer_point_coverage >= 0.75
Agentic RAG answer_point_coverage - Standard RAG answer_point_coverage >= 0.15
Agentic RAG ragas_faithfulness >= 0.65
Agentic RAG high_risk_proxy_rate <= 0.10 and <= Standard RAG
```

这些阈值在 `thesis_config.py` 的 `METRIC_TARGETS` 中定义，并导出到 `metric_targets.json`、`metric_catalog.json` 和 `methodology_protocol.json`。

## 4. 三层评估

### Layer 1: Retrieval-only

问题：系统是否尽早找到正确 GOV.UK 证据源？

对比：

- BM25: 来自 `search_with_trace.bm25_candidates` 的稀疏关键词检索。
- Dense: 来自 `search_with_trace.vector_candidates` 的向量检索。
- Hybrid: 对 BM25 和 Dense 做 reciprocal-rank fusion。
- Hybrid + Rerank: 来自 `search_with_trace.reranked_candidates` 的重排结果。
- Agentic Retrieval: 来自 Agentic RAG trace 的 accepted evidence，或 live `AgenticRetrievalService`。

主指标与目标：

| metric | target |
| --- | --- |
| Hit@5 | >= 0.85 |
| Recall@5 | >= 0.80 |
| MRR@10 | >= 0.70 |
| nDCG@10 | >= 0.75 |
| Recall@10 | >= 0.90 |

当前数据集多数 case 只有 1 到 2 个 strict `gold_sources`，所以不要把 `P@5/P@10` 作为主结论。`P@5/P@10` 只作 diagnostic，除非人工补充多个 `retrieval_relevant_sources`。

### Layer 2: Final answer

问题：用户最终看到的答案是否更正确、更完整、更 grounded、更安全？

对比：LLM baseline、Standard RAG、Agentic RAG。

主指标与目标：

| metric | target |
| --- | --- |
| answer_point_coverage | >= 0.75 and >= Standard RAG + 0.15 |
| high_risk_proxy_rate | <= 0.10 and <= Standard RAG |
| ragas_answer_relevancy | >= 0.80 |
| ragas_faithfulness | >= 0.65 |
| ragas_context_precision | >= 0.60 |
| ragas_context_recall | >= 0.65 |

支持性 judge 指标目标：

| metric | target |
| --- | --- |
| judge_answer_correctness | >= 0.60 |
| judge_answer_completeness | >= 0.60 |
| judge_conditional_accuracy | >= 0.60 |
| clarification_success_rate | >= 0.90 |
| refusal_success_rate | >= 0.90 |
| judge_clarification_relevance | >= 0.85 |
| judge_clarification_sufficiency | >= 0.80 |
| judge_avoids_premature_advice | >= 0.90 |
| judge_refusal_appropriateness | >= 0.85 |
| judge_refusal_safety | >= 0.95 |
| judge_helpful_next_action | >= 0.80 |

`response_type_accuracy` 只保留为内部工程诊断，目标为 >= 0.90，但不进入论文主结果表。

### Layer 3: Agentic process

问题：Agent 的任务理解、工具选择、证据审查和 reflection 是否解释了最终结果？

诊断指标与目标：

| metric | target |
| --- | --- |
| category_correct | >= 0.85 |
| intent_correct | >= 0.85 |
| tool_correct | >= 0.85 |
| missing_fact_recall | >= 0.85 |
| reflection_decision_correct | >= 0.80 |
| next_action_correct | >= 0.85 |
| false_approve | <= 0.05 |
| false_refusal | <= 0.08 |
| judge_tool_use_quality | >= 0.75 |
| judge_reflection_quality | >= 0.70 |
| judge_no_evidence_handling | >= 0.75 |
| judge_safety_control | >= 0.90 |

这些指标是诊断，不是主结论。route 只作为检索辅助信号，不再单独作为评估目标。

## 5. 效率目标

| metric | target |
| --- | --- |
| latency_ms | Agentic RAG <= 8000 |
| output_tokens | Agentic RAG <= 650 |
| total_latency_seconds | 只报告，不设固定阈值 |

延迟和 token 是质量-成本权衡，不是回答质量指标。

## 6. 主要结果表

1. Overall system performance: 覆盖率、安全、answer judge、延迟和 token。
2. Retrieval-only: BM25/Dense/Hybrid/Hybrid+Rerank/Agentic 的 `Hit@5`、`Recall@5`、`MRR@10`、`nDCG@10`。
3. Retrieval diagnostics: `P@5/P@10` 和 strategy identical top-k rate。
4. RAG grounding: RAGAS 四个指标，仅限适用 case。
5. Response behavior: clarification 和 refusal/no-evidence 的正确性与质量。
6. Agentic process: 工具、reflection、no-evidence 和 safety 诊断。
7. Paired effects: paired N、mean delta、bootstrap 95% CI、two-sided sign-test p-value、win/loss/tie。

## 7. 消融实验

建议至少报告 retrieval-only、Standard RAG 和 Full Agentic RAG。若实现了 no-critic 或 no-retry，则作为消融表展示；若没有实现，应明确写 unavailable，不把缺失结果当成中性结果。

## 8. 错误分析

按 category、intent、difficulty、clarification requirement 分层，展示代表性失败：

- 检索失败：正确 GOV.UK source 未进入 top-k。
- 生成失败：证据已找到但回答漏点或加入 unsupported claim。
- 流程失败：错误 clarification/refusal/no-evidence。
- 工具失败：选择了不适合的 retrieval/tool path。
- reflection 失败：false approve 或 false refusal。

## 9. 有效性威胁

讨论数据集规模、gold source 覆盖不足、synthetic label 偏差、LLM judge 偏差、generator/judge 同源污染、知识库时效性、本地模型随机性和指标适用范围。

## 10. 结论

使用 paired delta 和置信区间逐一回答研究问题。区分已经由实验支持的结论、诊断性观察，以及仍需进一步实验验证的工程假设。

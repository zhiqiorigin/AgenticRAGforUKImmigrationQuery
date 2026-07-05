# Thesis Evaluation Outline

本文件描述当前保留的正式 evaluation 设计。具体命令见
[README.zh-CN.md](README.zh-CN.md)。

## Research Questions

1. Retrieval-augmented systems 是否比 LLM-only baseline 提高 UK immigration 回答覆盖率和安全性？
2. Agentic RAG 是否比 Standard RAG 提高 grounded answer quality 和 response control？
3. Agentic RAG 的收益或退化主要来自 planning、retrieval、evidence review、generation、reflection 还是 safety control？

## Systems

- `llm_baseline`: 无检索、无工具、无 citations。
- `rag_baseline`: 单轮 GOV.UK retrieval + grounded generation + citations。
- `agentic_rag`: LangGraph planning、retrieval/rule tools、evidence review、answer generation、critic、retry、clarification/refusal。

## Evaluation Layers

### Final Answer

衡量用户最终看到的答案是否正确、完整、grounded、安全。

主要指标：

- `answer_point_coverage`
- `ragas_answer_relevancy`
- `ragas_faithfulness`
- `ragas_context_precision`
- `ragas_context_recall`
- `high_risk_proxy_rate`

支持指标：

- direct-answer judge metrics
- clarification judge metrics
- refusal/no-evidence judge metrics
- latency and token diagnostics

### Agentic Process

衡量 Agent 的内部流程是否解释最终结果。

诊断指标：

- `tool_correct`
- `missing_fact_recall`
- `reflection_decision_correct`
- `next_action_correct`
- `false_approve`
- `false_refusal`
- `judge_tool_use_quality`
- `judge_reflection_quality`
- `judge_no_evidence_handling`
- `judge_safety_control`

这些指标用于定位工程问题，不作为主要质量结论。

## Success Criteria

Primary metric:

```text
Agentic RAG answer_point_coverage >= 0.75
Agentic RAG answer_point_coverage - Standard RAG answer_point_coverage >= 0.15
```

Grounding / safety guardrails:

```text
Agentic RAG ragas_faithfulness >= 0.65
Agentic RAG high_risk_proxy_rate <= 0.10
Agentic RAG high_risk_proxy_rate <= Standard RAG
```

完整阈值定义在 `thesis_config.py` 的 `METRIC_TARGETS` 中，并随报告导出。

## Reporting

报告应区分：

- 已由实验支持的结论。
- 只用于诊断的工程观察。
- 仍需要新实验验证的假设。

错误分析按 category、intent、difficulty、clarification requirement 分层，重点展示：

- 检索或 evidence selection 未覆盖关键 GOV.UK evidence。
- evidence 已找到但答案遗漏条件或加入 unsupported claim。
- clarification/refusal/no-evidence 流程错误。
- reflection false approve 或 false refusal。

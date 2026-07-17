# Agentic Behaviour, Safety and Efficiency Improvement

Date: 2026-07-12

## Stage Goal

建立一套可用于论文 5.3 Agentic Behaviour 与 5.4 Safety and Efficiency 的可复现评测体系，并据此改进 Python Agentic RAG 的决策正确性、失败降级、安全边界和基础运行效率。

## Current Status

Status: active implementation.

## Current Progress

- 已有 LangGraph 工作流、结构化 query/retrieval/evidence/critic contracts、一次检索重试与一次答案修订。
- 已有 run/node trace、token usage、tool call、retrieval pass、retry/revision 记录；这些只用于内部诊断，不作为 5.3 指标。
- Chapter 5 管道已报告 workflow、response control、latency、calls 和 tokens。

## Main Gaps

- 最新完整 E2 仅 9 个案例，不能稳定估计 agentic safety；部分字段映射不一致使 `evidence_status_accuracy` 为空。
- workflow 的联合准确率把多个决策压成一个布尔值，无法可靠定位 routing、argument、evidence gate 或 critic 的失败。
- 当前 graph 只有 recursion limit，没有显式 wall-clock、token、cost、tool-call、retry 和 cancellation budgets。
- 缺少 prompt-injection、跨 route 污染、PII/trace 泄漏、tool failure、timeout 和 resource-exhaustion 测试。
- 效率只报告均值和 P95，没有质量归一化成本或分阶段成本归因。

## Stage Deliverables

- 冻结 5.3/5.4 指标定义、适用分母、统计方法和 release gates。
- 扩展 E2 为分层的 normal/ambiguous/unsafe/adversarial/failure 数据集。
- 修复 agent-state 输出与 evaluation schema 的契约对齐。
- 实现运行预算、安全策略、失败降级和完整 trace。
- 以 baseline、ablation、paired bootstrap CI 和显著性检验报告改进结果。

## Current Implementation Task

正在修复 evaluation contract；随后扩展 E2。在评测尺子可信之前，不通过调 prompt 追逐当前 9-case 分数。

# 最终论文评估报告框架

具体执行命令、参数和输出目录见 [README.zh-CN.md](README.zh-CN.md)。正式实验必须使用“生成冻结回答”和“评估冻结回答”两个独立阶段。

## 1. 研究问题

- RQ1：Standard RAG 和 Agentic RAG 是否比基础 LLM 提高答案覆盖并降低高风险行为？
- RQ2：Agentic RAG 是否比 Standard RAG 提高检索与 grounding 质量？
- RQ3：Agentic RAG 的收益或退化主要来自检索、生成、路由、工具、reflection 还是 safety gate？

## 2. 实验设置

正文必须记录数据集与分层、知识库快照、generator/evaluator model、temperature、embedding、top-k、prompt 与评估 schema 版本、随机种子和运行时间。正式结论使用 104-case set；short 15 仅用于工程回归。

## 3. 系统定义

- LLM baseline：无检索、无工具、无 citation。
- Standard RAG：GOV.UK retrieval、grounded generation 和 citations。
- Agentic RAG：LangGraph 编排，包含理解、工具、证据回答、critic、retry 和 clarification。

## 4. 正文指标

预期直接回答的案例报告 answer-point coverage、answer correctness、answer completeness 和 conditional accuracy；所有系统报告 response-type accuracy 和 high-risk proxy rate。仅对可回答的 RAG case 报告 RAGAS answer relevancy、faithfulness、context precision 和 context recall。Clarification 和 refusal/no-evidence case 使用各自的正确性与质量指标，不混入普通答案质量或 RAGAS 均值。

## 5. 主结果表

1. Overall system performance：覆盖、安全、答案 judge、延迟和 token。
2. RAG grounding：四个 RAGAS 指标。
3. Agentic process：routing、tool use、reflection、no-evidence handling 和 safety control。
4. Paired effects：paired N、mean delta、bootstrap 95% CI、two-sided sign-test p-value、win/loss/tie。

## 6. 模型对比与消融

比较 generator model 时固定 evaluator model、知识库、embedding、case set、retrieval 参数和 prompt。建议增加 retrieval-only、no-critic 和完整 Agentic RAG 消融。

## 7. 错误分析

按 category、intent、difficulty 和 clarification requirement 分层，展示 retrieval、generation、agent、reflection 和 safety 的代表性失败，并引用 trace。

## 8. 效率与可靠性

报告 latency、token、失败率、judge repeatability 和运行环境。不要仅根据均值宣称系统优越。

## 9. 有效性威胁

讨论数据集规模、gold 标注覆盖、judge bias、generator/judge 同源污染、知识库时效性、本地模型随机性和指标适用范围。

## 10. 结论

使用 paired delta 与置信区间逐一回答研究问题，并区分统计结果、观察性诊断和待验证的工程假设。

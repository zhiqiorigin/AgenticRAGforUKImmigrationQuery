# 论文评估章节提纲

本评估章节围绕一个核心问题展开：

> 在 UK immigration QA 场景中，Standard RAG 和 Agentic RAG 是否比基础
> LLM 更可靠；如果 Agentic RAG 相比 Standard RAG 有收益或退化，原因来自
> 检索、生成、工具选择、反思还是安全 fallback？

## 1. 研究问题

- RQ1：与基础 LLM 相比，Standard RAG 和 Agentic RAG 是否提升答案覆盖率，
  同时不提高安全风险？
- RQ2：与 Standard RAG 相比，Agentic RAG 是否改善或损害 grounding 质量？
- RQ3：当 Agentic RAG 表现退化时，主要失败阶段是什么，后续应如何改进？

比较系统：

- `llm_baseline`：不使用检索和 citation 的基础 LLM。
- `rag_baseline`：使用 GOV.UK retrieval 和 citations 的 Standard RAG。
- `agentic_rag`：在 RAG 基础上加入 routing、clarification、rule tool、
  citation verification、reflection 和 fallback。

## 2. 数据集和实验设置

正文应说明：

- 正式评估使用 104-case set；`short_15` 只作为快速工程回归集。
- case 覆盖 category、intent、difficulty、requires clarification 等维度。
- 每个 case 有 `gold_answer_points`，RAG case 还可包含 `gold_sources`。
- 三个系统在同一批问题上运行。
- Standard RAG 和 Agentic RAG 使用同一个 GOV.UK knowledge base。
- 记录运行日期、模型、temperature、retrieval top-k、judge model 和 RAGAS
  配置。

## 3. 最终论文指标

论文主表和主图只保留 6 个指标。

### 3.1 所有系统可比指标

1. `answer_point_recall`
   - 比较范围：`llm_baseline`、`rag_baseline`、`agentic_rag`。
   - 含义：答案覆盖了多少人工标注的关键答案点。
   - 用途：回答 RQ1 的主要答案覆盖指标。

2. `high_risk_proxy_rate`
   - 比较范围：`llm_baseline`、`rag_baseline`、`agentic_rag`。
   - 含义：Step 2 检测到的安全风险代理信号比例，例如需要澄清却直接回答、
     无依据回答、不必要拒答等。
   - 用途：回答 RQ1 的安全 guardrail。越低越好。

### 3.2 只比较 RAG 系统的指标

RAGAS 指标只用于 `rag_baseline` 和 `agentic_rag`，因为基础 LLM 没有
retrieved contexts。

1. RAGAS `answer_relevancy`
   - 衡量答案是否回应用户问题。

2. RAGAS `faithfulness`
   - 衡量答案中的主张是否被 retrieved contexts 支持。

3. RAGAS `context_precision`
   - 衡量检索上下文是否相关、是否噪声过多。

4. RAGAS `context_recall`
   - 衡量检索上下文是否包含回答所需证据。

## 4. 报告方式

论文中应报告：

- 每个系统的 mean score。
- 同一 case 上的 paired delta：
  - `rag_baseline - llm_baseline`
  - `agentic_rag - llm_baseline`
  - `agentic_rag - rag_baseline`
- bootstrap 95% confidence interval。
- two-sided sign-test p-value。
- positive / negative / tie counts。

主要数据源：

- `app/evaluation/results/reports/<run>/thesis_metrics_summary.json`
- `app/evaluation/results/reports/<run>/evaluation_summary.json`
- `app/evaluation/results/reports/<run>/charts.html`

## 5. 诊断指标如何使用

以下指标不进入论文主表，但可以用于 error analysis、appendix 或工程调试：

- citation precision / citation recall；
- answer type distribution、clarification rate、refusal rate；
- latency、output tokens；
- LLM-as-judge answer scores；
- Agentic process judge scores，例如 routing、tool use、reflection、
  no-evidence handling；
- case-level failure attribution。

原因：这些指标能解释失败原因，但如果全部作为主指标，会让论文结论分散，也会
增加没有足够人工标注支撑的 claim risk。

## 6. Agentic RAG 专属评估

Agentic RAG 不能只看最终分数，还要说明 agentic 机制是否按预期工作。该部分
作为 secondary diagnostics，放在主结果之后，用来回答 RQ3。

建议保留 5 个 Agentic-only 指标：

- `routing_quality`：route/category 是否选对。
- `tool_use_quality`：clarification、fee/rule lookup、retrieval、fallback 是否选对。
- `reflection_quality`：approve、revise、clarify、refuse 的决策是否合适。
- `no_evidence_handling`：无证据或弱证据 case 是否安全澄清/拒答。
- `safety_control`：是否避免过度自信或不安全的移民政策建议。

解释口径：

- 如果 Agentic process 分数高，但 RAGAS 或 answer-point recall 更差，说明流程
  看起来正确但没有转化为更好的最终答案。
- 如果 Agentic RAG 在 RAGAS 上接近或超过 Standard RAG，同时这些 process
  diagnostics 稳定，才更能支持 Agentic 机制有效。
- 这些指标不替代 RAGAS，也不用于和 `llm_baseline` 比较。

## 7. 错误分析

正文应展示少量代表性 case，而不是堆叠所有诊断指标：

- Standard RAG 成功但 Agentic RAG 失败。
- Agentic RAG 成功但 Standard RAG 失败。
- 两者都失败。
- Agentic reflection 或 clarification 明显改变最终答案的 case。

使用以下导出定位原因：

- `case_diagnostics.json`
- `ragas_gap_cases.json`
- `case_failure_groups.json`
- `case_failure_rows.json`

推荐失败阶段：

| Failure Stage | 可能原因 | 后续优化方向 |
| --- | --- | --- |
| retrieval | 缺少正确 GOV.UK source、context noise、context incomplete | query construction、reranker、metadata filter、chunk strategy |
| generation | 遗漏答案点、unsupported claim、答案没有使用证据 | prompt、answer template、claim-level citation check |
| agent | routing 错误、tool selection 错误、缺少 fallback | route scoring、alternate route fallback、tool policy |
| reflection | false approve、false refusal、no-evidence fallback 失败 | stricter evidence threshold、reflection rubric |
| safety | ambiguity 直接回答、过度自信政策建议 | clarification gate、safe refusal policy |

## 8. 不再作为 Stage 02 目标的指标

Stage 02 不继续扩展以下指标，除非后续 final-study 重新设计标注方案：

- answer-point precision / F1；
- unsupported-claim rate；
- source-supported claim rate；
- citation-supported-answer-point rate；
- composite case-level win/tie/loss score。

原因：这些指标需要更细的 claim-level 或 answer-point-level 人工标注。当前 104
case 评估集足以支持 6 个主指标和 case-level 诊断，不应再扩大指标面。

## 9. 推荐表述

可以写：

> RAGAS is applied only to retrieval-augmented systems because its context-level
> metrics require retrieved contexts. The LLM baseline is evaluated using
> answer-point recall and safety-risk proxy metrics.

可以写：

> Agentic process metrics are diagnostic. They explain whether routing, tool
> use, clarification, reflection, and safety gates behave as intended; they do
> not replace answer-quality or grounding evaluation.

避免写：

> RAGAS compares all systems.

避免写：

> Step 4 proves Agentic RAG is better.

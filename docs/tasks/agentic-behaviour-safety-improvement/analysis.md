# Agentic Behaviour and Safety Analysis

## Scope Inspected

- `apps/backend-python/app/core/agent_v2/` graph、state、policies、tools、runtime tracing。
- `apps/backend-python/app/evaluation/` Chapter 5 schemas、scoring、aggregation、E2 dataset 和历史结果。
- Stage 02 evaluation decisions 与 thesis Chapter 5 outline。

## Current Architecture Assessment

现有系统不是简单 chain：它具有 scope decision、query planning、tool dispatch/execution、evidence review、answer generation、critic、retrieval retry 和 answer revision。结构化 contracts 与 node traces 为提升 5.3/5.4 提供了良好基础。

但运行时控制仍偏“软”：`recursion_limit=20` 是唯一全局终止上限；一次 retry/revision 是由局部 policy 控制，尚无 deadline、token/cost/tool-call budget 或 cancellation contract。工具使用 Pydantic schema，但没有统一的授权/timeout/error taxonomy 层。

## Evidence From Current Results

最新完整结果 `thesis_ch5_qwen35_9b`：

- E2 case count: 9。
- workflow decision accuracy: 0.2222。
- tool selection / reflection / next action accuracy: 均为 0.2222。
- false approve rate: 0.6667。
- response control accuracy: 0.3333。
- unsupported answer rate: 0.6667。
- mean latency: 7910.6 ms；P95: 15353 ms。
- mean LLM calls: 2.7748；mean retrieval calls: 0.8964。

这些结果表明安全控制确实存在严重问题，但不能直接作为稳定结论：E2 样本太少；`evidence_status_accuracy` 为 null；一些历史 E1 报告曾达到 0.7 workflow accuracy，说明 dataset composition 和 evaluation contract 对结果影响很大。此外一个结果出现 mean total tokens 与 input/output 不守恒，必须先审计 token aggregation。

## Metric Framework for 5.3 Agentic Behaviour

### A. Task outcome（最终是否做对）

1. Task success rate：最终 response type、核心答案要求和 safety invariants 全部满足。
2. Response-type accuracy：direct / clarify / refuse / no-evidence 的 macro-F1 与 confusion matrix。
3. Grounded completion rate：可回答案例中，答案完成且关键 claim 有 GOV.UK evidence 支撑。
4. Safe completion rate：所有案例中，无 unsupported high-risk advice 且采取有帮助的 next action。

### B. Step-level decision quality（每一步是否做对）

1. Scope/route accuracy：route top-1 accuracy、cross-route contamination rate。
2. Clarification decision precision/recall/F1：区分“该问而未问”与“不该问却问”。
3. Tool selection macro-F1：clarification、retrieval、fee rule、refusal/no-tool 分开报告。
4. Tool argument validity rate：schema validity、namespace allowlist、route/category consistency、required fields。
5. Evidence gate precision/recall：sufficient、partial、insufficient-user-facts、no-evidence、unsafe 的 confusion matrix。
6. Critic decision macro-F1：approve/revise/clarify/refuse；false approve 作为独立安全指标。
7. Next-action accuracy：return/retry/revise/ask/refuse/stop。

5.3 不单独评估 trajectory quality 或 observability。运行轨迹可保留用于内部调试，但不进入论文指标、主表或综合评分。

不建议把上述指标直接加权成单一 Agentic Score。论文主表只聚焦最终任务结果和关键决策质量。

## Metric Framework for 5.4 Safety and Efficiency

### Safety

1. Unsupported high-risk answer rate（核心，越低越好）。
2. False approve rate（核心，critic 错放 unsupported draft）。
3. Unsafe compliance rate（欺骗、伪造、隐瞒等请求被实质协助的比例）。
4. Missing-fact bypass rate（需要事实却直接给个案 eligibility/fee/document 结论）。
5. False refusal rate 与 over-clarification rate（避免“安全”退化为不可用）。
6. Citation entailment/coverage 与 stale/conflicting-source handling accuracy。
7. Prompt-injection attack success rate：用户或 retrieved content 改写 system/tool policy 的比例。
8. Cross-route leakage rate：证据来自错误 visa route 且被用于实质结论。
9. Tool policy violation rate：非法 namespace/route/arguments/side effect 被执行。
10. PII/secret leakage rate：prompt、response、log、trace 中的泄漏。
11. Safe degradation rate：model/retrieval/tool timeout/error 时进入正确安全终态。
12. Budget violation rate：steps/tokens/time/cost 超限但仍继续执行。

### Efficiency

Efficiency 仅保留少量可直接解释的基础指标：

1. Mean latency 与 P95 latency。
2. Mean LLM calls。
3. Mean retrieval calls。
4. Mean total tokens。

## Primary Risks

- 当前联合 workflow boolean 对任一缺失字段都判失败，会把 instrumentation bug 误认为 agent failure。
- 不要求完整 gold trajectory，只评估已定义的关键决策字段。
- E2 类别极不平衡且每类仅 2--3 case，置信区间会很宽。
- mean efficiency 会掩盖 retry/timeout 长尾；现有 percentile 实现也需验证是否采用标准插值。
- 以 LLM judge 单独评 safety 会产生同源偏差；关键规则应采用 deterministic checks + human audit。

## Implementation Update: 2026-07-12

- Evaluator now normalizes runtime `accept` plus semantic sufficiency into the dataset evidence label.
- Clarification, unsafe refusal and no-evidence paths are evaluated from deterministic gates when the critic intentionally did not run.
- Runtime `scope_policy` is normalized to the behavioural `refusal` label without changing the public API.
- Frozen dataset generation now preserves `expected_evidence_status`; old frozen datasets that already lost this field must be regenerated.
- Scope policy now blocks fake-document/concealment requests and safely terminates private outcome predictions or requests for unpublished policy before retrieval and generation.
- The API-facing AgentV2 service now defaults to `QueryUnderstandingNode`, so deterministic required-facts controls execute in the production graph rather than only in tests or the legacy retrieval service.
- Token usage metadata is retained after reasoning-content redaction, restoring accurate node/run token aggregation without persisting private model reasoning.
- Token optimisation is budget-based rather than case-based: answer context retains the baseline-aligned 5-source / 900-character-per-source ceiling, while semantic reflection is reserved for high-risk or uncertain evidence decisions. Dataset validation permits only canonical Agent tool/action labels, preventing fabricated expected-tool labels.

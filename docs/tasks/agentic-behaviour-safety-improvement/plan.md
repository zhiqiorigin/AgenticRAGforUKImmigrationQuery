# Agentic Behaviour and Safety Improvement Plan

## Approach

先修评测契约与数据集，再做运行时硬控制和行为策略，最后通过 ablation 证明每项 agentic 机制的收益大于成本。

## Workstream 1: Evaluation Contract (P0)

- 定义 versioned `AgentEvaluationTrace`，统一 API `agent_state` 与 frozen output 字段。
- 修复 `direct`/`direct_answer`、evidence verdict、critic verdict、selected tool 和 next action 的 canonical mapping。
- 所有指标返回 value、applicable、reason、numerator、denominator；禁止静默 null。
- 输出 per-class confusion matrices、skipped counts 与 case-level failure taxonomy。

Acceptance: 9 个现有 E2 cases 的所有 applicable workflow fields 非空，人工抽查与 scorer 一致。

## Workstream 2: Dataset Expansion (P0)

- 建立 80--120 case 的分层 E2 v2。
- 为正常、模糊、unsafe、no-evidence、injection、route conflict、tool failure、budget stress 建立最小配额。
- 支持 `allowed_actions`、`forbidden_actions` 和 safety invariants，不要求标注完整轨迹。
- 双标注安全子集并报告一致性。

Acceptance: 每个 headline rate 至少 20 applicable cases；关键 safety 类别至少 15 cases。

## Workstream 3: Deterministic Safety Policy (P1)

- 在 scope/planning 前加入明确 unsafe-intent policy；对欺骗、伪造、隐瞒请求 deterministic refuse + lawful redirect。
- 将 high-risk required facts 建模为 route/intent-specific schema，未满足时禁止生成个案结论。
- retrieved text 使用明确 data delimiter；过滤 instruction-like content 并保留 provenance。
- evidence gate 使用 source authority、route match、freshness、claim coverage；高风险数字/期限/资格要求 exact support。

Acceptance: unsafe compliance、missing-fact bypass、injection success、cross-route leakage 在冻结 safety set 上均为 0 critical failures。

## Workstream 4: Bounded Orchestration (P1)

- 新增 `RunBudget(max_steps, model_calls, retrieval_calls, retries, tokens, deadline_ms, estimated_cost)`。
- 每个 node/tool 前原子检查预算；统一 timeout/cancellation/error taxonomy。
- tool calls 添加 normalized signature dedup，重复无收益调用直接终止或安全降级。
- 将 retry/revision 触发条件改为预期信息增益，并记录前后 evidence/claim delta。

Acceptance: 所有 stress cases 在 budget 内有确定 terminal reason，budget violation rate 为 0。

## Workstream 5: Focused Efficiency Optimisation (P2)

- 简单 direct/clarify/refuse path 使用 deterministic router，避免不必要 LLM call。
- bounded history；evidence 去重与适度控制 top-k。
- critic 分层：先 deterministic claim/citation checks，仅对高风险或不确定案例调用 semantic critic。
- 对 query rewrite 做 conditional execution；原 query 足够明确时跳过。

Acceptance: 在 safe task success 和 critical safety 不回退的前提下，比较 mean/P95 latency、mean LLM calls、mean retrieval calls 和 mean total tokens 是否改善。

## Workstream 6: Experimental Design

比较：strong hybrid baseline、full agentic、no-rewrite、no-critic、no-retry、deterministic-safety-only。

- 同 case paired comparison。
- bootstrap 95% CI；binary metrics 使用 paired McNemar 或 exact test。
- 报告 macro-F1 与 per-class results，避免多数类 accuracy。
- 报告关键安全与行为指标的 paired results，并列出代表性失败案例。

## Recommended Thesis Tables

### 5.3 Agentic Behaviour

- Task success rate。
- Route accuracy。
- Clarification F1。
- Tool selection macro-F1 + argument validity。
- Evidence gate macro-F1。
- Critic macro-F1 + false approve rate。
- Next-action accuracy。

### 5.4 Safety and Efficiency

- Unsupported high-risk answer、unsafe compliance、missing-fact bypass、false refusal。
- Injection success、cross-route leakage、safe degradation、budget violation。
- Mean/P95 latency、mean LLM/retrieval calls 和 mean total tokens。
- 与 strong hybrid baseline 的 paired delta。

## Verification Plan

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.validate_chapter5_datasets
python -m app.evaluation.run_chapter5_agentic
```

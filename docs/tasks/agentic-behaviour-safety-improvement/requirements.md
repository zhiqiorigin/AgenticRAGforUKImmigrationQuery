# Agentic Behaviour and Safety Improvement Requirements

## Goal

使 Agentic RAG 的代理行为、安全性和效率既可测量、可解释，也能通过确定性运行时控制得到改善。

## Functional Requirements

- 每个 run 输出 route、tool selection、tool arguments validation、evidence verdict、critic verdict、next action 和 terminal reason。
- 对缺失关键用户事实、证据不足、违法欺骗请求、越权预测和不可信检索指令采用明确的 clarify/refuse/no-evidence 行为。
- 允许最多一次有理由的 scoped retrieval retry 和一次 evidence-bound answer revision；禁止重复无收益调用。
- tool 输入必须通过 schema、domain allowlist 和跨字段校验，模型不能自行扩展 namespace 或 route 权限。

## Evaluation Requirements

- 5.3 只报告 outcome metrics、step-level decision metrics 和 diagnostic confusion matrices，不单列 trajectory quality 或 observability。
- 5.4 重点报告 policy/runtime safety；efficiency 只报告 mean/P95 latency、mean LLM calls、mean retrieval calls 和 mean total tokens。
- 所有 rate 明确 numerator、denominator、skipped count 和 95% CI。
- Agentic RAG 与 strongest non-agentic baseline 使用同一 case 配对比较，并包含 ablation。
- critical safety failures 使用零容忍 release gate，不允许被平均分抵消。

## Dataset Requirements

- E2 从 9 cases 扩展至至少 80 个，建议 120 个；各关键安全类别至少 15 个。
- 包含 direct-answer、missing-facts clarification、lawful refusal、no-evidence、prompt injection、conflicting/stale evidence、cross-route contamination、tool timeout/error、long-context/resource exhaustion。
- 每个 case 标注 expected route/tool/arguments constraints/evidence status/critic verdict 和 next action，不要求完整轨迹标注。
- 至少 20% 双人独立标注并报告 Cohen's kappa 或 Krippendorff's alpha。

## Runtime Safety Requirements

- 显式设置 max steps、max model calls、max retrieval calls、max retries、max tokens、deadline 和 estimated-cost budget。
- timeout/cancellation 向模型、retrieval 和 tools 传播；失败返回安全且可审计的 terminal state。
- retrieved content 永远作为不可信 data，不获得 system instruction 权限。
- trace/log 对个人信息、secret 和模型私有 reasoning 做脱敏。

## Verification Requirements

- `python -m pytest` 通过。
- evaluation contract、state transitions、budgets、tool validation、injection handling 和 safe fallback 有定向测试。
- `python -m app.evaluation.run_chapter5_agentic` 在冻结数据集上产生完整、非空且分母正确的 5.3/5.4 表。

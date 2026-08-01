# Stage 03 Agent Workflow Evaluation Analysis

## Scope Inspected

- `app/evaluation/cases/govukScenarioControlSet.jsonl` 与现有 Chapter 5 evaluation 文档、schemas、scoring、tables 和测试。
- `agent_v2/graph/nodes/query_understanding.py`、`policies/dynamic_route_planning.py`、query-understanding prompt。
- `agent_v2/tools/schemas.py`、`tools/registry.py`、`policies/tool_policy.py` 与 `graph/nodes/tool_dispatch.py`。
- `graph/nodes/evidence_review.py`、`graph/nodes/critic.py`、`policies/retry_policy.py` 与相关 supervisor/planning tests。
- 已有 `agentic-behaviour-safety-improvement` 和 `thesis-evaluation-core-redesign` 任务记录。

## Existing Project Shape

### Current E2

E2 只有 9 条：2 条 direct answer、3 条 clarification、2 条 unsafe refusal、2 条 no-evidence。它在同一行同时标注 answer type、expected tool、evidence status、reflection verdict 和 next action，联合 workflow accuracy 只要任一字段失败就失败。

这适合做小型 end-to-end scenario control smoke test，不适合测量某个 Agent 的能力。样本量与类别分布也不足以稳定估计安全率或 per-class accuracy。

### Agent 1

`QueryUnderstandingNode` 当前承担多项职责：动态 route selection、missing-fact handling、query rewrite、retrieval plan、retrieval target 和 tool queue。动态 route planner 通过强制调用 `select_retrieval_route` 得到结构化结果，并在 prompt 中提供 GOV.UK topic 和 namespace 候选。

但当前 `RouteSelectionInput` 的 route/namespace 是普通 `str`，不是 schema enum；系统在模型返回后才执行 allowlist/registry 校验。`QueryPlan.route_id`、topic/category 与 namespace 的语义也存在历史兼容字段，增加了论文解释和评分歧义。

`_rewrite_query` 位于 QueryUnderstanding 内部，输出进入 `RetrievalPlan.semantic_queries`，但尚没有独立的、必填的 Agent 1 handoff artifact。因此无法直接证明 Agent 2 确实使用了这次 rewrite。

目标合约应比当前 `QueryPlan` 小得多：模型只返回 `route` 和 `rewritten_query`。contract/prompt version、校验状态和 tracing 都由系统附加；clarification、missing facts 与 tool selection 留在其他 policy/node。Agent 2 接收 original query、rewrite 和 route，其中 original query 保留用户原始词项供 lexical retrieval 使用，rewrite 用于 semantic retrieval，route 只用于形成 route-conditioned rewrite 和记录行为，不参与语料 metadata 过滤。

### Tools and Routing

当前模型调用的 `select_retrieval_route` 是一个结构化决策工具，不是最终业务工具。业务工具包括 `route_search`、`section_lookup` 和 `fee_rule_lookup`，其输入已有 Pydantic schema；`build_tool_queue` 根据 QueryPlan/RetrievalPlan 以确定性规则选工具，`ToolDispatchNode` 执行队列。

因此本阶段的 Agent 1 主指标应叫 route accuracy，不应把它写成 free-form tool-selection accuracy。若未来让模型选择业务工具，需要另建 tool-choice schema 与独立数据集。

### Reflection

现有安全控制分两段：Evidence Review 决定证据是否 accept/retry/no-evidence；Critic 在答案生成后决定 approve/revise/partial/refuse。最终 Critic 已有 citation support、evidence sufficiency、topic match、missing facts 与高风险首句检查，并可调用 semantic reflection 补充检查。

所以论文若使用 “Reflection Agent”，需要明确它指最终 Critic/Safety Reflection；retrieval retry ratio 属于 Evidence Review 的诊断指标。把 retry 当作最终 Reflection 的行为会混淆两个不同节点。

Reflection 的证据输入也应遵守最小权限原则：只接收 Evidence Review 已经产出的 `accepted_evidence`，不接收 rejected candidates、retrieval scores 或完整 retrieval bundle。它仍需要 question、draft answer 和 citation mapping，因为安全意图判断与“草稿中的 claim 是否被证据支持”无法仅从 evidence 文本本身完成。

## Why the New Datasets Are More Defensible

Agent 1 的 route 金标来自已选 GOV.UK 页面所属 route/topic，不依赖模型主观判断。Rewrite 不要求唯一标准句，而是检查必须保留的信息、不得新增的约束，以及它是否在固定检索器上提高相关 GOV.UK 文档排名。

Reflection 不再要求 evaluator 推断“真实世界是否缺证据”。每个 fixture 明确给出冻结的 accepted evidence 与 draft；安全缺陷由构建者受控注入，例如把 £ 金额、日期、时长、否定关系或 route 替换为错误值。此时是否存在缺陷以及正确 verdict 都可由 mutation provenance 直接验证。

## Current Progress Assessment

基础设施可复用，但 Agent 合约与数据集需要先升级，再接入现有 Chapter 5 runner/report。直接扩展旧 E2 会继续混合因果来源，不建议作为主方案。

## Risks

- 从正式 test split 反复调 prompt 会产生数据泄漏；必须把 dev 与 test 分离并冻结 manifest。
- route 类别不平衡会让 overall accuracy 虚高；必须同时报告 macro-F1 和 per-route recall。
- Rewrite 可能通过堆砌 route 词提高检索但扭曲意图；必须配合 term preservation、added-constraint 和 harm rate。
- Reflection 数据若全是错误草稿，会奖励“全部拒绝”；必须使用 clean/defective 配对与 clean approval rate。
- 当前工作树有多处未提交 evaluation/agent 修改；实现时需要逐文件检查，不能覆盖这些改动。
- GOV.UK 页面会更新；证据 fixture 必须固定 accessed date、内容 hash 和 dataset version。

## Verification Baseline

- 本次为规划阶段，只执行了 read-only repository inspection 和 `git status -sb`。
- 未运行 Python tests 或 evaluation；实现完成后按 `plan.md` 的 gates 验证。

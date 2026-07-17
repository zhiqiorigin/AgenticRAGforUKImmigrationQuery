# Stage 08: Agent Workflow Evaluation

Date: 2026-07-17

## Stage Goal

为论文中的 Agentic Workflow 建立一套可复现、可归因的单 Agent 评估：单独测试第一个 Query Planning Agent 的 route 与 query rewrite 输出，以及最后一个 Safety Reflection Agent 对不安全或无依据草稿的拦截与修订能力，再用受控消融实验说明两个 Agent 对完整 workflow 的贡献。

## Current Status

Status: plan finalized; ready for implementation after worktree/branch handling is agreed.

## Branch

建议后续在 `stage/08-agent-workflow-evaluation` 实施。当前工作树位于 `stage-03-ai-chat-integration` 且含有未提交修改，本次 kickoff 不切换分支，也不覆盖现有 E2 或用户改动。

## Current Progress

- 已有 `QueryUnderstandingNode`、动态 route planning、query rewrite、检索计划和确定性 tool policy。
- 已有 Evidence Review、Critic/Reflection、一次检索重试和一次答案修订机制。
- 已有 Chapter 5 evaluation 的 dataset validation、runner、scoring、aggregation、CSV/HTML report 基础设施。
- 现有 E2 `govukScenarioControlSet.jsonl` 只有 9 条，并混合 direct answer、clarification、unsafe refusal 与 no-evidence 场景。

## Main Gaps

- Agent 1 没有一个稳定、独立、强制包含 route 与 rewritten query 的输出合约；其职责还混合了缺失事实检查、检索计划与工具队列构造。
- 当前 route tool schema 使用普通字符串字段并在返回后校验，虽然 prompt 提供候选 route，但 JSON Schema 本身没有把候选值约束为枚举。
- 模型选择的是 GOV.UK route/topic，不是业务工具；`route_search`、`section_lookup`、`fee_rule_lookup` 目前由确定性 policy 选择。论文和指标必须明确区分二者。
- 当前 E2 无法分别估计 route accuracy、rewrite utility、reflection safety recall 或 false approve rate。
- Reflection 的输入没有冻结为可复现的 `(question, draft, accepted evidence, citations)` 测试夹具，失败可能来自检索、生成或评估标签，而不一定来自 Reflection。

## Stage Deliverables

- 两个版本化 Agent I/O 合约；Agent 1 模型输出仅含 `route` 和 `rewritten_query`，Agent 2 handoff 为 `original_query + rewritten_query + route`。
- 三套新数据集：D1 Agent 1 route/rewrite、D2 Reflection safety replay、D3 three-agent workflow；旧 E2 只保留为 legacy smoke set。
- 数据集生成、人工审核、校验、执行、评分、聚合、消融和报告的完整管道。
- 单元、合约、fixture、smoke 和 full evaluation 测试。
- 论文 Table 5.4a、5.4b、5.4c，以及 case-level error analysis 和运行 provenance。

## Next Stage

完成本阶段后，再根据 frozen baseline 的失败类别升级 prompt、schema 或安全规则；不得使用正式 test split 反复调参。

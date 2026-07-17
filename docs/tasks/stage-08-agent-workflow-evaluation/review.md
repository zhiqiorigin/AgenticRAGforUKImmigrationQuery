# Stage 08 Plan Review

Date: 2026-07-17

## Review Outcome

Status: plan finalized and ready for implementation after worktree/branch handling is agreed.

用户确认的最终任务是：实现并运行新的 Agent evaluation pipeline，最终产出 Agent 1、Safety Reflection 和三 Agent workflow 的既定指标与论文表格。

## Required Execution Order

1. 处理当前 dirty worktree 与实施分支，避免覆盖已有 Agent/evaluation 修改。
2. 实现 Agent 1、Agent 2 handoff、Reflection 的最小 typed contracts。
3. 实现版本化 per-agent trace envelope 与 handoff validators。
4. 构建、审核并冻结 D1、D2、D3 datasets 和 manifests。
5. 实现 Agent 1 isolated runner 与 original/rewrite retrieval ablation。
6. 实现 Reflection isolated replay runner。
7. 实现三 Agent integrated runner。
8. 实现 `metrics.md` 中的 deterministic scorers、CI、aggregation 和 failure taxonomy。
9. 生成 Table 5.4a、5.4b、5.4c、HTML report 和 case-level error analysis。
10. 运行 focused tests、dev smoke、frozen test evaluation 和 full pytest。
11. 将实际低分如实写入论文；性能改进属于后续优化阶段，不回写正式 test split 调参。

## Review Corrections Applied

- 增加 D3 three-agent workflow dataset；不再假设 D1/D2 足以覆盖 integrated metrics。
- Table 5.4c 从 optional 改为 required。
- 固定最终 headline metrics 和公式。
- 明确 Final Action 是 consistency/orchestration 指标，避免把它误写成 Reflection semantic accuracy。
- 将 engineering completion 与 model performance gates 分开。
- 保留旧 E2 作为 legacy smoke set，不作为本任务正式结论。

## Current Blocker Before Coding

当前分支为 `stage-03-ai-chat-integration`，且 Agent、retrieval、evaluation 与 tests 有多处未提交修改。Stage 08 文档本身也是 untracked。开始编码前必须决定是在当前 dirty branch 延续，还是先由用户整理/保存现有工作后切换到 `stage/08-agent-workflow-evaluation`。

## Definition of Done

- 三套 frozen datasets 可验证并具有 manifests。
- 三个 runner 可复现运行并保存完整 artifacts。
- 三张论文表和 error analysis 均由代码生成。
- 所有最终指标都有明确分母、skipped reasons 和 CI。
- 低分不会被隐藏；performance gate failure 会被明确报告。
- focused/full tests 的结果和残余风险被记录。

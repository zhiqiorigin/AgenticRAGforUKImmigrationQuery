# Stage 02 Backend Rebuild

状态：进行中。核心架构已完成，但 `apps/backend-python/app/evaluation/results/reports/short_15/` 显示 RAG 与 Agentic RAG 效果仍不理想，因此当前主线是基于 evaluation result 继续提升系统。

## 目标

Stage 02 聚焦 `apps/backend-python`，目标是完成论文阶段可验证的两代理 Agentic RAG 后端：

```text
Policy Evidence Agent -> Reflection Agent -> revise / clarify / refuse / return
```

本阶段不做 Python-BFF 或前端集成；这些留给后续 Stage。

## 当前保留文件

- `README.md`：Stage 02 入口和文档索引。
- `tasks.md`：总任务清单，完成项已合并为阶段性概述。
- `system-improvement-tasks.md`：当前仍活跃的系统质量改进任务。
- `evaluation-metrics-decision.md`：论文评估指标和诊断指标口径。

已删除或合并的旧文件包括审计记录、历史 checkpoint、旧评估计划、上传说明、归档指针和 `gaps/`。这些文件的必要信息已合并进当前保留文件。

## 已完成概述

- 完成 Stage 02 范围收敛：只做 Python 后端 Agentic RAG，BFF 和前端集成后移。
- 完成两代理架构落地：Policy Evidence Agent 负责状态、规划、工具策略和证据准备；Reflection Agent 负责结构化验证。
- 完成 bounded revise loop：最多 revise 一次，避免开放式 agent debate。
- 保持 `AgentService` 作为 API-facing compatibility layer，内部行为拆到组件化 agent modules。
- 完成 `AgentState`、`CandidateAnswer`、`EvidencePack` 和 reflection verdict 等内部契约。
- 完成 fee/rule、retrieval、citation、reflection、no-evidence fallback 等关键路径的测试补强。
- 完成 `POST /api/chat/agentic` 的轻量 API notes，供 Stage 03 Python-BFF 集成使用。
- 完成评估指标口径冻结：区分论文 headline metrics、Agentic diagnostic metrics 和工程诊断指标。

## 当前主线

当前任务必须从 evaluation result 出发，而不是只做架构整理：

- 先看 `short_15/evaluation_report.md`、`evaluation_summary.json`、`case_failure_groups.json` 和 `ragas_gap_cases.json`。
- 优先提升 Agentic RAG 的 RAGAS faithfulness、context recall、answer relevancy 和 citation support。
- 同时降低 Standard RAG 的 high-risk proxy、低引用精度和不必要拒答问题。
- 保持 Agentic RAG 当前较好的安全性：不要为了提分生成无 GOV.UK 支撑的直接答案。

新增任务不要再拆成大量散文件。优先更新：

1. `tasks.md`：总体任务、长期 deferred work、结构化分块和评估覆盖。
2. `system-improvement-tasks.md`：短期系统质量修复、fast-set 复跑和 Agentic RAG 质量补强。
3. `evaluation-metrics-decision.md`：只有评估指标口径改变时才更新。

## 验证记录

最近记录的后端验证：

```powershell
cd apps/backend-python
python -m pytest --basetemp F:\code\Memora\.tmp\pytest
```

最近记录结果：`162 passed`。

当前主要参考结果：`short_15`。

- `rag_baseline` answer-point recall: `0.8222`
- `rag_baseline` high-risk proxy rate: `0.1333`
- `rag_baseline` RAGAS faithfulness: `0.7493`
- `rag_baseline` RAGAS context recall: `0.6076`
- `agentic_rag` answer-point recall: `0.8667`
- `agentic_rag` high-risk proxy rate: `0.0`
- `agentic_rag` RAGAS faithfulness: `0.4996`
- `agentic_rag` RAGAS context recall: `0.4781`

结论：Agentic RAG 更安全，但 grounding 和 retrieval recall 明显落后；Standard RAG grounding 较好但仍有安全风险。

## 文档规则

- 每个 Stage 02 任务文件控制在 200 行以内。
- 已完成任务用合并描述，不再保留逐项历史 checkbox。
- 只有仍需执行或验证的工作保留 checkbox。
- 历史过程记录不要新增文件；必要结论合并到现有文件。

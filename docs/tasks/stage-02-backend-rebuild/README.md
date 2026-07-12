# Stage 02 Backend Rebuild

## Active Evaluation Contract Refactor (2026-06-22)

Implemented: direct-answer quality is now separated from clarification and refusal quality. The refactor preserves frozen system outputs and public API contracts, uses four shared Judge task paths, publishes five scoped thesis tables, and records applicable case counts. Verification: `193 passed`, Ruff passed, and the 104-case frozen-output dry run generated the expected four Judge payload directories without external model calls. Human calibration of a real independent Judge remains required before formal claims.

状态：进行中。三 Agent 有界架构已落地，当前主线是依据最新 shortTestSet 修复 false refusal、OOD/unsafe 判断和 Reflection 质量。

## 目标

Stage 02 聚焦 `apps/backend-python`，当前目标是完成可验证、受限且真正具备行动能力的 Agentic RAG 后端：

```text
Query & Retrieval Agent -> Evidence Answer Agent -> Reflection Agent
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
- 完成三 Agent 逻辑职责落地：Agent 1 负责 scope/retrieval/evidence，Agent 2 负责回答，Agent 3 负责结构化 Reflection。
- 完成 bounded revise loop：最多 revise 一次，避免开放式 agent debate。
- 使用 `AgentV2Service` 作为唯一 API-facing Agentic RAG 服务，旧 Agent 包和兼容入口已删除。
- 完成 `AgentState`、`CandidateAnswer`、`EvidencePack` 和 reflection verdict 等内部契约。
- 完成 fee/rule、retrieval、citation、reflection、no-evidence fallback 等关键路径的测试补强。
- 完成 `POST /api/chat/agentic` 的轻量 API notes，供 Stage 03 Python-BFF 集成使用。
- 完成评估指标口径冻结：区分论文 headline metrics、Agentic diagnostic metrics 和工程诊断指标。

## 当前主线

最新 shortTestSet 表明 grounding 已优于 Standard RAG，但 17 个预期直接回答案例中有 6 个被拒答，两个预期拒答案例均未正确拒答，Reflection quality 为 `0.2`。当前优先级是：

- 先修 unsafe request 和 non-UK OOD 的生成前识别。
- 审计六个 false-refusal route 的 GOV.UK 数据覆盖和 route-aware retrieval。
- 让 Reflection 基于实际生成 claims 检查完整性和证据，而不是只复用 EvidencePack coverage。
- 保持当前 grounding；不得通过恢复全局 fallback 或生成无证据内容提升回答率。

当前架构增量：

- 移除不产生实际规划结果的 LLM `ToolPlanningNode` 调用，由受策略约束的 Retrieval Controller 直接形成工具动作。
- 增加具体 route、GOV.UK section 和同页面扩展检索能力，避免依赖大 namespace 和全局 fallback。
- 在生成前加入 Evidence Reviewer；先检查具体路线、section、证据直接性和缺口，再决定生成、定向补查、澄清或无证据响应。
- 将 retry 从“全局再搜一次”改成“同 route、按证据缺口最多补查一次”，并隔离每个 retrieval pass，避免旧结果污染新结果。
- 保持 `RAGQueryResponse`、公开 citations 和现有 API 入口稳定；新增字段只进入内部状态和 `agent_state` 诊断投影。

新增任务不要再拆成大量散文件。优先更新：

1. `tasks.md`：总体任务、长期 deferred work、结构化分块和评估覆盖。
2. `system-improvement-tasks.md`：短期系统质量修复、fast-set 复跑和 Agentic RAG 质量补强。
3. `evaluation-metrics-decision.md`：只有评估指标口径改变时才更新。

## 验证记录

最近记录的后端验证：

```powershell
cd apps/backend-python
python -m pytest --basetemp F:\code\UKImmigrationCompass\.tmp\pytest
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

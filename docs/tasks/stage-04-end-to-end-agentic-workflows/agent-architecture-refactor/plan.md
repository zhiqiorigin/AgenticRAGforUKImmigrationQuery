# Stage 04 Agent Core Runtime 重构子阶段实施计划

## 实施状态

核心垂直切片已完成并成为默认生产路径。Workstream 1–10、12 已落地；当前仓库没有需要
迁移的具体业务 Workflow，因此 Workstream 11 通过版本化 Registry/route rule 扩展点与
fake workflow contract test 完成预留。旧 graph/node/policy 仅保留为迁移期回归基线，
没有被新 `agent_core` 作为编排依赖。详细证据见 `implementation.md`。

## 方法

采用契约优先、可替换 provider、逐层迁移：

1. 先冻结现有 Core dependency map、public API/event 和 Agent V2 行为基线；
2. 冻结 Router、Handler、`ContextEnvelope`、Question Frame、ReAct state、
   `GenerationCursor`、Evidence Ledger、Tool Catalog 和 search tool schema；
3. 建立最小 `AgentCoreService` façade 和兼容 Agent V2 adapter；
4. 将基础模型 adapter 收敛到 `model_providers/` 并建立 capability registry；
5. 建立 Context Builder、系统提示词、阶段投影与 token/compaction 契约；
6. 用 fake router/tool/handler 验证主编排、Harness、授权/恢复和终止条件；
7. 实现 Tool Catalog、constraint/authorization policy、validated executor 和
   checkpoint/recovery；
8. 以 basic QA 垂直切片迁移 ReAct、Evidence Ledger 和 Final Gate；
9. 将 Dense、Sparse、RRF、Neural Rerank 和 Evidence Selection 收敛到
   `retrieval/methods/`；
10. 接入真实存储与 rerank provider；
11. 迁移 workflow handler 与 final publish；
12. 保持旧 API 并进行基线/回归评估；
13. 验证后归并/删除被新 Core 能力完全替代的旧 node、policy、provider 和 helper。

不采用一次性重写。迁移期允许通过 feature flag 对比旧 Agent V2 与新架构。

## Workstream 1：Core 边界与兼容入口

可能涉及：

- 新的 `app/core/agent_core/`
- `app/core/agent_v2/service.py`
- `app/core/README.md`

产出：

- 当前 dependency map 与 policy/node ownership inventory；
- `AgentCoreService` public façade；
- 旧 `AgentV2Service` compatibility adapter；
- durable graph state 与 handler-local state 边界；
- core import/dependency architecture tests。

## Workstream 2：契约、Router 与主编排

可能涉及：

- 新的 core contracts/routing/react modules
- `app/core/agent_v2/graph/` 的渐进替换

产出：

- `RouteDecision`、`AgentHandler`、`HandlerResult`；
- Handler Registry；
- 主路由图和安全 fallback；
- 兼容的 API response adapter。

## Workstream 3：基础模型 Provider

产出：

- `model_providers/` capability protocols 与 registry；
- OpenAI-compatible、Ollama、DeepSeek 等 vendor adapter 集中归属；
- chat/embedding/rerank 能力按 Protocol 暴露；
- 旧 LLM/embedding service 的临时 compatibility adapter；
- provider error normalization 和 contract tests。

## Workstream 4：Tool Catalog 与 Agent Harness

可能涉及：

- `app/core/agent_v2/tools/catalog.py`
- `app/core/agent_v2/tools/schemas.py`
- 新的 `app/core/agent_v2/harness/`
- public agent event / persistence contract

产出：

- 集中管理 name、描述、input/output/error schema 的 Tool Catalog；
- handler allowlist、运行约束和授权状态机；
- validated executor、错误分类和幂等静默重试；
- checkpoint、中断、授权后恢复和失败后接续生成；
- `knowledge_base_search` 的 no-confirmation policy。

## Workstream 5：Context Engineering

产出：

- `ContextEnvelopeV1`、`ConversationContext`、`WorkingStateV1`、
  `GenerationCursorV1` 和 `ContextBudget`；
- 单一 `ContextBuilder` 及 Router/ReAct/answer/verifier 最小上下文投影；
- 版本化 Core system prompt 与 Tool Catalog 投影；
- 空业务实现的 Skill Catalog/Resolver 扩展协议，以及受控动态 prompt 组合；
- 对话历史、confirmed facts、当前请求、证据和运行状态的信任边界；
- 不记录私有思维链的结构化动作/观察摘要；
- 确定性 token budget、compaction、context hash、checkpoint 与恢复；
- Final Gate 前内部游标和 Final Gate 后公开发送游标的分离。

## Workstream 6：基础 ReAct Handler

产出：

- 参考项目式 provider tool-call/ToolMessage 消息循环；
- `QuestionFrame`、有界 ReAct state machine 与 run-local transcript；
- 结构化 query decision/evidence gap 和模型外 `EvidenceLedger`；
- `knowledge_base_search` 唯一基础检索动作；
- `discover`、`fill_evidence_gap` 和 `expand_source` 检索意图；
- `FinalAnswerCandidate` 与确定性 Final Gate；
- 终止、取消、重复查询和预算保护；
- accepted evidence 驱动的回答生成。

实现顺序：

1. 用 fake provider 重现“tool call -> ToolMessage -> next turn -> answer candidate”；
2. 加入 Question Frame 和每轮一个 search call；
3. 加入最多两个独立 search call 的校验与安全并行；
4. 加入 Evidence Ledger 和 Observation projector；
5. 加入 Final Gate rejection -> trusted evidence-gap -> next iteration；
6. 加入 no-new-evidence、duplicate-query、budget 和 failure terminals；
7. 最后接真实 provider 和 hybrid search。

## Workstream 7：三层混合检索

可能涉及：

- `app/core/retrieval/`
- `app/core/agent_v2/tools/`
- `app/config.py`
- `.env.example`

产出：

- `retrieval/methods/` 统一算法目录；
- 独立 dense/sparse retriever；
- 安全并行执行；
- RRF fusion；
- 可替换 neural reranker；
- evidence selection、trace 和 degraded response。

## Workstream 8：索引一致性

可能涉及：

- `app/core/vectorization/`
- `app/ingestion/govuk/`
- persistence model / Alembic migration

产出：

- 保留 Markdown heading/recursive chunking；
- dense/sparse 共用稳定 chunk ID；
- index generation 和组件版本；
- 原子 active generation 切换与完整性检查。

## Workstream 9：旧 Core 归并与清理

产出：

- 将 query/answer/tool/evidence/scope/output policy 迁回 owning capability；
- 删除 trivial node/wrapper 和反向依赖；
- 保留真正 provider/security/persistence/public contract 边界；
- 更新 Core package map 和开发规范；
- 确认没有形成新的 God object。

## Workstream 10：测试与评估

产出：

- Router/Registry/ReAct 状态单元测试；
- 参考项目流程的 provider turn、tool-call linkage、run-local transcript 和 final-gate
  回归测试；
- Tool Catalog、授权、输入输出校验、retry/checkpoint/resume 契约测试；
- Context projection、prompt/tool version、compaction、CoT 隔离和 generation cursor
  恢复测试；
- search pipeline 契约与故障测试；
- 检索分阶段离线指标；
- Agent routing、loop、grounding 和 citation 评估；
- 旧 Agent V2 对照基线与发布报告。
- Core dependency、public façade、adapter parity 和结构回归报告。

## Workstream 11：公共流式输出

产出：

- Python `PublicStreamEventV1`、public payload 和 event type schema；
- 内部 domain events 与唯一 `PublicEventProjector`；
- status、公开 thinking summary、tool、retrieval、evidence 和 verification 流；
- Final Gate 后 canonical answer 的 `answer.delta` 流；
- Event Store/outbox、sequence、offset、重放、去重、节流与 backpressure；
- BFF DTO/normalizer 与 frontend reducer/view-state 契约；
- CoT/prompt/PII/tool argument 泄漏测试和断线恢复测试。

## 验证计划

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agent_workflow_eval
```

实施时还需增加独立检索评估命令，明确输出 dense、sparse、RRF 和 neural rerank 四组
可比较指标。

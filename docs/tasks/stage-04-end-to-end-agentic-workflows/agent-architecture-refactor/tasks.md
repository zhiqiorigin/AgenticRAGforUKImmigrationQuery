# Stage 04 Agent Core Runtime 重构子阶段任务清单

总任务：将基础政策问答迁移到可扩展 Router + 有界 ReAct Agent，并完成
`knowledge_base_search` 的三层混合检索，同时将碎片化 Agent V2 Core 收敛为高内聚运行
内核。

## 当前基础

- [x] 检查当前分支、工作树和既有阶段记录。
- [x] 检查 Agent V2 graph、tool、retrieval 和索引切分实现。
- [x] 检查 Stage 内 `agentic-rag/` 参考项目的完整 ReAct 操作流程。
- [x] 记录参考项目的可复用设计、生产差距和目标映射。
- [x] 量化 `app/core` 文件粒度、Agent V2 policy/node 数量和大文件热点。
- [x] 定义 Agent Core Runtime 目标边界、依赖方向与渐进迁移策略。
- [x] 记录当前架构能力、差距和风险。
- [x] 创建 Stage 04 Agent 架构重构子阶段 kickoff 文档。
- [x] 定义完整架构需求与完成标准。

## Core Runtime 边界

- [x] 冻结 Core dependency map 和 public entrypoint 清单。
- [x] 建立 node/policy/helper ownership inventory。
- [x] 定义 `AgentCoreService` public façade。
- [x] 实现旧 `AgentV2Service` compatibility adapter。
- [x] 分离 durable graph state、handler state 和 tool-call state。
- [x] 增加禁止 service import graph node 与循环依赖测试。
- [x] 更新 `app/core/README.md` package map。
- [x] 建立 `model_providers/`、`agent_core/`、`retrieval/methods/` 三类目录所有权测试。

## 基础模型 Provider

- [x] 定义 Chat/Embedding/Rerank provider capability Protocol。
- [x] 建立统一 model provider registry 和配置解析。
- [x] 将 OpenAI-compatible、Ollama、DeepSeek adapter 收敛到 `model_providers/`。
- [x] 保留旧 LLM/embedding service compatibility adapter。
- [x] 增加 provider capability 与 error normalization contract tests。

## 契约与 Router

- [x] 定义并测试 `RouteDecision`。
- [x] 定义 `AgentHandler` / `HandlerResult`。
- [x] 实现 Handler Registry、版本与工具白名单。
- [x] 实现 Route Agent 和 deterministic validation。
- [x] 添加 basic QA 与 sample workflow 分派测试。

## Tool Catalog 与 Agent Harness

- [x] 定义 `ToolDefinition`、`ToolAuthorizationMode` 和版本化 Catalog。
- [x] 将 tool name、使用描述、input/output/error schema 集中到独立管理文件。
- [x] 在启动时校验重复 name、schema、handler allowlist 和 policy 组合。
- [x] 实现 run scope、预算、重复调用和 side-effect constraints。
- [x] 实现 `none`、`runtime_scope`、`user_confirmation` 和 `admin_only` 授权模式。
- [x] 将 `knowledge_base_search` 标记为无需用户确认的只读工具。
- [x] 实现分层输入、domain、cross-field 和 output result validation。
- [x] 实现工具错误分类和结构化 `ToolExecutionError`。
- [x] 实现只读幂等工具的有界静默重试、backoff 和 cancellation。
- [x] 实现 invalid arguments 的有界参数纠正。
- [x] 实现 waiting/interrupted checkpoint 与授权/API 恢复后的接续。
- [x] 实现 required/optional 工具失败后的中断、降级和继续生成策略。

## Context Engineering

- [x] 冻结 `ContextEnvelopeV1` 与 context schema version。
- [x] 定义稳定 Core system prompt 和受限 `additional_instructions`。
- [x] 由 Tool Catalog 按 Handler allowlist 生成工具投影。
- [x] 定义 `SkillDefinition`、Skill Catalog、Resolver、依赖与冲突契约。
- [x] 定义 Core + Handler + Skill + Phase + Dynamic Context 的固定装配顺序。
- [x] 用 fake Skill 验证动态提示词组合，当前阶段不实现具体业务 Skill。
- [x] 验证 Skill 不能覆盖 Core 规则、扩大工具 allowlist 或绕过 Harness。
- [x] 定义 bounded recent turns、rolling summary 与 confirmed case facts。
- [x] 定义不包含私有思维链的 `WorkingStateV1`。
- [x] 定义内部生成进度与公开发送进度分离的 `GenerationCursorV1`。
- [x] 实现 Router/ReAct/answer/verifier 的最小上下文投影。
- [x] 实现 token budget、确定性 compaction、context hash 和 snapshot。
- [x] 实现 context/tool/prompt schema 版本校验与 checkpoint migration/failure。
- [x] 验证 Final Gate 前不发布草稿，恢复后不重复工具调用或公开文本。

## ReAct 基础问答

- [x] 定义 `QuestionFrame` 和 answer-point contract。
- [x] 定义 `ReactRunState`、iteration 和 terminal reason。
- [x] 定义 run-local assistant tool-call/ToolMessage transcript。
- [x] 定义模型外 `EvidenceLedger` 和 Observation projector。
- [x] 实现 provider-native `ToolActionTurn` / `AnswerTurn` 规范化。
- [x] 实现 planning/action/observation/evaluation 有界循环。
- [x] 实现默认每轮一个、最多两个独立 search call 的限制。
- [x] 实现 `discover`、`fill_evidence_gap` 和 `expand_source`。
- [x] 实现 `FinalAnswerCandidate` 与 deterministic Final Gate。
- [x] 实现 gate rejection 后的 trusted evidence-gap feedback loop。
- [x] 实现 query 去重、无新增证据、预算、timeout 和 cancellation。
- [x] 只允许通过 `knowledge_base_search` 获取基础政策证据。
- [x] 接回 evidence/citation/answer verification。

## 混合检索

- [x] 定义 `KnowledgeBaseSearchInput/Output`。
- [x] 建立 `retrieval/methods/` 并集中所有检索算法。
- [x] 抽取独立 DenseRetriever。
- [x] 实现独立 SparseRetriever 和全语料 sparse index。
- [x] 安全并行执行 dense/sparse。
- [x] 实现可追踪、确定性的 RRF fusion。
- [x] 接入可替换 neural reranker，并限制到 fused Top-N。
- [x] 实现单通道/重排失败的结构化降级。
- [x] 重构最终 evidence selection 和 citation 映射。

## 索引

- [x] 保留并回归测试标题/递归切分。
- [x] 统一 dense/sparse chunk ID。
- [x] 增加 chunker、embedding、sparse analyzer 和 generation 版本。
- [x] 实现构建完整性检查和 active generation 切换。

## API、追踪与文档

- [x] 保持 `/api/chat/agentic` 核心契约兼容。
- [x] 定义 `PublicStreamEventV1` envelope、event type 和 typed payload。
- [x] 实现内部 domain event 到公共 event 的唯一 `PublicEventProjector`。
- [x] 流式输出 routing/planning/search/observation/evaluation/verification 状态。
- [x] 流式输出脱敏、限长的 `thinking.started/delta/completed` 摘要。
- [x] 流式输出 tool/retrieval/evidence 状态，不泄露原始参数和检索正文。
- [x] Evidence Gate 通过后直接输出 Provider token stream
  `answer.started/delta/completed`，随后发布 citation 与 canonical final；
  不对完整答案执行阻塞式 Final Gate。
- [x] 实现 event sequence、answer offset、Event Store/outbox 和断线重放。
- [x] 实现事件节流、合并、backpressure、重复与乱序处理。
- [x] 更新 Python schema、BFF DTO/normalizer、frontend reducer 和 UI 状态。
- [x] 验证 thinking 流无 CoT/prompt/Skill/PII/敏感工具参数泄漏。
- [x] 增加 route/loop/retrieval stage/degradation 指标。
- [x] 更新 backend README、配置和运行说明。
- [ ] 归并只服务单一能力的 trivial node/policy/helper。
- [x] 保留 provider、安全、持久化和公共 contract 的真实独立边界。
- [x] 确认新模块没有形成 God object。

## 验证门槛

- [x] 冻结当前 Agent V2 与 retrieval baseline。
- [x] Router、Registry、ReAct 状态和预算单元测试通过。
- [x] AgentCoreService/AgentV2 adapter contract 和 parity 测试通过。
- [x] Core dependency direction、循环依赖和内部 import architecture test 通过。
- [x] 具体基础模型 Provider 不再散落在 `llm/`、`embedding/` 和 Agent 内部。
- [x] Dense/Sparse/RRF/Neural Rerank/Selection 不再散落在 Agent tool/policy。
- [x] ToolActionTurn、ToolMessage linkage、Final Gate retry 和 memory isolation 测试通过。
- [x] Public stream schema、事件顺序、thinking 安全投影和 answer delta 测试通过。
- [x] 重连重放不重复工具执行、thinking step、citation 或 answer 文本。
- [x] Tool Catalog、授权、验证、重试、checkpoint 和 resume 契约测试通过。
- [x] 非幂等工具重复执行与未授权调用测试通过。
- [x] Dense/Sparse/RRF/Neural 分阶段检索评估通过。
- [x] Agent routing、grounding、citation 和 safe termination 评估通过。
- [x] `python -m pytest` 通过。
- [x] 残余质量、延迟、成本和 provider 风险已记录。

## 迁移后清理

以下唯一未勾选项不是新运行时缺口，而是旧 characterization baseline 的物理删除：

- `agent_v2` graph/node/policy 已退出生产入口，但仍被既有回归与论文评估测试直接导入。
- 在完整离线 parity 数据集确认后，再单独删除这些旧文件和对应 legacy-only tests；本阶段
  不为了目录“看起来干净”而丢失回归基线。

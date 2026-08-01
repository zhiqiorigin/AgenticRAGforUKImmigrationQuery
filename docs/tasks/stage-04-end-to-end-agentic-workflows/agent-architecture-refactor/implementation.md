# Agent Core Runtime 重构实施记录

日期：2026-07-31

## 完成结果

本子阶段已经从“架构需求”进入可运行实现。生产兼容入口
`get_agent_v2_service()` 默认返回新的 `AgentCoreService`，因此
`/api/chat/agentic` 与 `/api/chat/agentic/stream` 不再以旧 LangGraph node 作为基础
问答主路径。旧类和测试仍保留，用于迁移期行为对照。

## 代码结构

### `app/core/model_providers/`

- `protocols.py`：Chat、Embedding、Rerank 三类 capability Protocol。
- `registry.py`：统一 provider registry，以及基于配置 Chat Model 的神经相关性重排
  adapter。
- `adapters/`：OpenAI、Ollama、DeepSeek chat 与 embedding adapter。
- 旧 `llm/`、`embedding/` service/factory 继续提供兼容入口，但具体 adapter 所有权已经
  迁入 `model_providers/`。

### `app/core/retrieval/methods/`

- `dense.py`：query embedding + pgvector 独立稠密召回。
- `sparse.py`：独立 SQL 词项候选 + BM25 稀疏召回。
- `fusion.py`：确定性 RRF、去重与 tie-break。
- `neural_rerank.py`：只对融合 Top-N 调用可替换 rerank provider；失败保留 RRF 顺序并
  输出结构化降级 trace。
- `selection.py`：证据预算与来源多样性选择。
- `hybrid_pipeline.py`：并行 Dense/Sparse -> RRF -> Neural Top-N -> Selection。

标题感知递归 Markdown 切分保持不变。chunk metadata 新增 chunker、sparse analyzer、
embedding 与 index generation 版本；Dense/Sparse 均使用同一 `DocumentChunk.id`。

### `app/core/agent_core/`

- `contracts.py`：Route、Run Budget、Working State、Generation Cursor、Evidence Ledger。
- `context.py`：版本化 Context Envelope、阶段最小投影、完整 turn-pair 压缩和 context
  hash。
- `prompts.py`：稳定 Core system prompt，以及
  Core -> Handler -> Skill -> Phase -> Dynamic Context -> Output Contract 的装配顺序。
- `skills.py`：Skill Catalog/Resolver、依赖、冲突、token budget 和“不扩大工具权限”
  约束；本阶段没有增加具体业务 Skill。
- `tools/catalog.py` 与 `tools/schemas.py`：工具 name、使用描述、输入/输出/错误 schema、
  授权、副作用、幂等、超时和重试的单一事实源。
- `harness.py`：allowlist、scope、授权、Pydantic 校验、幂等去重、timeout、静默重试和
  结构化错误。
- `knowledge_search.py`：唯一基础政策检索工具实现。
- `react.py`：provider-native tool call / ToolMessage Observation、有界循环、重复调用
  保护、Evidence Gate、Final Gate 和安全过程事件。
- `checkpoint.py`：版本校验的运行 checkpoint；同一 `runId` 恢复时复用 Evidence
  Ledger、Working State 和幂等工具结果。
- `service.py`：Router、Handler、Memory、Harness、Response/Citation 的单一 façade。

## Context 与安全边界

- system prompt、Handler contract、Skill contract 与 untrusted dynamic context 分层发送。
- 当前请求、完整 recent turn pair、confirmed facts、Working State、accepted evidence
  和 Generation Cursor 有明确所有权。
- 只将通过工具输出 schema 校验的 GOV.UK passage 写入 Evidence Ledger。
- `additional_instructions` 只作为低权限表达偏好进入 dynamic context，不能替换 system
  prompt。
- 对外 thinking 只来自结构化 goal/action/evidence-gap/observation/next-step 摘要；
  Public Event Projector 会拒绝内部 prompt、chain-of-thought、credential 等标记并脱敏
  email。
- Final Gate 之前不发送答案 delta；验证通过后才发送 canonical answer。

## 流式链路

Python、NestJS BFF 和 React 客户端已同步以下事件：

- `agent.status`
- `thinking.started/delta/completed`
- `activity`（tool/stage）
- `retrieval.stage`
- `evidence.updated`
- `verification.started/retrying/completed`
- `answer.started`
- `answer_delta`（包含 `answerId` 与字符 offset）
- `citations.updated`
- `answer.completed`
- 兼容 terminal `final` / `error`

客户端按 `runId + sequence` 去重，并按 answer offset 幂等拼接。SSE 帧包含 `id`；
同一 `runId` 的公共事件先进入有界 Event Store。重连会先重放事件；未完成运行通过
checkpoint 接续，已完成运行只重放 canonical 事件，不重新执行工具或生成答案。

当前 Event Store、Checkpoint Store 和工具幂等缓存是可替换的进程内 adapter。单进程
部署具备恢复语义；多实例/进程重启部署必须将三个 adapter 接到共享持久化存储，这是
部署拓扑工作，不改变本阶段冻结的接口。

传输层由 BFF 在建连时发送 SSE comment，并每 10 秒发送 heartbeat comment；这些帧不属于
公共 Agent 事件，也不会进入前端 activity。客户端在页面进入后台时保持连接，并只在尚未
收到任何 Agent 事件前进行最多两次有限重试。收到事件后的连接中断不会盲目重新执行 Agent；
流若未收到 `final` 或 `error` 就关闭，客户端会明确显示连接中断，而不是把半成品标记为完成。

`agent-core-system.v2` 要求最终答案、澄清问题和公共 reasoning summary 跟随本轮用户问题
的主要语言。知识库面向 GOV.UK，因此 `knowledge_base_search` query 仍使用英文；英文证据
不强制最终答案使用英文，官方标题、URL 和需保持精度的法律术语可以保留原文。

聊天消息超过 40 条后启用动态高度虚拟列表，仅挂载视口附近及上下各 6 条缓冲消息；
短对话继续使用自然文档流。虚拟行会重新测量 Markdown、引用和工具展开区的实际高度，
并保留流式输出跟随以及用户向上滚动后暂停跟随的行为。

## 兼容性

- `/api/chat/agentic` 和 `/api/chat/agentic/stream` 保持原请求/最终响应兼容。
- 新增可选 `runId`/`run_id` 只用于恢复。
- `RAGQueryResponse`、citation、conversation memory 语义保持。
- BFF 仍只做 schema validation、顺序检查和代理，不承载政策推理。
- 前端将过程 timeline 与最终 Markdown answer buffer 分开。

## 验证

已通过：

- `python -m pytest -q`：514 passed。
- `pnpm --filter ./apps/backend-bff build`。
- `pnpm --filter ./apps/backend-bff test -- --runInBand`：18 suites、55 tests passed。
- `pnpm --filter ./apps/frontend build`。
- Agent workflow smoke：
  `python -m app.evaluation.run_agent_workflow_eval --dataset agent1 --split dev --limit 1
  --skip-retrieval-comparison --run-id agent-core-refactor-smoke`；
  route accuracy、strict primary route accuracy、macro F1 和 output schema validity 均为
  1.0。该单例 smoke 只证明评估链路可运行，不替代完整数据集回归。

## 剩余部署级风险

- Chat-model neural rerank 会增加一次模型调用；provider 失败时会自动降级为 RRF，但应在
  真实数据集上继续校准质量、延迟和成本。
- 进程内 Event/Checkpoint/Idempotency adapter 不跨多实例或进程重启；生产多副本发布前
  应实现 Redis/PostgreSQL adapter。
- 旧 `agent_v2` 文件仍用于 400 余项 characterization/evaluation 测试。确认完整离线
  parity 后可在后续清理子阶段删除；当前生产入口已经不再构造旧 graph。
- 消息读取接口当前仍一次返回完整会话；虚拟列表解决 DOM 渲染规模，但生产级超长会话仍需
  增加基于游标的倒序分页和“向上加载更早消息”，以限制网络传输和客户端内存。
- 前端 build 仍有既有的大 chunk 警告，不影响本重构正确性。

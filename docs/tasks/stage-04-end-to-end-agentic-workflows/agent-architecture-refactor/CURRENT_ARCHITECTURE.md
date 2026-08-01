# Agent Core 当前架构（权威版本）

日期：2026-07-31

本文档是本子 Stage 当前实现的权威说明。若同目录旧文档仍出现
`Final Gate`、固定 graph node 编排、前端注入 `known_facts/top_k`，
或“完整生成答案后再切块流式输出”等描述，以本文档和当前代码为准。

## 1. 目标与边界

系统仍是 Agentic RAG。新的运行核心由 `AgentCoreService`、Route Agent、
Handler Registry、ReAct Handler、Agent Harness、独立 Tool Package、
Hybrid Retrieval 和 Model Provider 组成。

- 基础政策问答路由到 bounded ReAct Handler。
- 固定 workflow 通过新的 Handler 注册扩展，不向 ReAct 循环硬塞 graph node。
- 旧 `agent_v2/graph` 只保留为迁移期兼容实现，不是新架构的设计依据。
- 前端只负责发送用户输入和不透明的会话/案件标识、消费公共事件。
- 工具选择、查询词、检索预算、是否继续检索都由 Agent Runtime 决定。

## 2. 请求边界

前端与 BFF 发送的 Agent 请求只包含：

- `question`
- `conversation_id`
- `case_id`（可选、不透明标识）
- `run_id`
- `knowledge_base_id`（服务端作用域需要时）
- `user_id`（BFF 从认证上下文提供）

前端不得发送或决定 `top_k`、`category`、`known_facts`、`prior_intent`
和可调用工具。案件状态不能直接拼进基础问答提示词。

## 3. Route Agent 与 Handler

Route Agent 输出结构化 `RouteDecision`。当前基础问答使用
`basic_qa_react`。未来 application workflow、表单处理或材料审查各自注册
独立 Handler，并只获得完成该任务所需的工具集合。

```text
Request
  -> Context Envelope
  -> Route Agent
      -> basic_qa_react
      -> future workflow handler
  -> selected Handler
  -> canonical response
```

## 4. 真正的 ReAct 循环

基础问答遵循模型消息与工具消息驱动的循环：

1. Thought：模型根据问题、有限对话历史和 Evidence Ledger 判断当前缺口。
2. Action：模型自主构造 GOV.UK 查询，并 Function Call
   `knowledge_base_search`。
3. Observation：Harness 执行工具，类型校验结果，然后以 ToolMessage
   放回同一个 run-local transcript。
4. Next：模型评估证据是否足够；不足则形成更精确查询，足够则返回
   `READY_TO_ANSWER`。
5. 循环受最大迭代数、重复查询指纹、工具预算和证据门控约束。

公开展示的是模型明确生成、经过投影和长度限制的
`public_reasoning_summary`，包括 Thought/Action/Observation/Next 摘要。
内部模型推理字段和原始 chain-of-thought 永远不发送给客户端。

## 5. Tool Package 与 Harness

每个工具是独立包，自己提供：

- 稳定 `name`
- 面向模型的具体 `description`
- Pydantic 输入/输出 schema
- executor
- retry policy
- authorization policy
- 允许使用它的 Handler

`knowledge_base_search` 是基础问答默认工具，不需要交互授权，但仍执行
输入、结果和 GOV.UK provenance 校验。

`application_context_read` 已作为独立、需要 runtime scope 授权的工具契约
预留。它不会注册给 `basic_qa_react`，也不会把 application state 暴露给
基础 Agent。后续只有 application Handler 可以在 BFF Case Gateway
完成用户/案件归属校验后调用它。

## 6. 三层混合检索

`knowledge_base_search` 的生产路径固定为：

```text
                 +-> Dense recall  (30) --+
Agent query -----+                         +-> RRF fusion (20)
                 +-> Sparse recall (40) --+       |
                                                  v
                                      Neural rerank Top 5
                                                  |
                                                  v
                                      GOV.UK evidence Top 8
```

- Dense 与 Sparse 是独立并行候选通道，不共享同一候选列表。
- RRF 只负责融合不同排名，不冒充 reranker。
- Neural reranker 只处理融合后的 Top-N。
- 最后只选择具有有效 `https://www.gov.uk/` provenance 的证据。
- `retrieval.stage` 公共事件分别报告 dense、sparse、fusion、
  neural_rerank、selection 的真实候选数。

索引构建继续沿用标题路径和递归拆分策略；本子 Stage 不重写该流程。

## 7. Context Engineering

每次模型调用动态组装以下层级：

1. 版本化系统提示词与安全边界。
2. 当前 Handler 可见的 Tool Definition。
3. 有界、压缩后的对话历史。
4. 本轮 Question Frame。
5. run-local ReAct transcript 与当前 Working State。
6. 已验证 Evidence Ledger。
7. Generation Cursor（仅用于恢复，不作为业务事实来源）。
8. 可选 Skill 投影。

Skill Catalog/Resolver 保留扩展点。Skill 只能由 Router/Handler 按任务选择，
并经过 token budget 和权限裁剪；当前不伪造尚未实现的业务 Skill。

## 8. 验证与纠正

Harness 在调用工具前后执行：

- 工具是否注册及 Handler 是否允许；
- 授权策略；
- 输入 schema 校验；
- 输出 schema 和来源校验；
- 可重试错误的静默、有界重试；
- 不可重试错误的结构化中断；
- checkpoint/resume 所需状态记录。

验证对象是检索证据，不是已生成的最终答案。Evidence Gate 通过后才开始
回答生成；它至少要求可用、可引用的 GOV.UK 证据。

## 9. 双通道真流式输出

公共 SSE 顺序为：

```text
run.started
thinking.* / activity / retrieval.stage / evidence.updated
answer.started
answer.delta*
answer.completed
citations.updated
final
```

`answer.delta` 直接来自 Qwen Provider 的异步 token/chunk stream。
系统不会先等待完整答案、再人工切块伪装流式输出，也不会在答案生成完成后
运行阻塞式 Final Gate。服务端同时累计完全相同的文本，作为 `final` 中的
canonical answer，用于持久化、重放和断线恢复。

当前默认模型是 `qwen3.5:9b`，reasoning 模式开启；原始 reasoning 内容不对
客户端公开。

## 10. 对话持久化边界

BFF 使用 PostgreSQL 表 `bff_conversations` 和
`bff_conversation_messages` 保存产品对话。写入只发生在收到 canonical
`final` 事件之后，并以单个数据库事务保存 conversation、用户问题和最终
assistant response。thinking、工具调用、检索 trace、流式 answer delta、
失败或取消的半成品不写入产品对话表。

数据库中原有 `conversations` 表属于 Python memory 边界，新 BFF 表使用
`bff_` 前缀，避免两个 persistence owner 共享或覆盖同一 schema。

## 11. 代码归属

- Model Provider：`apps/backend-python/app/core/model_providers/`
- Agent 设计与运行：`apps/backend-python/app/core/agent_core/`
- 独立工具：`apps/backend-python/app/core/agent_core/tools/`
- 检索流水线：`apps/backend-python/app/core/retrieval/hybrid_pipeline.py`
- 检索方法：`apps/backend-python/app/core/retrieval/methods/`
- 公共事件：`apps/backend-python/app/core/agent_v2/runtime/events.py`
  （迁移期兼容路径，后续可整体移入 Agent Core）

## 12. 当前扩展点

- 注册新的 Route/Handler，而不是增加旧 graph node。
- 为 Handler 组合最小工具集合。
- 接入授权后的 Case Gateway，实现 `application_context_read`。
- 在 Skill Catalog 注册版本化业务 Skill。
- 替换或扩展 Provider，不改变 Agent/Tool/Streaming 协议。

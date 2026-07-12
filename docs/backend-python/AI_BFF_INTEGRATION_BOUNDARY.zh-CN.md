# AI 服务与 BFF 集成边界

## 目的

本文定义 `apps/backend-python` 与 `apps/backend-bff` 的集成架构和代码修改边界。

Stage 03 的目标不是重做 Python Agentic RAG 核心流程，而是让 Python AI 服务向 BFF 提供稳定、可流式、可取消、可观测的 Agentic RAG API。BFF 再把这些能力包装成前端产品契约。

核心原则：

```text
apps/backend-python owns AI capability.
apps/backend-bff owns product delivery.
```

## 总体链路

非流式：

```text
Frontend
  -> BFF POST /api/chat/agentic
  -> Python POST /api/chat/agentic
  -> AgentV2Service.query()
  -> RAGQueryResponse
  -> BFF AssistantResponse
  -> Frontend
```

流式：

```text
Frontend
  -> BFF POST /api/chat/agentic/stream
  -> Python POST /api/chat/agentic/stream
  -> AgentV2Service.stream_query()
  -> lifecycle/progress/token/final events
  -> BFF stable SSE events
  -> Frontend
```

## Python AI 服务职责

Python 服务负责：

- Agentic RAG 执行。
- Query understanding。
- GOV.UK retrieval。
- Evidence review。
- Answer generation。
- Reflection / verification。
- Citation generation。
- Agent state construction。
- Conversation memory used by Agentic RAG。
- Evaluation and regression tests。
- Streaming lifecycle events for BFF mapping。

Python 服务不负责：

- 前端产品 UI shape。
- 用户账号系统。
- workspace membership。
- billing/subscription。
- frontend session ownership。
- product dashboard。
- rate limit policy。
- BFF traffic metrics。
- 用户权限判断。

这些属于 `apps/backend-bff`。

## 允许修改的 Python 范围

### API transport 层

```text
apps/backend-python/app/api/chat.py
```

允许修改：

- 新增 `/api/chat/agentic/stream`。
- 增加 `StreamingResponse`。
- 处理 client disconnect。
- 将 API 层错误映射为稳定 HTTP/SSE error event。
- 在不改变核心 Agent 行为的前提下，把 service 输出转成 API response/event。

不允许修改：

- 在 API endpoint 中实现政策推理。
- 在 API endpoint 中重写 retrieval、evidence review 或 reflection 逻辑。
- 在 API endpoint 中拼接最终政策答案。

### Schema / contract 层

```text
apps/backend-python/app/schemas/chat.py
apps/backend-python/app/schemas/citation.py
```

允许修改：

- 新增 streaming event schema。
- 新增 API-facing progress event schema。
- 新增只用于 BFF mapping 的安全字段。
- 为现有 `AgentState` 增加向后兼容字段。

限制：

- 删除或重命名现有 `RAGQueryResponse` 字段必须先报备。
- 删除或重命名 `AgentState` 字段必须先报备。
- 改变字段语义必须先报备。
- 新增会影响 BFF/frontend contract 的字段必须先报备。

### Service API adapter 层

```text
apps/backend-python/app/core/agent_v2/service.py
```

允许修改：

- 在不改变 `query()` 行为的前提下新增 `stream_query()`。
- 把现有 Agent 执行状态包装成 lifecycle events。
- 增加 cancellation-friendly wrapper。
- 增加 API-facing event adapter。

不允许修改：

- 为了适配 BFF 而改写 Agent graph 节点顺序。
- 为了 streaming 而改变 retrieval、evidence review、answer generation、reflection 的决策逻辑。
- 为了前端进度展示而改变 Agent 真实行为。

## 禁止直接修改的核心流程

除非获得明确批准，Stage 03 不应修改以下核心流程文件：

```text
apps/backend-python/app/core/agent_v2/graph/
apps/backend-python/app/core/agent_v2/graph/nodes/
apps/backend-python/app/core/agent_v2/policies/
apps/backend-python/app/core/agent_v2/prompts/
apps/backend-python/app/core/agent_v2/tools/
apps/backend-python/app/core/agent_v2/retrieval_service.py
apps/backend-python/app/core/rag/
apps/backend-python/app/core/retrieval/
apps/backend-python/app/core/rules/
```

这些文件属于 Agentic RAG 核心能力层。它们决定：

- 如何理解问题；
- 如何选 route/category；
- 如何检索 GOV.UK 证据；
- 如何判断 evidence sufficiency；
- 如何生成答案；
- 如何 reflection；
- 如何构建 citations；
- 如何处理 fee/rule；
- 如何控制 unsupported claims。

Stage 03 的集成工作不得改变这些行为。

## 状态传递和报备规则

如果 BFF 或前端需要新的状态字段，必须先明确说明：

1. 为什么现有字段不够。
2. 新字段给谁使用：BFF mapper、frontend UI、operations/debug，还是 evaluation。
3. 新字段是否来自已有内部状态。
4. 新字段是否会暴露敏感信息、prompt、chain-of-thought、raw trace 或 PII。
5. 新字段是否影响现有 evaluation 或测试。

必须先报备再改的情况：

- 新增 `AgentState` 字段。
- 删除或重命名 `AgentState` 字段。
- 改变 `AgentState` 字段语义。
- 新增 `RAGQueryResponse` 顶层字段。
- 改变 `citations` 格式。
- 改变 `conversation_id` 行为。
- 把内部 trace、node trace、tool call 或 token usage 暴露给 BFF/frontend。
- 把 progress stage 绑定到新的 Agent 节点名。

可以不报备的情况：

- API 层新增内部 helper function。
- 添加不改变响应结构的日志。
- 添加向后兼容的测试。
- 修复 API 层错误处理，不改变 Agent 行为。

## BFF 可依赖的稳定字段

当前 BFF 可依赖 Python 返回：

```ts
type RAGQueryResponse = {
  question: string
  answer: string
  citations: Citation[]
  retrieval_count: number
  agent_state: AgentState
  conversation_id?: string | null
}
```

BFF 可用于产品映射的 `AgentState` 字段包括：

```text
needs_clarification
intent
selected_categories
selected_topic_slug
selected_topic_name
selected_namespace
extracted_facts
missing_facts
asked_missing_facts
asked_missing_fact_keys
next_question
verification_status
verification_checks
unsupported_claims
reflection_verdict
evidence_sufficiency
next_action
termination_reason
failure_stage
retry_count
revision_count
token_usage
```

注意：

- BFF 不应把完整 `agent_state` 原样给普通前端 UI。
- BFF 应映射成 `AssistantResponse.reliability`、`AssistantResponse.conversation` 和受控 `diagnostics`。
- `node_traces`、`agent_io_trace`、`retrieval_trace`、`retrieval_passes` 默认只用于 debug/operations，不进入普通用户对话 UI。

## Progress event 边界

前端需要看到 Agentic RAG 运行阶段，但不能看到模型私有思维链。

Python 可以输出内部 lifecycle event：

```text
agent_started
query_understanding_started
query_understanding_completed
retrieval_started
retrieval_completed
evidence_review_started
evidence_review_completed
answer_generation_started
answer_token_delta
answer_generation_completed
reflection_started
reflection_completed
citation_build_started
final_response
```

BFF 将其映射成稳定产品阶段：

```text
queued
understanding_question
retrieving_evidence
reviewing_evidence
generating_answer
checking_answer
preparing_citations
completed
```

Python 不得输出：

- chain-of-thought；
- prompt 原文；
- LLM private reasoning；
- raw provider logs；
- 未清洗的 tool private arguments；
- 包含敏感信息的 raw trace。

## Streaming API 设计边界

推荐新增：

```text
POST /api/chat/agentic/stream
```

事件类型建议：

```ts
type PythonAgentStreamEvent =
  | { type: 'lifecycle'; name: string; data?: Record<string, unknown> }
  | { type: 'answer_delta'; delta: string }
  | { type: 'final'; response: RAGQueryResponse }
  | { type: 'error'; error: { message: string; code?: string } }
  | { type: 'done' }
```

限制：

- `final.response` 必须与非流式 `/api/chat/agentic` 的 `RAGQueryResponse` 保持一致。
- `answer_delta` 只是流式展示优化，不应改变最终 answer。
- `citations` 不单独作为 stream event 输出，必须随 `final.response.citations` 一次性返回。
- `lifecycle` 是执行阶段事件，不是思维链。
- 如果底层 LLM provider 暂不支持 token streaming，可以先输出 lifecycle events，并在最后输出 final response。

## Cancellation 边界

取消链路：

```text
Frontend abort
  -> BFF client disconnect
  -> BFF abort upstream Python request
  -> Python StreamingResponse generator cancellation
  -> Agent stream wrapper stops yielding
  -> DB/session/provider resources released
```

Python API 层必须处理：

- client disconnect；
- `asyncio.CancelledError`；
- generator cleanup；
- DB rollback/close；
- provider stream close best effort。

如果底层 Agent graph 或 LLM provider 无法立即硬取消，必须记录：

- 已停止向客户端写出；
- 资源已释放；
- 可能存在 provider-side remaining cost risk。

## 错误边界

Python 可以返回：

- `400 invalid_conversation_id`
- `404 conversation_not_found`
- `408 timeout`，如果 API 层能判断；
- `499 client_cancelled`，仅作为内部/日志语义，HTTP 层可用 SSE error/done 表达；
- `500 agentic_query_failed`

BFF 负责把这些错误映射成前端安全错误，不把 Python exception detail 原样暴露给用户。

## 测试和验证边界

API/contract 改动至少需要：

- FastAPI endpoint smoke test。
- Schema serialization test。
- Streaming event format test。
- Cancellation cleanup test，能做则做。
- 确认非流式 `/api/chat/agentic` 行为不变。

如果修改了以下内容，需要额外 evaluation 或专门批准：

- retrieval；
- evidence sufficiency；
- answer generation；
- reflection；
- citation selection；
- fee/rule logic；
- prompt。

## Stage 03 推荐实施顺序

1. 保持 `/api/chat/agentic` 不变。
2. 新增 API 文档和 BFF mapping contract。
3. 新增 streaming event schema。
4. 新增 `/api/chat/agentic/stream` transport。
5. 在 `AgentV2Service` 增加 `stream_query()` adapter，不改 `query()`。
6. 输出 lifecycle/progress events。
7. 接入 cancellation cleanup。
8. BFF 完成 event mapping。
9. 前端展示 progress + answer stream。

## 必须报备的变更清单

在实施中，如果需要做以下任一变更，必须先向项目负责人说明并确认：

- 修改 `app/core/agent_v2/graph/*`。
- 修改 `app/core/agent_v2/graph/nodes/*`。
- 修改 `app/core/agent_v2/policies/*`。
- 修改 `app/core/agent_v2/prompts/*`。
- 修改 retrieval/reranker/vector/rule 行为。
- 修改 Agent 节点顺序或 retry/revision 逻辑。
- 修改 `RAGQueryResponse` 顶层结构。
- 修改 `AgentState` 字段语义。
- 将内部 trace 或 prompt 信息暴露给 BFF/frontend。
- 为了前端展示而改变 Agent 判断逻辑。

默认允许的 Stage 03 工作只限于：

```text
API transport
schema additions
stream event adapter
cancellation handling
BFF-facing documentation
tests for API contract
```

不包括 Agentic RAG 核心流程重构。

# UKImmigrationCompass BFF 架构设计

## 定位

`apps/backend-bff` 本身就是 UKImmigrationCompass 的 Backend-for-Frontend 应用。

因此，`src/` 下不应继续扩大一个顶层 `bff/` 目录。BFF 内部应按产品能力和基础设施能力拆分，例如 `chat/`、`conversations/`、`users/`、`cases/`、`monitoring/`、`common/`。

核心边界：

```text
Frontend
  -> apps/backend-bff: 产品 API、用户/会话/case、权限、监控、错误映射、响应契约
  -> apps/backend-python: Agentic RAG、retrieval、GOV.UK citations、reflection、evaluation
```

BFF 负责“如何把 AI 能力作为产品交付给前端”，不负责“如何生成政策答案”。

## 职责边界

### BFF 负责

- 前端稳定 API 契约。
- DTO 校验和请求边界。
- 用户、case、conversation 的归属和权限。
- Chat 请求编排：加载会话上下文、调用 Python、保存消息、返回产品响应。
- Python 响应归一化，尤其是 citations、conversation context、reliability summary。
- SSE streaming relay 和事件格式稳定化。
- 用户取消、client disconnect、timeout 和 upstream failure 的状态映射。
- traffic monitoring、audit log、rate limit、operational errors。
- 未来认证、订阅、配额等产品能力；团队/工作区能力仅在产品确实需要多用户协作时再引入。

### BFF 不负责

- 政策推理。
- GOV.UK retrieval。
- embeddings、reranking、vector search。
- citation 生成和验证。
- Agent planning、reflection、evidence review。
- prompt engineering 和 evaluation。
- fee/rule answer 的确定性政策逻辑。

这些能力属于 `apps/backend-python`。

## 目标目录结构

中长期目标结构：

```text
apps/backend-bff/src
  main.ts
  app.module.ts

  chat/
    chat.module.ts
    chat.controller.ts
    chat.service.ts
    chat-response.mapper.ts
    dto/
      chat-request.dto.ts
      chat-response.dto.ts
      chat-stream-event.dto.ts
    clients/
      python-agent.client.ts

  conversations/
    conversations.module.ts
    conversations.controller.ts
    conversations.service.ts
    entities/
      conversation.entity.ts
      message.entity.ts
    dto/

  users/
    users.module.ts
    users.controller.ts
    users.service.ts
    entities/
      user.entity.ts
    dto/

  cases/
    cases.module.ts
    cases.controller.ts
    cases.service.ts
    entities/
      visa-case.entity.ts
    dto/

  monitoring/
    monitoring.module.ts
    monitoring.controller.ts
    traffic-monitoring.service.ts
    traffic-monitoring.interceptor.ts

  audit/
    audit.module.ts
    audit-log.service.ts
    entities/
      audit-log.entity.ts

  auth/
    auth.module.ts
    guards/
      auth.guard.ts
    decorators/
      current-user.decorator.ts

  common/
    constants/
    decorators/
    dto/
    errors/
    filters/
    guards/
    interceptors/
    types/
```

## Stage 03 最小落地结构

Stage 03 不需要一次性完成全部目录迁移。优先把 AI 对话链路从 `src/bff/` 迁到清晰的 `src/chat/` 模块：

```text
apps/backend-bff/src
  chat/
    chat.module.ts
    chat.controller.ts
    chat.service.ts
    chat-response.mapper.ts
    dto/
      chat-request.dto.ts
      chat-response.dto.ts
      chat-stream-event.dto.ts
    clients/
      python-agent.client.ts

  monitoring/
    monitoring.module.ts
    monitoring.controller.ts
    traffic-monitoring.service.ts
    traffic-monitoring.interceptor.ts

  common/
    ...
```

短期允许旧的 `src/bff/` 继续存在，但它应被视为 legacy compatibility area，不应继续新增主要产品能力。

## 当前状态

当前 `src/` 下存在：

```text
src/bff
src/common
src/core
src/features
```

其中：

- `src/bff` 当前承担 Python proxy、chat routes 和 traffic metrics。
- `src/core/llm`、`src/core/retrieval`、`src/core/vectorization` 更接近旧后端 AI 能力，不符合 BFF 目标边界。
- `src/features/files`、`src/features/knowledgeBase`、`src/features/jobs` 部分能力可保留为产品 API，但需要明确它们是 BFF 资源管理能力，还是应迁回 Python。
- Stage 03 后建议把原 `documents` 和 `knowledge-base` 的用户可见能力合并为 `policy` 模块。普通用户目标是查看政策页面、引用来源、父子结构和知识图谱，不需要管理知识库。
- 知识库导入、同步和索引仍由系统/Python 自动管理；BFF 的 `policy` 模块最多暴露只读 `source-status`，例如 GOV.UK 数据最后同步时间、页面数量和索引可用性。

迁移原则：

- 不做无意义大重构。
- Stage 03 只优先重构 chat integration 需要的边界。
- 新代码优先进入目标目录，不继续扩大 `src/bff`。
- 旧模块在验证通过后再逐步迁移或删除。

## Chat 请求链路

非流式链路：

```text
Frontend
  POST /api/chat/agentic
    question
    conversationId
    caseId
    knownFacts

ChatController
  -> AuthGuard / future case ownership guard
  -> ChatService
  -> ConversationService.loadContext()
  -> PythonAgentClient.queryAgentic()
  -> ChatResponseMapper.toAssistantResponse()
  -> ConversationService.saveAssistantMessage()
  -> Frontend
```

流式链路：

```text
Frontend
  POST /api/chat/agentic/stream
  Accept: text/event-stream

ChatController
  -> AuthGuard / future case ownership guard
  -> ChatService.streamAgentic()
  -> PythonAgentClient.streamAgentic()
  -> map Python events to stable BFF SSE events
  -> save final message
  -> monitoring / audit
```

## Python 调用边界

BFF 调用 Python 时只传 Agentic RAG 执行需要的最小上下文：

```ts
type PythonAgenticRequest = {
  question: string
  conversation_id?: string
  top_k?: number
  category?: string
  known_facts?: Record<string, unknown>
  prior_intent?: string
}
```

BFF 不应把完整用户 profile、auth token、billing data、内部权限字段或无关 PII 传给 Python。

## 前端响应契约

前端不应直接依赖 Python raw `agent_state`。BFF 应输出稳定产品响应：

```ts
type Citation = {
  id?: string
  sourceId: string
  title: string
  url: string
  policyPageId?: string
  category?: string | null
  sectionTitle?: string | null
  snippet: string
  score?: number
}

type AssistantResponse = {
  question: string
  answer: string
  citations: Citation[]
  retrievalCount: number
  conversation: {
    id?: string
    knownFacts: Record<string, unknown>
    missingFacts: string[]
    priorIntent?: string
    selectedCategory?: string
  }
  reliability: {
    status:
      | 'grounded'
      | 'partial'
      | 'needs_clarification'
      | 'insufficient_evidence'
      | 'failed'
    evidenceSufficiency?: string
    reflectionVerdict?: string
    checks: string[]
  }
  diagnostics?: {
    tokenUsage?: Record<string, number>
    failureStage?: string
    terminationReason?: string
  }
}
```

`diagnostics` 只应面向内部开发、debug 或 operation views。普通对话 UI 应优先展示 answer、citations、clarification 和 reliability summary。

## Citation 展示与跳转契约

AI 对话返回的 citation 必须足够前端直接展示，并且尽可能关联到 `policy` 模块中的政策页面。

前端最小展示字段：

- `title`：引用来源标题。
- `url`：GOV.UK 原文链接。
- `snippet`：命中的证据片段。
- `sectionTitle` 或 `category`：引用所在章节或分类。

BFF 额外建议字段：

- `sourceId`：Python/RAG 来源 ID，用于去重和追踪。
- `policyPageId`：如果能映射到已抽取政策页面，则用于前端打开政策页面详情。
- `score`：只作为内部或 debug 辅助，不应作为普通用户判断政策正确性的唯一依据。

点击行为：

```text
Citation card
  -> 如果存在 policyPageId：打开前端政策页面详情
  -> 如果不存在 policyPageId 但存在 url：打开 GOV.UK 原文链接
  -> 如果二者都不存在：只展示 title/snippet，并标记来源详情暂不可用
```

BFF 不生成 citation 内容本身；citation 生成和验证仍属于 Python AI 服务。BFF 只负责字段命名、去重、裁剪、映射到 policy page，并给前端稳定契约。

## SSE 事件契约

前端只消费 BFF 标准事件，不直接消费 Python 内部事件。

```ts
type ChatStreamEvent =
  | { type: 'progress'; stage: AgentProgressStage; label: string; detail?: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'reliability_delta'; reliability: AssistantResponse['reliability'] }
  | { type: 'final'; response: AssistantResponse }
  | { type: 'error'; error: { message: string; code?: string } }
  | { type: 'done' }
```

正文内容通过 `message_delta` 流式展示；`citations` 不单独流式发送，必须在 `final.response.citations` 中随完整 `AssistantResponse` 一次性返回。前端收到 `final` 后再统一渲染引用卡片和来源跳转。

Python 可以输出更细的内部事件，例如 retrieval started、evidence review completed、reflection completed、token delta。BFF 负责把这些事件映射成稳定前端事件。

## Agent 进度事件

对话等待期间，前端需要展示 Agentic RAG 当前运行到什么阶段，但不能展示模型私有思维链或 prompt 内部推理。

允许展示的是“可公开的执行阶段”：

```ts
type AgentProgressStage =
  | 'queued'
  | 'understanding_question'
  | 'retrieving_evidence'
  | 'reviewing_evidence'
  | 'generating_answer'
  | 'checking_answer'
  | 'preparing_citations'
  | 'completed'
```

示例 SSE event：

```text
event: progress
data: {"stage":"retrieving_evidence","label":"正在检索 GOV.UK 证据"}
```

BFF 负责把 Python 内部事件映射为这些稳定阶段：

```text
Python internal event                  BFF progress stage
agent_started                          understanding_question
query_understanding_completed          retrieving_evidence
retrieval_started                      retrieving_evidence
evidence_review_started                reviewing_evidence
answer_generation_started              generating_answer
reflection_started                     checking_answer
citation_build_started                 preparing_citations
final_response                         completed
```

前端可以展示 stage label、spinner、step indicator 或紧凑状态行，但不应展示：

- chain-of-thought；
- prompt 原文；
- tool private arguments；
- raw retrieval trace；
- reflection 内部推理文本；
- provider 原始 token log。

如果需要开发者诊断，可以在受控的 debug/operations 视图展示 sanitized diagnostics，而不是在普通用户对话流中展示。

## 取消和中断

取消链路必须贯通三层：

```text
用户点击停止
  -> 前端 AbortController abort HTTP/SSE 请求
  -> BFF 感知 client disconnect
  -> BFF abort upstream Python request
  -> Python streaming generator cleanup
  -> Agent/LLM/retrieval/DB resources released
  -> monitoring 记录 cancelled/client_disconnect
```

BFF 需要区分：

- `completed`
- `cancelled`
- `timeout`
- `client_disconnect`
- `upstream_error`

这些状态同时影响 UI、monitoring 和 audit。

## 用户放在 BFF 是否合理

用户体系放在 BFF 是合理的。

原因：

- 用户、conversation、case、权限、订阅、配额和审计是产品概念，不是 Agentic RAG 概念。
- Python AI 服务应保持可替换，避免绑定产品用户表。
- 安全边界更清晰：BFF 判断用户能否访问资源，Python 只基于授权后的最小上下文生成回答。
- 前端只依赖 BFF 的 user/session/conversation API，Python 内部变化不会影响产品用户模型。

边界：

```text
BFF owns user identity.
Python receives minimal authorized context.
```

## 模块命名规则

- `apps/backend-bff` 已经说明这是 BFF 应用。
- `src/` 下顶层目录应使用领域或基础设施名称，例如 `chat`、`conversations`、`monitoring`、`users`、`cases`、`common`。
- 避免新增 `src/bff/*`。
- 避免在 BFF 中新增 `llm`、`retrieval`、`agent`、`rag` 等 Python AI 能力模块，除非只是 client 或 DTO。

## Stage 03 实施重点

1. 新增 `src/chat` 模块。
2. 将 chat controller 从 raw Python proxy 改为：

```text
Controller -> ChatService -> PythonAgentClient -> ChatResponseMapper
```

3. 定义 BFF `AssistantResponse` 和 `ChatStreamEvent`。
4. 保留非流式 `/api/chat/agentic` 作为 baseline。
5. 设计 `/api/chat/agentic/stream` SSE relay。
6. 处理 cancellation、timeout、client disconnect 和 upstream error。
7. 将 traffic metrics 从旧 `src/bff` 迁往 `src/monitoring`，或至少不再在旧目录扩展。
8. 暂不实现完整 auth/database conversation，但保留 `userId`、`caseId`、`conversationId` 扩展点。`workspaceId` 暂不作为 Stage 03 主线字段，未来有团队/多租户需求时再加入。

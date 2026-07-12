# UKImmigrationCompass BFF 模块需求与实施计划

## 目标

本文档基于 `docs/backend-bff/ARCHITECTURE.md`，进一步拆分 `apps/backend-bff` 在 Stage 03 需要建设或保留的模块。

Stage 03 的核心目标不是一次性重写整个 BFF，而是先把“前端 AI 对话 -> NestJS BFF -> Python Agentic RAG”的链路设计清楚，并让后续代码迁移有稳定边界。

## 总体原则

- BFF 提供前端稳定 API，不复制 Python 的 RAG、Agent、policy reasoning、citation 生成逻辑。
- Python AI 服务只接收 Agentic RAG 执行需要的最小上下文。
- 用户、会话、case、权限、限流、审计、监控属于产品层能力，优先放在 BFF。
- `apps/backend-bff/src/bff` 视为 legacy compatibility area，Stage 03 后续新能力不继续放入该目录。
- `src/core/llm`、`src/core/retrieval`、`src/core/vectorization` 这类偏 AI 核心能力不应继续扩展为 BFF 核心模块；需要逐步评估迁回 Python 或改造成轻量 client/adapter。

## 前端互通约束

BFF 模块必须与前端现有架构保持互通，详见 `docs/frontend/STAGE03_BFF_ALIGNMENT.zh-CN.md`。

对齐关系：

- `chat` -> `views/assistant`、`components/chat`、`api/endpoints/chat.api.ts`、`api/sse/chatStreamClient.ts`。
- `conversations` -> `views/conversations`、`store/useConversationStore.ts`。
- `policy` -> `views/policy-library`、未来 `api/endpoints/policy.api.ts`。
- `monitoring` -> `views/operations`、未来 `api/endpoints/monitoring.api.ts`。
- `health` -> `views/operations`、未来 `api/endpoints/health.api.ts`。
- `cases` -> `views/overview`、`views/materials`、Assistant 右侧上下文面板。

前端的 `/workspace` 是布局和路由命名，不等于后端需要 `workspaces` 团队模块。Stage 03 暂不引入团队/多租户模型。

## 当前代码评估与整改要求

早期 `apps/backend-bff` 曾处于“薄代理 BFF”阶段：`src/bff/controllers/*` 直接调用 `PythonBackendClient` 转发 Python API。当前 Stage 03 主线已经迁移到模块化结构，核心 chat 链路位于 `src/chat`、`src/python`、`src/conversations`、`src/monitoring` 和 `src/health`。本节保留为架构整改背景，用于说明为什么后续不应回到 raw proxy 模式。

Stage 03 实现前必须处理以下架构风险。

### 1. Chat Controller 不能继续直接代理 Python

当前问题：

- `BffChatController` 直接调用 `PythonBackendClient.post()`。
- 缺少 `ChatService`。
- 缺少 `ChatResponseMapper`。
- 缺少 conversation 上下文加载。
- 缺少 final response 保存。
- 缺少 streaming relay。
- 缺少 cancellation/client disconnect 处理。

整改目标：

```text
ChatController
  -> ChatService
  -> ConversationService.loadContext()
  -> PythonAgentClient.streamAgentic() / queryAgentic()
  -> ChatResponseMapper.toAssistantResponse()
  -> ConversationService.saveFinalMessage()
```

验收要求：

- Controller 只负责 HTTP/SSE 边界，不直接拼 Python endpoint。
- ChatService 负责业务编排。
- PythonAgentClient 负责上游调用。
- ChatResponseMapper 负责 Python response -> BFF response。

### 2. 全局 interceptor/filter 不能重复注册

当前问题：

- `main.ts` 里手动注册了 `RequestIdInterceptor`、`LoggingInterceptor`、`TransformInterceptor`、`AllExceptionsFilter`。
- `app.module.ts` 又通过 `APP_FILTER`、`APP_INTERCEPTOR` 注册了部分全局组件。
- 这可能导致日志、request id、异常处理重复执行。

整改目标：

- 统一使用 `APP_FILTER` / `APP_INTERCEPTOR` 注册全局组件。
- `main.ts` 只保留 app bootstrap、global prefix、validation pipe、CORS 等启动配置。
- 明确 interceptor 顺序：request id -> logging -> monitoring -> transform。

验收要求：

- 每个请求只生成一个 request id。
- 每个请求只记录一次 access log。
- 每个异常只经过一次统一错误包装。

### 3. Logging 不能记录完整用户问题和响应

当前问题：

- `LoggingInterceptor` 会记录完整 `body` 和响应 `data`。
- AI 对话请求可能包含用户签证事实、knownFacts、问题正文、材料信息。
- AI 响应可能包含 answer、citations snippet、diagnostics。

整改目标：

日志只记录结构化元数据：

```text
requestId
method
path
statusCode
durationMs
userId?
conversationId?
caseId?
errorCode?
upstreamStatus?
```

禁止默认记录：

- question 原文。
- knownFacts 完整内容。
- system prompt。
- answer 全文。
- citation snippet 全文。
- auth token。
- billing 或内部权限字段。

验收要求：

- 默认日志不包含 PII 和 AI 生成正文。
- 如需 debug 内容，必须通过受控 debug 模式、脱敏、截断和权限隔离。

### 4. TransformInterceptor 不能破坏 SSE

当前问题：

- `TransformInterceptor` 会把普通 controller 返回值包装成统一 `ApiResponse`。
- SSE endpoint 需要直接写入事件流，不能被普通 JSON response wrapper 包装。

整改目标：

- SSE endpoint 跳过 `TransformInterceptor`。
- 或只对普通 REST JSON endpoint 启用 transform。
- 流式接口输出严格遵守 `ChatStreamEvent`。

验收要求：

- `/api/chat/agentic/stream` 返回合法 SSE。
- `message_delta` 可以持续到达前端。
- `final` 中返回完整 `AssistantResponse`。
- 不出现 `{ code, message, data }` 包裹 SSE event 的情况。

### 5. 前端不能传 `system_prompt`

当前问题：

- `BffChatRequestDto` 允许前端传 `system_prompt`。
- 这会让用户影响系统 prompt，不适合作为正式产品 API。

整改目标：

- 从普通用户 ChatRequest 中移除 `system_prompt`。
- 如需内部调试，使用单独 admin/debug endpoint 或 feature flag。
- Python prompt 仍由 Python AI 服务内部管理。

验收要求：

- 普通 chat API 不接受 `system_prompt`。
- BFF 不把用户输入拼进系统 prompt。

### 6. BFF 不应继续扩展 AI/文档解析重依赖

当前问题：

- `apps/backend-bff/package.json` 中仍存在 LangChain、PDF/Office parser、TypeORM/vector 相关依赖。
- `src/core/llm`、`src/core/retrieval`、`src/core/vectorization` 更接近 AI 后端能力。

整改目标：

- Stage 03 新功能不再依赖 BFF 内部 LLM/retrieval/vectorization。
- AI、RAG、embedding、citation generation、document parsing 原则上归属 `apps/backend-python`。
- BFF 保留产品 API、DTO、auth、conversation、monitoring、health、policy 展示和 Python client。

验收要求：

- 新 chat 链路不 import `src/core/llm`、`src/core/retrieval`、`src/core/vectorization`。
- 不新增 LangChain/RAG 逻辑到 BFF。
- 后续单独任务评估并清理未使用的重依赖。

### 7. Python client 必须支持 streaming、timeout 和取消透传

当前问题：

- `PythonBackendClient` 只支持普通 JSON request。
- timeout 只能由内部 AbortController 触发。
- 还不能把前端取消或 client disconnect 传递给 Python。

整改目标：

- 增加 `PythonAgentClient.queryAgentic()`。
- 增加 `PythonAgentClient.streamAgentic()`。
- 支持外部传入 `AbortSignal`。
- 区分以下终止状态：
  - `completed`
  - `cancelled`
  - `client_disconnect`
  - `timeout`
  - `upstream_error`

验收要求：

- 用户点击停止后，BFF abort upstream Python request。
- BFF timeout 时返回稳定错误。
- Python upstream error 被映射为稳定 BFF error event。
- monitoring 记录终止原因。

### 8. Citation 流式策略必须固定

当前约定：

- `answer` 通过 `message_delta` 流式显示。
- `citations` 不通过 `citation_delta` 流式发送。
- `citations` 必须在 `final.response.citations` 中一次性返回。

原因：

- citation 通常依赖完整检索、证据筛选、回答生成和校验结果。
- 提前流式发送 citation 可能导致前端显示后又被修正或删除。
- final 后统一渲染 citation 更稳定，也更容易和 `policy` 页面详情联动。

验收要求：

- `ChatStreamEvent` 不包含 `citation_delta`。
- 前端收到 `final` 后统一渲染 citation card。
- citation card 优先跳转内部 policy page，fallback 到 GOV.UK 原文 URL。

### 9. Monitoring 当前只能作为开发期能力

当前问题：

- 内存级 traffic monitoring 重启后丢失。
- 多实例部署时每个实例各自统计。
- 不适合作为生产唯一监控来源。

整改目标：

- Stage 03 保留轻量内存 monitoring 用于开发和演示。
- 输出字段提前兼容 OpenTelemetry/Prometheus。
- 后续生产化时接入集中式日志、指标和 trace。

验收要求：

- Operations 页面可看到开发期请求量、错误率、延迟和 chat 状态。
- 文档明确它不是生产唯一监控来源。

### 10. Legacy `src/bff` 必须停止扩张

当前问题：

- `src/bff` 仍承载 chat、documents、knowledge-base、health、metrics。
- 如果继续在该目录增加功能，会让“BFF 应用内部还有 bff 模块”的命名混乱继续扩大。

整改目标：

- 新模块进入目标目录：`chat`、`python`、`conversations`、`policy`、`monitoring`、`health`。
- 旧 `src/bff` 作为 legacy compatibility area。
- 每迁移一个 controller，就从 `BffModule` 中收敛到对应新 module。

验收要求：

- Stage 03 新能力不进入 `src/bff`。
- `BffModule` 最终只作为兼容层或被移除。

## 目标模块总览

```text
apps/backend-bff/src
  chat/
  conversations/
  users/
  auth/
  cases/
  monitoring/
  audit/
  health/
  policy/                 # 面向用户展示政策页面、结构关系、引用来源和图谱
  import-runs/
  python/
  common/
```

Stage 03 最小落地优先级：

1. `chat`
2. `python`
3. `monitoring`（监控）
4. `common`
5. `health`
6. `conversations` 的对话创建、列表、详情、上下文读取接口
7. `auth`、`users`、`cases` 的最小上下文字段预留
8. `workspaces` 暂不进入 Stage 03 主线，仅作为未来团队/多租户能力保留概念

## 1. Chat 模块

### 定位

`chat` 是 Stage 03 的核心模块，负责把前端对话请求编排成 Python Agentic RAG 调用，并把 Python 响应归一化为前端可稳定消费的产品响应。

### 职责

- 提供非流式对话 API：`POST /api/chat/agentic`。
- 提供流式对话 API：`POST /api/chat/agentic/stream` 或等价 SSE endpoint。
- 校验前端 chat request DTO。
- 加载必要的 conversation/case/user 上下文。
- 调用 `python` 模块中的 Python Agent client。
- 把 Python raw response/event 映射为 BFF `AssistantResponse` 和 `ChatStreamEvent`。
- 处理中断、取消、timeout、upstream error。
- 在 final response 时触发会话消息保存。
- 记录 chat request 的基础监控指标和 audit event。

### 不负责

- 不写 Agentic RAG 节点流程。
- 不做 GOV.UK 检索、reranking、embedding。
- 不在 BFF 重新判断政策答案正确性。
- 不暴露 chain-of-thought、prompt 原文、raw provider trace。

### 建议目录

```text
src/chat/
  chat.module.ts
  chat.controller.ts
  chat.service.ts
  chat-response.mapper.ts
  dto/
    chat-request.dto.ts
    chat-response.dto.ts
    chat-stream-event.dto.ts
```

### 前端契约

请求字段建议：

```ts
type ChatRequest = {
  question: string
  conversationId?: string
  caseId?: string
  knownFacts?: Record<string, unknown>
  selectedCategory?: string
}
```

响应字段建议沿用架构文档中的 `AssistantResponse`。前端不直接依赖 Python `agent_state`。

### 流式事件契约

BFF 对前端只输出稳定事件：

```ts
type ChatStreamEvent =
  | { type: 'progress'; stage: AgentProgressStage; label: string; detail?: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'reliability_delta'; reliability: AssistantResponse['reliability'] }
  | { type: 'final'; response: AssistantResponse }
  | { type: 'error'; error: { message: string; code?: string } }
  | { type: 'done' }
```

正文 `answer` 通过 `message_delta` 流式生成显示；`citations` 在接口结束时通过 `final.response.citations` 统一返回，前端收到 `final` 后再展示引用列表和引用卡片。

### 任务计划

- 梳理现有 `src/bff/controllers/bff-chat.controller.ts` 和 `src/bff/dto/chat.dto.ts`。
- 新建 `src/chat` 模块，但先保持旧 endpoint 可兼容。
- 抽出 `ChatResponseMapper`，集中处理 Python response -> frontend response。
- 增加 streaming endpoint 设计，先完成事件 DTO 和 controller/service 边界。
- 增加 request cancellation 处理：client disconnect 后 abort upstream Python request。
- 增加 timeout/error 状态映射：`completed`、`cancelled`、`timeout`、`client_disconnect`、`upstream_error`。
- 为 controller、mapper、Python client error mapping 增加 focused tests。

### 验收

- 非流式 `/api/chat/agentic` 保持可用。
- 流式 endpoint 能持续输出 progress、message_delta、final、done。
- `final.response.citations` 包含最终引用列表；BFF 不发送独立 `citation_delta`。
- 用户取消请求时，BFF 能终止 Python upstream request 并记录 cancelled/client_disconnect。
- 前端无需理解 Python 内部字段也能渲染答案、引用、可靠性状态和进度。

## 2. Python 模块

### 定位

`python` 模块是 BFF 到 Python AI 服务的唯一基础设施出口。它应提供 typed client，而不是把 `fetch` 分散到多个 controller。

### 职责

- 管理 `PYTHON_BACKEND_URL`、timeout、基础 headers。
- 提供普通 JSON request。
- 提供 streaming request。
- 把 Python upstream error 映射为 BFF 可控异常。
- 支持 AbortSignal 传入，实现前端取消时向 Python 传播取消。
- 隐藏 Python 内部 endpoint 细节。

### 不负责

- 不保存业务数据。
- 不理解政策答案。
- 不把 Python event 原样透传给前端。

### 建议目录

```text
src/python/
  python.module.ts
  python-agent.client.ts
  python-backend.client.ts
  dto/
    python-agentic-request.dto.ts
    python-agentic-response.dto.ts
    python-stream-event.dto.ts
```

### 任务计划

- 从现有 `src/bff/python-backend.client.ts` 抽象出通用 request 能力。
- 增加 `streamAgentic()`，支持 SSE 或 chunked response。
- 增加 AbortController/AbortSignal 参数。
- 保持 `get/post/delete/upload` 对旧 documents/knowledge/import-runs controller 的兼容；对外新模块统一收敛到 `policy`。
- 为 timeout、non-2xx、invalid JSON、stream broken 增加测试。

### 验收

- BFF 所有 Python 调用都通过该模块。
- Python 服务不可用时，前端收到统一错误格式。
- streaming 中断不会导致 Node request 挂起。

## 3. Conversations 模块

### 定位

`conversations` 管理对话线程和消息历史，是 chat 模块的上下文来源和落库目标。

当前产品不需要团队工作区，因此 Stage 03 的 conversation 先挂在用户维度下，并可选关联一个 visa case。用户需要能新开对话、查看历史对话、进入某个对话并读取上下文。

### 职责

- 创建、读取、重命名、归档 conversation。
- 提供用户自己的 conversation 列表。
- 提供 conversation 详情和消息列表。
- 保存 user message、assistant message、system status。
- 维护 conversation 和 user/case 的归属关系。
- 提供 chat 上下文摘要或最近 N 条消息。
- 存储 final answer、citations、reliability、diagnostics 的受控版本。

### 不负责

- 不生成回答。
- 不执行 RAG。
- 不保存完整 chain-of-thought。

### 建议目录

```text
src/conversations/
  conversations.module.ts
  conversations.controller.ts
  conversations.service.ts
  dto/
    create-conversation.dto.ts
    update-conversation.dto.ts
    conversation-list-query.dto.ts
  entities/
    conversation.entity.ts
    message.entity.ts
```

### 任务计划

- 定义 `Conversation`、`Message`、`MessageRole`、`MessageStatus`。
- 定义 `POST /api/conversations`，用于新开一个对话。
- 定义 `GET /api/conversations`，用于查看当前用户的对话列表。
- 定义 `GET /api/conversations/:id`，用于进入某个对话并读取上下文。
- 定义 `PATCH /api/conversations/:id`，用于重命名或归档对话。
- 定义 `GET /api/conversations/:id/messages`，用于分页读取消息。
- 定义 `loadContext(conversationId)` 和 `saveAssistantMessage(...)` service contract。
- Stage 03 可先使用 in-memory 或轻量持久化 adapter，但接口要面向未来数据库。
- 后续接入数据库时再实现分页、搜索、归档、软删除。

### 验收

- ChatService 不直接关心数据存储细节。
- 未来接入数据库不需要改前端 chat 契约。
- conversationId 可以贯穿前端、BFF、Python，但 Python 不拥有 conversation 数据模型。
- 用户可以新开对话、查看历史对话、继续某个对话。
- BFF 能为 chat 请求加载最近消息或上下文摘要。

## 4. Users 模块

### 定位

`users` 管理产品用户资料。用户体系放在 BFF 是合理的，因为它属于产品层，不属于 Agentic RAG 核心能力。

### 职责

- 维护 user profile、偏好和默认对话设置。
- 为 auth/session 提供 user lookup。
- 为 monitoring/audit 提供 userId 维度。
- 控制传给 Python 的最小用户上下文。

### 不负责

- 不把完整用户 profile、billing、token、权限明细传给 Python。
- 不让 Python 判断用户是否能访问某个 conversation/case。

### 建议目录

```text
src/users/
  users.module.ts
  users.controller.ts
  users.service.ts
  dto/
  entities/
    user.entity.ts
```

### 任务计划

- 定义 `CurrentUser` 类型：`id`、`roles?`、`plan?`。
- 明确 `User` 与 `Conversation`、`VisaCase` 的关系。
- Stage 03 可先使用 mock/current anonymous user guard，但 DTO 要预留真实认证。
- 后续接入 Clerk/Auth0/自建 auth 时，不改 Python 协议。

### 验收

- Chat request 能带上 BFF 内部 userId，用于权限、monitoring、audit。
- Python request 不包含敏感用户字段。

## 5. Auth 模块

### 定位

`auth` 负责认证、当前用户注入、访问守卫。Stage 03 不一定要实现完整登录，但必须预留安全边界。

### 职责

- 提供 `AuthGuard`。
- 提供 `@CurrentUser()` decorator。
- 为 case/conversation 权限检查提供用户上下文。
- 为 API 错误返回统一 401/403。

### 不负责

- 不处理 Agentic RAG。
- 不把 auth token 透传给 Python。

### 建议目录

```text
src/auth/
  auth.module.ts
  guards/
    auth.guard.ts
  decorators/
    current-user.decorator.ts
  types/
    current-user.type.ts
```

### 任务计划

- 先定义接口和 decorator。
- Stage 03 开发期可允许 anonymous/dev user。
- 后续接入真实 provider 时替换 guard 实现。
- 增加 e2e 或 controller test 覆盖 401/403 映射。

### 验收

- Controller 不手写解析 token。
- 当前用户上下文可以被 chat、conversations、monitoring、audit 复用。

## 6. Workspaces 模块

### 定位

`workspaces` 暂不进入 Stage 03 主线。当前产品如果不需要团队协作、组织管理或多租户隔离，那么不应该为了架构完整性提前引入该模块。

它可以作为未来扩展保留：当产品需要团队账户、企业客户、成员权限、共享 case、共享 conversation、团队配额或 workspace-level billing 时再加入。

### 职责

- 暂无 Stage 03 必需职责。
- 未来可管理 workspace 和 member。
- 未来可提供 workspace ownership/access check。
- 未来可作为 rate limit、quota、billing 的聚合维度。
- 未来可限制用户只能访问所属 workspace 的 case/conversation。

### 不负责

- 不影响 Python 的检索逻辑，除非未来存在 workspace-specific knowledge source。
- 不把 workspace 内部权限明细传给 Python。

### 建议目录

Stage 03 不创建该目录。未来需要时再增加：

```text
src/workspaces/
  workspaces.module.ts
  workspaces.controller.ts
  workspaces.service.ts
  dto/
  entities/
    workspace.entity.ts
    workspace-member.entity.ts
```

### 任务计划

- Stage 03 不实现。
- ChatRequest 中不默认加入 `workspaceId`。
- 如果未来需要团队能力，再补 `Workspace`、`WorkspaceMember`、`assertWorkspaceAccess(userId, workspaceId)`。
- 后续补 admin/member API。

### 验收

- Stage 03 代码和前端 API 不依赖 workspace。
- 当前 conversation、case 先归属 user。
- Python 不参与 workspace 权限判断；未来即使加入 workspace，也仍由 BFF 判断。

## 7. Cases 模块

### 定位

`cases` 管理用户的签证申请上下文，例如签证路线、国籍、所在地、申请阶段、家庭成员、关键日期和已知事实。

### 职责

- 保存 case profile 和 known facts。
- 给 ChatService 提供 `knownFacts`。
- 管理 case 与 user/conversation 的关系。
- 记录缺失信息和下一步行动。

### 不负责

- 不在 BFF 决定政策答案。
- 不绕过 Python 的 evidence/citation 机制。

### 建议目录

```text
src/cases/
  cases.module.ts
  cases.controller.ts
  cases.service.ts
  dto/
  entities/
    visa-case.entity.ts
```

### 任务计划

- 定义 `VisaCase` 最小字段：route、nationality、location、dependants、stage、knownFacts。
- ChatService 调用 Python 前合并 request knownFacts 和 case knownFacts。
- 将 Python 返回的 missingFacts 写回 case/conversation 的待补充字段。
- 后续增加 case CRUD 和前端 case context panel。

### 验收

- 同一个 conversation 可以关联一个 case。
- 前端对话能基于 case context 提问，但 Python 仍负责政策回答。

## 8. 监控模块

### 定位

监控模块负责 BFF 流量、延迟、错误率、chat 状态和 upstream 状态的观测。工程目录建议命名为 `monitoring`，避免与底层指标实现强绑定。

### 职责

- 记录 API request count、latency、error rate。
- 记录 chat lifecycle：started、completed、cancelled、timeout、client_disconnect、upstream_error。
- 记录 Python upstream latency 和 failure。
- 提供开发期 `GET /api/bff/monitoring` 或兼容旧的 `GET /api/bff/metrics`。
- 后续接入 Prometheus/OpenTelemetry。

### 不负责

- 不保存敏感问题全文作为监控 label。
- 不替代 audit log。

### 建议目录

```text
src/monitoring/
  monitoring.module.ts
  monitoring.controller.ts
  traffic-monitoring.service.ts
  traffic-monitoring.interceptor.ts
```

### 任务计划

- 从 `src/bff/traffic-metrics.*` 迁移到 `src/monitoring`。
- 增加 chat status 维度。
- 增加 upstream Python status 维度。
- 保持当前内存级监控数据作为开发期能力。
- 后续生产化时接入 OpenTelemetry。

### 验收

- 可以看到每条 chat endpoint 的成功、失败、取消、超时统计。
- 不因为 streaming 请求长连接导致 latency 统计异常。

## 9. Audit 模块

### 定位

`audit` 负责记录关键业务行为，用于安全追踪和后续运营排查。

### 职责

- 记录 userId、action、resourceType、resourceId、timestamp、result。
- 记录 chat started/completed/cancelled。
- 记录 case/policy 的关键变更。
- 对敏感内容做裁剪或 hash。

### 不负责

- 不保存完整回答生成过程。
- 不保存 chain-of-thought。
- 不作为监控指标聚合系统。

### 建议目录

```text
src/audit/
  audit.module.ts
  audit-log.service.ts
  dto/
  entities/
    audit-log.entity.ts
```

### 任务计划

- 定义 `AuditLogService.record(event)`。
- Stage 03 可先 no-op 或写开发日志。
- 后续接数据库表。
- 和 chat cancellation/error 状态打通。

### 验收

- 关键 chat 行为可以被追踪。
- 审计日志不包含不该暴露的 AI 内部 trace。

## 10. Health 模块

### 定位

`health` 提供 BFF 自身和 Python upstream 的健康状态。

### 职责

- `GET /api/bff/health` 返回 BFF 进程状态。
- `GET /api/health` 或 `GET /api/python/health` 返回 Python upstream 状态。
- 返回 build/version、uptime、Python reachable、latency。

### 不负责

- 不执行昂贵的 RAG 测试。
- 不暴露敏感配置。

### 建议目录

```text
src/health/
  health.module.ts
  health.controller.ts
  health.service.ts
```

### 任务计划

- 从 `src/bff/controllers/bff-health.controller.ts` 拆出。
- 明确 BFF health 与 upstream health 的区别。
- 增加 timeout，避免 health check 卡死。

### 验收

- 前端或运维能区分 BFF 正常但 Python 不可用的情况。

## 11. Policy 模块

### 定位

`policy` 是面向前端和用户的政策展示模块。它整合原本容易混淆的 `documents` 与 `knowledge-base` 概念，目标是让用户能够看到系统中已抽取的 GOV.UK 政策页面、页面结构关系、引用来源和未来知识图谱。

当前产品语义里，不再把普通用户暴露给“知识库管理”。用户看到的是政策本身，而不是知识库容器、索引任务或导入任务。

该模块可以从 Python 已抽取和存储的政策 JSON 读取数据，包括页面标题、URL、分类、父子关系、章节结构、更新时间和引用入口。

### 合并后的语义

```text
policy = 用户可见的政策页面 + 页面结构 + citation source + 图谱数据 + 只读系统来源状态
```

系统内部仍然可以有“默认 GOV.UK 语料库/索引状态”的概念，但 BFF 不把它作为普通用户可管理模块单独暴露。前端如果需要显示来源状态，只显示只读信息，例如“政策数据来自 GOV.UK，最后同步时间 ...”。

### 职责

- 提供政策文档列表、详情和筛选 API。
- 提供 GOV.UK 页面父子关系、上级页面、子页面、相关页面 API。
- 提供面向前端知识图谱的 graph 数据：nodes、edges、group/category、depth、relationshipType。
- 对 Python 已抽取的 JSON 数据做产品层字段裁剪和归一化。
- 提供 citation/document source lookup，让对话答案中的 citation 可以跳转到政策页面详情。
- 提供只读政策数据来源状态：最后同步时间、页面数量、索引可用性。
- 只暴露当前 Python active API 或本地已持久化 JSON 中真实存在的数据。

### 不负责

- 不在 BFF 做文档解析、chunking、embedding。
- 不绕过 Python ingestion/retrieval pipeline。
- 不在 BFF 重新爬取 GOV.UK。
- 不在 BFF 判断政策内容正确性。
- 不把知识图谱关系当作 RAG 检索逻辑的替代品。
- 不向普通用户开放创建、删除、切换、重建知识库的能力。
- 不让用户决定对话使用哪个政策知识库。

### 建议目录

```text
src/policy/
  policy.module.ts
  policy.controller.ts
  policy.service.ts
  dto/
    policy-page-list-query.dto.ts
    policy-page-detail.dto.ts
    policy-graph.dto.ts
    policy-source-status.dto.ts
  mappers/
    policy-page.mapper.ts
```

### 任务计划

- 从 `src/bff/controllers/bff-documents.controller.ts` 和 `src/bff/controllers/bff-knowledge-base.controller.ts` 梳理现有能力，最终对外收敛为 `policy` 模块。
- 梳理 Python 当前已存储的 GOV.UK JSON 数据结构：页面 ID、URL、title、parent、children、breadcrumbs、sections、metadata。
- 定义 BFF 对前端的 `PolicyPage` DTO。
- 定义 BFF 对前端的 `PolicyGraph` DTO。
- 定义只读 `PolicySourceStatus` DTO，用于显示 GOV.UK 数据来源、最后同步时间和索引状态。
- 设计接口：
  - `GET /api/policy/pages`：政策页面列表。
  - `GET /api/policy/pages/:id`：政策页面详情。
  - `GET /api/policy/pages/:id/relations`：父级、子级、相关页面。
  - `GET /api/policy/graph`：知识图谱节点和边。
  - `GET /api/policy/by-url`：按 GOV.UK URL 查找页面。
  - `GET /api/policy/source-status`：只读政策数据来源和索引状态。
- 如果当前 Python 没有 upload/delete active API，BFF 不伪造用户上传/删除接口。
- 后续若支持用户上传材料，应另开 `files` 或 `user-documents` 模块，避免和政策文档混在一起。

### 验收

- 前端能显示政策页面列表和详情。
- 前端能根据父子关系显示政策结构树。
- 前端能拿到 graph nodes/edges，用于知识图谱视图。
- 对话 citation 能跳转到对应政策文档详情。
- 前端可以显示只读政策来源状态，但不能管理知识库。
- BFF 不承担 GOV.UK 抽取、解析、embedding 或 policy reasoning。

## 12. Import Runs 模块

### 定位

`import-runs` 展示导入/同步任务状态，主要用于开发、运营和知识库管理界面。

### 职责

- 代理 Python import runs API。
- 提供任务状态、开始时间、结束时间、错误摘要。
- 后续可与 monitoring/audit 关联。

### 不负责

- 不执行 ingestion。
- 不直接操作向量库。

### 建议目录

```text
src/import-runs/
  import-runs.module.ts
  import-runs.controller.ts
  import-runs.service.ts
  dto/
```

### 任务计划

- 从 `src/bff/controllers/bff-import-runs.controller.ts` 迁移。
- 保持只读查询优先。
- 后续如需要触发导入任务，应先确认 Python active API 和权限边界。

### 验收

- 导入任务状态可以从前端或管理页查看。
- BFF 不直接承担数据导入执行。

## 14. Common 模块

### 定位

`common` 放跨模块基础设施：错误、DTO、interceptor、filter、decorator、constants、types。

### 职责

- 统一错误格式。
- request id / trace id。
- validation pipe。
- pagination DTO。
- typed API result。
- shared decorators。

### 不负责

- 不放业务服务。
- 不变成新的“大杂烩 BFF 模块”。

### 建议目录

```text
src/common/
  constants/
  decorators/
  dto/
  errors/
  filters/
  guards/
  interceptors/
  middleware/
  pipes/
  types/
  utils/
```

### 任务计划

- 保持现有 common 目录。
- 增加 chat stream event 相关通用 helper 时优先放在 `chat`，只有跨模块复用才放 common。
- 对 error response 做统一 contract。

### 验收

- Controller/service 不重复写错误包装和 request id 逻辑。
- common 不包含 Python policy/RAG 业务逻辑。

## 15. Legacy Core 模块处理计划

当前 `src/core` 下存在：

```text
src/core/agent
src/core/chat
src/core/llm
src/core/mcp
src/core/multiagent
src/core/retrieval
src/core/vectorization
src/core/workflow
```

这些目录需要单独评估，不建议在 Stage 03 继续扩展。

### 处理原则

- 与 Agentic RAG、retrieval、embedding、LLM provider 直接相关的能力，原则上应归属 `apps/backend-python`。
- 如果 BFF 仍需要调用这些能力，应改造成 `python` client 或产品 API adapter。
- 不在 Stage 03 做大规模删除，避免破坏现有功能。
- 每次迁移前确认是否仍被 `AppModule` 或前端 API 使用。

### 任务计划

- 用依赖扫描确认 `src/core/*` 当前被哪些 module import。
- 将仍在用的 endpoint 标记为 legacy。
- 对 AI 核心能力制定后续迁移任务。
- 对明显未挂载、未使用的模块，在单独清理任务中处理。

### 验收

- Stage 03 新 chat 链路不依赖 BFF 内部 LLM/retrieval/vectorization。
- BFF 与 Python 的 AI 能力边界清晰。

## Stage 03 推荐实施顺序

1. 保持旧 `BffModule` 可运行，先新增 `chat`、`python`、`monitoring` 目标模块骨架。
2. 把 `/api/chat/agentic` 的内部实现切换为 `ChatService -> PythonAgentClient -> ChatResponseMapper`。
3. 增加 streaming endpoint 和 `ChatStreamEvent` DTO。
4. 增加 cancellation/timeout/upstream error 状态映射。
5. 把 traffic metrics 从 `src/bff` 迁移到 `src/monitoring`，并逐步改名为 traffic monitoring。
6. 把 health 拆成 BFF health 和 Python upstream health。
7. 为 conversations/users/auth/cases 先建立接口和上下文类型，不急于一次性接数据库。
8. policy/import-runs 继续代理 Python active API 或读取已持久化政策 JSON，后续逐步迁出 `src/bff/controllers`。

## Verification Plan

每个阶段建议执行：

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test
```

如果 monorepo filter 当前仍使用旧 package 名称，则按实际 `package.json` 名称执行等价命令。

核心验收用例：

- `POST /api/chat/agentic` 非流式返回稳定 `AssistantResponse`。
- `POST /api/chat/agentic/stream` 能返回 progress、message_delta、final、done。
- 前端在 `message_delta` 阶段显示正文流，在 `final` 阶段统一接收 citations 和 reliability。
- 前端取消请求后，BFF 终止 upstream Python request。
- Python timeout 时，BFF 返回稳定错误，不泄漏内部 stack。
- 监控模块能记录 success、error、timeout、cancelled。
- BFF 不向 Python 传递完整 user profile、auth token、billing 或内部权限字段。

# Stage 03 计划

## 方法

从契约开始向内实现：

1. 冻结前端可依赖的 BFF chat contract。
2. 在 BFF 中归一化 Python Agentic RAG 响应，同时保留 citation 和 reliability 信号。
3. 将前端 chat state 和 UI 接到该契约。
4. 明确加入或延期 streaming。
5. 验证端到端链路，并记录剩余生产化缺口。

## Workstream 1：契约

- 定义 `BffAgenticChatRequestDto`。
- 定义 response interface 或 DTO，区分：
  - 用户可见回答内容；
  - citations；
  - conversation context；
  - reliability summary；
  - 可选 developer diagnostics。
- 决定 Stage 03 是否交付 SSE streaming，或只交付非流式。
- 记录 Python `RAGQueryResponse` 到 BFF response 的字段映射。

## Workstream 2：BFF

- 将 `/chat/agentic` 从 raw proxy 改为 service 调用 Python 并映射响应。
- 仅在仍有对比价值时保留 `/chat/rag`；否则将 `agentic` 作为默认产品路径，并记录 legacy routes。
- 添加聚焦测试：
  - 请求校验；
  - Python 成功响应归一化；
  - timeout/downstream error mapping；
  - metrics 仍被记录。
- 如果选择 streaming，则添加 `/chat/agentic/stream`，并输出 typed SSE events：`message_delta`、`citation_delta`、`final`、`error` 和 `done`。
- 为 streaming relay 增加取消传播：
  - 监听前端连接关闭；
  - abort upstream Python fetch；
  - 停止 SSE 写入；
  - 在 metrics 中记录 `cancelled` 或 `client_disconnect`。

## Workstream 3：前端

- 更新 API response types，使其匹配 BFF chat contract。
- 更新 `useChatStore`，一致处理 final response、clarification、reliability、cancellation 和 retry。
- 更新 chat message components，展示：
  - answer markdown；
  - citations；
  - clarification prompt；
  - reliability/evidence state；
  - failed/cancelled states。
- 保留 `AbortController` 模式；用户点击停止时取消当前请求，并把 partial answer 标记为 cancelled。
- 保持 conversation context 更新明确且有边界。
- 检查 assistant 文案和编码问题。

## Workstream 3.1：非 Chat BFF 接入与页面规划

目标是把 `conversations`、`policy`、`monitoring` 和 `health` 从静态或本地状态页面迁移成 BFF 数据驱动页面。先调通接口和基础状态，再做高级筛选、图谱和细节交互。

### API endpoint 封装

新增或替换以下前端 API 文件：

- `apps/frontend/src/api/endpoints/conversations.api.ts`
  - `POST /api/conversations`
  - `GET /api/conversations?status=&limit=&offset=`
  - `GET /api/conversations/:id`
  - `GET /api/conversations/:id/messages`
  - `PATCH /api/conversations/:id`
- `apps/frontend/src/api/endpoints/policy.api.ts`
  - `GET /api/policy/pages?category=&limit=&offset=`
  - `GET /api/policy/pages/:id`
  - `GET /api/policy/pages/:id/relations`
  - `GET /api/policy/graph`
  - `GET /api/policy/by-url?url=`
  - `GET /api/policy/source-status`
- `apps/frontend/src/api/endpoints/monitoring.api.ts`
  - `GET /api/bff/monitoring`
  - keep `GET /api/bff/metrics` only as a legacy alias during migration
- `apps/frontend/src/api/endpoints/health.api.ts`
  - `GET /api/bff/health`
  - `GET /api/python/health`

`apps/frontend/src/types/api.ts` 增加 `ConversationSummary`、`ConversationMessage`、`ConversationListResponse`、`PolicyPage`、`PolicyPageRelations`、`PolicyGraph`、`PolicySourceStatus`、`MonitoringSnapshot`、`BffHealth`、`PythonHealth`。组件只使用这些 BFF-facing types，不直接使用 Python raw response。

### Assistant 内置 Conversations

不保留独立对话记录页面。对话历史只作为 AI 问答页面右侧的最近对话列表出现。

保留路由：

- `/workspace/assistant`
- `/workspace/assistant/:conversationId`

兼容重定向：

- `/workspace/conversations` -> `/workspace/assistant`
- `/workspace/conversations/:conversationId` -> `/workspace/assistant/:conversationId`
- `/conversations/:conversationId` -> `/workspace/assistant/:conversationId`

页面安排：

- `AssistantView`
  - 右侧 `RecentConversationsCard` 显示 BFF active conversation summaries。
  - 进入 `/workspace/assistant/:conversationId` 时，从 BFF 拉取 conversation detail 和 messages。
  - 当前 streaming 消息继续存在 Zustand 中；BFF 返回的历史消息作为 server snapshot。
  - 新建对话优先调用 `POST /api/conversations`，成功后导航到 `/workspace/assistant/:conversationId`。

状态策略：

- `useConversationStore` 保留当前选中 id、正在发送的 optimistic message 和输入上下文。
- BFF conversation list/messages 作为权威历史来源，右侧列表不提供独立管理页。
- 后续如果引入 TanStack Query，可把 list/detail/messages 移到 server-state cache；本阶段先用轻量 Zustand + API actions。

### Policy Library 页面和路由

保留路由：

- `/workspace/policy-library`

新增 URL state：

- `?pageId=<id>`
- `?category=<category>`
- `?view=list|graph`

页面安排：

- 顶部 source status band：GOV.UK source status、pageCount、activeKnowledgeBaseId、lastCheckedAt。
- 左侧筛选：category、搜索输入、本页结果计数。
- 中间列表：policy pages，显示 title、category/subcategory、pageType、GOV.UK link。
- 右侧详情：选中 page、relations、parent/related pages、open GOV.UK。
- graph 视图：先用 lightweight node/edge list 或简化结构图，不引入新图谱依赖；后续再升级可视化。

普通用户 UI 不提供知识库创建、删除、重建索引或同步按钮。

### Operations 页面

保留路由：

- `/workspace/operations`

页面安排：

- Health cards：BFF health、Python health、Policy source status。
- Monitoring cards：totalRequests、totalErrors、errorRate、uptimeSeconds。
- Chat lifecycle：completed、cancelled、timeout、upstream_error、client_disconnect。
- Upstream table：python operation、avgDurationMs、errorRate、timeoutCount、cancelledCount。
- Routes table：method、path、count、avgDurationMs、maxDurationMs、errorRate、lastStatusCode、lastSeenAt。
- Recent requests：最近请求列表，用于 smoke test 和排错。
- Controls：手动 refresh、15s auto refresh toggle。

### 实施顺序

1. Types 和 API endpoint 封装。
2. Monitoring/Health 接入，因为它最容易验证 BFF 是否通。
3. Conversations 接入，使 Assistant 历史从 BFF id 和 BFF messages 恢复。
4. Policy Library 接入，只读列表、详情、relations、source status。
5. 引用点击联动：citation 有 `policyPageId` 时导航到 `/workspace/policy-library?pageId=...`，否则打开 GOV.UK URL。
6. 构建、lint、BFF build；服务可用时做 browser smoke。

## Workstream 3.5：Python Streaming Cancellation

- 在 Python streaming endpoint 中处理 client disconnect 和 task cancellation。
- `AgentV2Service.stream_query()` 应在取消时停止继续执行后续节点或 token 输出。
- 取消路径必须释放 DB session、retrieval resources 和 provider stream。
- 如果底层 LLM provider 不支持立即取消，应记录限制，并确保最终不会向已关闭连接继续写入。

## Workstream 4：运维与归属

- 将 traffic metrics 保留在 BFF，并把当前 snapshot 暴露给前端 operations views。
- 为未来 authenticated user/workspace ownership 保留扩展点：`userId`、`workspaceId`、`caseId` 和 `conversationId`，但本阶段不要求完整 auth。
- 确保 logs 和 metrics 不暴露 secrets 或不必要的个人数据。

## Workstream 5：验证

- 运行前端 build。
- 运行 BFF build 和聚焦 tests。
- 运行聚焦 Python backend tests，或记录 blocker。
- 如果服务可用，做 smoke test：
  frontend -> BFF -> Python Agentic RAG -> BFF response -> frontend render。

## 备选方案

- 先交付非流式。这更简单，如果 Python 当前不做 token streaming，也更符合实际。UI 仍可提供可靠 loading、cancellation 和 retry 状态。
- Stage 03 就交付 BFF SSE wrapper。这样匹配现有前端 client，但只有在它确实改善体验，或能为真实 Python streaming path 铺路时才值得做。

推荐初始决策：先实现稳定的非流式契约，baseline integration 通过后再加入 streaming。

## 当前首个实现切片：Case Context Integration

### 1. 前端 Cases API

- 在 BFF-facing API types 中增加紧凑的 `VisaCase`、创建/更新请求和列表响应类型。
- 新增 `apps/frontend/src/api/endpoints/cases.api.ts`，封装 create、list、get 和 update。
- 从 `apps/frontend/src/api/index.ts` 统一导出，不让页面直接拼 URL。

### 2. 当前申请创建与恢复

- 创建前端申请时先创建 BFF Case，再用返回的服务端 ID 建立或关联本地 workflow。
- 启动时验证已保存的服务端 Case；不存在时使用固定开发用户的 active Case 列表恢复，仍不存在才创建。
- 为创建、恢复和保存增加可见的 loading、error 和 retry，避免网络重试产生重复 Case。
- 首次只同步 BFF 已支持的已确认核心字段；workflow steps、materials、proposals 和 versions 继续留在前端本地 adapter。

### 3. Conversation 与 Chat 绑定

- 新建 conversation 时传入当前 `caseId`。
- 非流式和 SSE chat payload 都传入相同 `caseId`。
- 打开历史 conversation 时校验其 Case 与当前申请一致；不一致时不静默混用上下文。
- 前端不传 `userId` 或 `x-user-id`；固定开发用户仍由 BFF Guard 注入。

### 4. 事实确认边界

- BFF 只把 Case 中已确认 facts 合并进 Python 请求。
- Python 提取出的新事实可更新 BFF 的候选上下文，但前端正式 workflow 只能通过 proposal 审核后更新。
- 对 tentative、uncertain、conflicting facts 保留明确状态，避免 AI 输出直接覆盖用户已确认字段。

### 5. 验证门槛

- `pnpm --filter ./apps/frontend build`
- `pnpm --filter ./apps/backend-bff build`
- `pnpm --filter ./apps/backend-bff test -- --runInBand`
- 若 Python contract 有改动，运行聚焦 endpoint 和 conversation-memory tests。
- 浏览器 smoke：创建/恢复 Case -> 新建绑定 Case 的 conversation -> 提问 -> 显示引用和回答 -> 生成 proposal -> 刷新后恢复。
- 验证失败路径：BFF Case 不存在、Case 不属于当前用户、服务重启导致内存数据丢失、重复点击创建。

### 后续顺序

1. 完成上述 Case context integration 和真实 smoke。
2. 将 BFF 的结果后切片 SSE 替换为 Python 原生 streaming relay，并验证取消传播。
3. 把 BFF Case/Conversation 从内存存储迁移到数据库。
4. 再设计完整 `CaseWorkflow` 的服务端持久化模型，避免让 AI 上下文 DTO 承担全部产品领域状态。

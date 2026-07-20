# Stage 03 分析

## 已检查文件

- `docs/tasks/README.md`
- `docs/tasks/stage-01-frontend-foundation/README.md`
- `docs/tasks/stage-02-backend-rebuild/README.md`
- `docs/tasks/stage-02-backend-rebuild/tasks.md`
- `apps/frontend/src/views/assistant/AssistantView.tsx`
- `apps/frontend/src/components/chat/ChatWindow.tsx`
- `apps/frontend/src/store/useChatStore.ts`
- `apps/frontend/src/store/useConversationStore.ts`
- `apps/frontend/src/types/api.ts`
- `apps/frontend/src/api/endpoints/chat.api.ts`
- `apps/frontend/src/api/sse/chatStreamClient.ts`
- `apps/backend-bff/src/chat/chat.controller.ts`
- `apps/backend-bff/src/chat/chat.service.ts`
- `apps/backend-bff/src/chat/chat-response.mapper.ts`
- `apps/backend-bff/src/chat/dto/chat-request.dto.ts`
- `apps/backend-bff/src/chat/dto/chat-response.dto.ts`
- `apps/backend-bff/src/chat/dto/chat-stream-event.dto.ts`
- `apps/backend-bff/src/python/python-agent.client.ts`
- `apps/backend-bff/src/monitoring/traffic-monitoring.service.ts`
- `apps/backend-python/app/api/chat.py`
- `apps/backend-python/app/schemas/chat.py`

## 当前前端状态

前端已有 workspace assistant route，并通过 Zustand persistence 保存对话模型。`useChatStore` 会提交用户消息、创建 assistant placeholder、先尝试 `streamVisaAssistant`，如果没有 streamed text 再 fallback 到 `queryVisaAssistant`。

API client 已经指向 `VITE_BFF_URL`，非流式请求调用 `/chat/{mode}`，Streaming client 期待 `/chat/{mode}/stream`。当前 BFF Stage 03 主线已经落在 `/chat/agentic` 和 `/chat/agentic/stream`，前端需要停止把 `rag` 作为同等主线接入口，除非 BFF 后续明确补齐对应 route。

前端 `QueryResponse` 和 `AgentState` 仍接近 Python-style snake_case，例如 `agent_state`、`retrieval_count`、`source_id`。当前 BFF DTO 已经输出 camelCase 字段，例如 `agentState`、`retrievalCount`、`sourceId`、`sectionTitle`。Stage 03 前端接入前必须先统一类型和 mapper。

部分 UI 文案在终端输出中出现 mojibake，后续 UI 打磨时需要做编码和文案检查。

## 当前 BFF 状态

当前 BFF 已迁移到 `apps/backend-bff/src/chat`，由 `ChatController -> ChatService -> PythonAgentClient -> ChatResponseMapper` 处理产品级 agentic chat 链路。

- `POST /chat/agentic`
- `POST /chat/agentic/stream`

非流式 route 返回 `AgenticChatResponseDto`，stream route 输出稳定 SSE event：`progress`、`message_delta`、`final`、`error`、`done`。引用不再作为 `citation_delta` 单独流出，而是在 `final.response.citations` 中一次性返回。

`TrafficMonitoringService` 已能记录 chat lifecycle，包括 completed、timeout、cancelled、upstream_error 和 client_disconnect 等状态。前端 Operations 仍需要按最终 monitoring contract 对齐。

## 当前 Python 状态

Python 暴露 `POST /api/chat/agentic`，返回 `RAGQueryResponse`：

- `question`
- `answer`
- `citations`
- `retrieval_count`
- `agent_state`
- 可选 `conversation_id`

Python `AgentState` 很丰富，包含 route selection、facts、reflection、evidence review、retrieval traces、run traces、token usage 和 failure diagnostics。这说明 Python 已经适合作为政策回答引擎，BFF/frontend 需要决定哪些是公开产品契约，哪些是内部 diagnostics。

## 主要缺口

- 前端 response types 尚未对齐当前 BFF `AgenticChatResponseDto`。
- 前端 SSE parser 仍期待 `citation_delta`，需要改为只消费 BFF 标准事件。
- 前端仍保留 `/chat/rag` 主线假设，当前 BFF Stage 03 只交付 `/chat/agentic`。
- 前端已有 BFF metrics plumbing，但 assistant UI 还需要完整的 reliability/citation/clarification 体验。
- 对话持久化目前以前端本地状态为主；BFF 已有 conversations 模块雏形，但真实 auth/database ownership 仍属于后续 Stage 04。
- Stage 02 有大量 dirty Python backend files，因此 Stage 03 分支准备应等这些改动被 commit、stash 或明确带入后再进行。

## 风险

- 直接暴露 Python raw traces 会泄漏实现细节，也会让前端依赖不稳定内部结构。
- 隐藏过多 `agent_state` 会削弱 citations、clarification 和 reliability UX。
- 如果 Python 还没有真实 token streaming，强行实现 streaming wrapper 可能只会增加复杂度。
- 本地完整集成验证可能被数据库、vector index 或 model provider 可用性阻塞。

## 2026-07-19：当前申请与 AI 上下文断点

固定开发用户模式已经建立，基础链路 `frontend -> BFF -> Python Agent` 也已存在。当前最优先的缺口位于 Case 上下文，而不是用户认证或基础 chat route：

- 前端 `useApplicationStore` 仍把完整 `CaseWorkflow` 持久化在浏览器本地，没有调用 BFF `/cases`。
- 前端创建 conversation 时没有传入当前申请对应的 `caseId`。
- 前端非流式和 SSE chat payload 都没有携带 `caseId`。
- BFF 的 conversation DTO 和 chat DTO 已支持 `caseId`，`ChatService` 也已经能据此合并 Case facts，并把 Python 提取出的 facts 同步回 Case；现有能力尚未被前端接通。
- BFF Case 与 Conversation 当前使用内存存储，重启服务后数据会丢失，但这不阻塞当前单用户端到端验证。
- BFF `/chat/agentic/stream` 当前等待完整 Python 回答后再切片输出，并不是真正的上游 token streaming。

### 两端 Case 模型边界

前端 `CaseWorkflow` 包含字段、步骤、材料、proposal、版本和活动记录；BFF `VisaCase` 只包含路线、阶段、地点、家属、已知事实和缺失事实等紧凑 AI 上下文。首个接入切片不能把整个前端 workflow 强行塞进当前 BFF DTO。

本阶段采用以下边界：

- BFF Case 负责服务端 `caseId`、所有权和已确认的 AI 上下文。
- 前端暂时继续负责完整 workflow、proposal 草稿、版本和材料等富状态。
- 前端保存 BFF 返回的 Case ID，可直接作为本地 workflow ID，或增加明确的 `serverCaseId`；不能另外生成一个无法关联的 ID。
- 首批只同步 BFF 已支持的核心字段：title、route、location、stage、dependants 和 confirmed `knownFacts`。
- AI 提议和用户尚未确认的字段不能作为 confirmed facts 写入 BFF Case；它们仍先进入前端 proposal 审核。
- 完整 workflow 的服务端持久化契约在端到端链路稳定后单独设计，不在首个切片中隐式扩展。

### 下一项任务结论

下一项实现是“Case context integration”：新增前端 Cases API adapter，创建/恢复当前 BFF Case，把该 ID 绑定到 conversation，并在所有 chat 请求中传递 `caseId`。完成后用一个真实问题验证：已确认申请事实进入 BFF -> BFF 合并上下文 -> Python 回答并提取事实 -> BFF 更新 Case -> 前端只生成待确认 proposal。

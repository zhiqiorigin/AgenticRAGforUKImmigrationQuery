# Chat 模块实现记录

Stage 03 第一个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/chat`，由 `ChatController -> ChatService -> PythonAgentClient -> ChatResponseMapper` 处理产品级 agentic chat 链路。
- 新建最小 `apps/backend-bff/src/python`，提供 `PythonAgentClient` 供 chat 模块调用 Python `/api/chat/agentic`。
- `/api/chat/agentic` 改为 BFF 归一化响应，不再由 `BffChatController` raw proxy。
- `/api/chat/agentic/stream` 提供 SSE 事件：`progress`、`message_delta`、`final`、`error`、`done`。
- `answer` 通过 `message_delta` 输出；`citations` 只在 `final.response.citations` 一次性返回。
- 请求 DTO 不接受普通用户传入 `system_prompt`。
- BFF response mapper 只暴露公开 agent 状态，不透出 chain-of-thought、prompt、raw trace、tool calls、retrieval trace 或 provider token log。
- Python timeout、cancelled、upstream error 映射为稳定 BFF 错误；stream 路由监听 client disconnect 并 abort upstream 请求。
- 移除 `main.ts` 中重复全局 interceptor/filter 注册，避免 SSE 被额外包装。

## 当前限制

- Python 当前只提供非流式 `/api/chat/agentic`。因此 BFF stream 第一版是兼容式 SSE：先发送公开进度事件，等待 Python 完成后将最终 `answer` 切成 `message_delta`，最后通过 `final.response.citations` 返回 citations。
- 后续 Python 如果提供真实 agent lifecycle / token streaming，只需要替换 `PythonAgentClient` 的上游读取逻辑，并保持 BFF 对前端的 SSE contract 不变。

## 验证

- `pnpm --filter ./apps/backend-bff build` 通过。
- `pnpm --filter ./apps/backend-bff test` 通过。

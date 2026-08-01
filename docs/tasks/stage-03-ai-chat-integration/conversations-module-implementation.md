# Conversations 模块实现记录

Stage 03 第三个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/conversations`：
  - `conversations.module.ts`
  - `conversations.controller.ts`
  - `conversations.service.ts`
  - `dto/create-conversation.dto.ts`
  - `dto/update-conversation.dto.ts`
  - `dto/conversation-list-query.dto.ts`
  - `entities/conversation.entity.ts`
- 新增 BFF 会话 API：
  - `POST /api/conversations`
  - `GET /api/conversations`
  - `GET /api/conversations/:id`
  - `GET /api/conversations/:id/messages`
  - `PATCH /api/conversations/:id`
- `ChatService` 已接入 `ConversationsService`：
  - 前端传入的 BFF `conversationId` 会先映射为 Python `conversation_id`。
  - 如果 BFF conversation 尚未绑定 Python conversation，首次调用 Python 时不会把本地 id 传给 Python，避免 Python 侧 `Invalid conversation_id`。
  - Python final response 返回 `conversation_id` 后，BFF 会保存为 `pythonConversationId`。
  - 每次 agentic chat 完成后，BFF 保存 user message 和 assistant message。
  - BFF 对前端返回的 `conversationId` 归一为 BFF conversation id，Python memory id 保存在 BFF conversation detail 中。
- `ChatResponseMapper` 增加公开 `extractedFacts` 字段，用于 conversation context，不暴露 raw trace / prompt / chain-of-thought。

## 当前边界

- 当前 `ConversationsService` 使用 in-memory adapter，仅适合 Stage 03 开发联调和接口固化。
- 重启 BFF 后会话记录会丢失。
- 后续接数据库时，应保持 controller/service contract 不变，替换 `ConversationsService` 内部存储实现。
- Python 仍然拥有 Agentic RAG memory 的真实执行历史；BFF conversation 是产品会话层，用于前端列表、消息展示、上下文和未来权限控制。

## 验证

- `pnpm --filter ./apps/backend-bff test` 通过。
- `pnpm --filter ./apps/backend-bff build` 通过。

新增 focused tests：

- `src/conversations/conversations.service.spec.ts`
- `src/chat/chat.service.spec.ts`

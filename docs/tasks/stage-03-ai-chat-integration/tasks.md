# Stage 03 任务

## 总任务

- [ ] 完成 workspace assistant 的 frontend -> NestJS BFF -> Python Agentic RAG 集成，并明确职责边界和验证门槛。

## Kickoff

- [x] 检查当前任务索引和前序阶段记录。
- [x] 检查前端 assistant state、API clients 和 chat UI 入口。
- [x] 检查 BFF chat controller、DTO、Python client 和 traffic metrics。
- [x] 检查 Python chat API 和 response schema。
- [x] 创建 Stage 03 requirements、analysis、plan 和 tasks 文档。
- [ ] 在 Stage 02 dirty work 处理完成后，切换或创建 `stage-03-ai-chat-integration` 分支。

## 契约

- [ ] 定义 BFF 产品 chat request 和 response contract。
- [ ] 记录 `RAGQueryResponse` 的 Python-to-BFF 字段映射。
- [ ] 决定并记录 Stage 03 是否交付 SSE streaming，或只做非流式。
- [ ] 定义前端安全的 reliability summary 字段。
- [ ] 定义 traces、token usage 和 retrieval details 的 developer diagnostics 暴露策略。
- [ ] 定义 `progress` SSE event 和 Agentic RAG 公开阶段枚举。
- [ ] 定义 Python 内部 agent lifecycle events 到 BFF progress stages 的映射。

## BFF

- [ ] 为产品 agentic path 添加 chat application service，替代 controller raw proxy。
- [ ] 添加 agentic chat request 和 normalized response 的 DTO/interfaces。
- [ ] 从 Python 保留 citations、conversation ID、clarification state 和 reliability summary。
- [ ] 将 Python timeout 和 failure responses 映射为稳定前端错误。
- [ ] 添加 success、validation、timeout、downstream failure 和 normalization 测试。
- [ ] 保持 chat endpoints 的 traffic metrics 生效。
- [ ] 仅在 streaming 决策要求时添加 `/chat/agentic/stream`。
- [ ] 在 BFF streaming relay 中处理前端连接关闭，并 abort upstream Python 请求。
- [ ] 在 metrics 中区分 completed、cancelled、timeout、client_disconnect 和 upstream_error。
- [ ] 在 BFF streaming relay 中把 Python 内部事件映射为稳定 `progress` event。
- [ ] 确保普通 chat stream 不透出 chain-of-thought、prompt、raw trace 或 provider token log。

## 前端

- [x] 将前端 API types 更新为 BFF chat contract。
- [x] 根据 streaming 决策更新 `queryVisaAssistant` 和 `streamVisaAssistant`。
- [x] 更新 chat store 的 context handling，覆盖 `conversation_id`、extracted facts、missing facts、selected route/category 和 prior intent。
- [x] 在 assistant messages 中清晰展示 citations。
- [x] 将 clarification-needed responses 渲染为正常 assistant 下一步。
- [x] 展示 reliability/evidence status，但不暴露 raw internal traces。
- [ ] 改进 failed、timeout、cancellation 和 retry states。
- [x] 用户点击停止时 abort 当前请求，保留 partial answer，并标记为 cancelled。
- [x] 确认取消后不会继续追加旧请求返回的 token 或 final response。
- [x] 在 assistant message 等待区展示当前公开进度阶段。
- [x] 确认进度 UI 只展示阶段 label，不展示模型私有思维链。
- [ ] 检查 assistant UI 文案，并修复发现的 mojibake 或编码问题。
- [ ] 验证桌面和移动端 assistant 布局。

## 前端非 Chat BFF 接入

- [x] 在 `types/api.ts` 增加 conversations、policy、monitoring、health 的 BFF-facing types。
- [x] 新增 `api/endpoints/conversations.api.ts`。
- [x] 新增 `api/endpoints/policy.api.ts`。
- [x] 新增 `api/endpoints/monitoring.api.ts`，并将旧 `metrics.api.ts` 迁移为兼容入口或删除。
- [x] 新增 `api/endpoints/health.api.ts`。
- [x] 更新 `api/index.ts` 导出新 endpoints。
- [x] 将 `OperationsView` 接入 `/bff/monitoring`、`/bff/health`、`/python/health` 和 `/policy/source-status`。
- [x] 在 `OperationsView` 增加 health cards、chat lifecycle、upstream table、recent requests、手动刷新和自动刷新状态。
- [x] 移除独立 `ConversationsView` 页面，保留 AI 问答右侧最近对话列表。
- [x] 右侧最近对话列表接入 BFF active conversation summaries。
- [x] 进入 `/workspace/assistant/:conversationId` 时加载 BFF conversation detail 和 messages。
- [x] 新建 conversation 时优先调用 BFF `POST /conversations`，并导航到 `/workspace/assistant/:conversationId`。
- [x] 明确 Zustand 只保留当前 UI/streaming optimistic state，BFF 作为历史来源。
- [x] 将 `PolicyLibraryView` 接入 policy pages、page detail、relations、graph 和 source status。
- [x] 将 `PolicyLibraryView` 从“知识库管理”文案改为“政策查看/政策结构”文案。
- [x] 为 `PolicyLibraryView` 增加 `pageId`、`category`、`view=list|graph` URL state。
- [x] 实现 citation 点击联动：有 `policyPageId` 时进入 policy page detail，否则打开 GOV.UK URL。
- [x] 确认普通用户 UI 不出现知识库创建、删除、重建索引或同步操作。

## Python

- [ ] 确认 `/api/chat/agentic` 仍兼容 BFF contract。
- [ ] 仅在 response mapping 依赖新字段时，添加或更新 API notes。
- [ ] 为 `/api/chat/agentic/stream` 设计 client disconnect、task cancellation 和 generator cleanup。
- [ ] 确认取消时释放 DB session、retrieval resources 和 provider stream；无法硬取消时记录 cost risk。
- [ ] Python streaming endpoint 输出 agent lifecycle events，供 BFF 映射为公开进度阶段。
- [ ] 确认 Python 不输出 chain-of-thought、prompt 原文或 raw provider logs。
- [ ] 运行聚焦 Python tests，或记录不可用依赖。

## 验证门槛

- [x] `pnpm --filter ./apps/frontend build`
- [x] `pnpm --filter ./apps/backend-bff build`
- [x] `pnpm --filter ./apps/frontend lint`
- [ ] 相关 BFF Jest tests
- [ ] `apps/backend-python` 下的聚焦 Python backend tests
- [ ] 通过 BFF 手动或浏览器 smoke test 一个真实 assistant question
- [ ] Metrics snapshot 确认 chat request count 和 latency 被记录
- [ ] Operations smoke：BFF/Python health、monitoring、policy source status 可显示。
- [ ] Assistant conversations smoke：右侧列表、新建、打开历史消息。
- [ ] Policy smoke：列表、详情、relations、source status、citation 跳转。

## Project Identity Rename

- [x] Audit legacy `Memora` / `UKVisaCompass` identifiers across product code, configuration, packages, documentation, and local paths.
- [x] Replace product and technical identifiers with `UKImmigrationCompass` / `ukimmigrationcompass`.
- [x] Rename product asset and documentation filenames, then verify frontend, BFF, and Python configuration.
- [x] Retain `UKVisaCompass` / `ukvisacompass` for user-facing frontend branding, visual asset names, and browser-local UI state keys.
- [ ] Rename the local repository directory and update the local Git remote after the GitHub repository has been renamed.

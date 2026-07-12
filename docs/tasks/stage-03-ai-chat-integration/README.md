# Stage 03 AI 对话集成

日期：2026-07-09

## 阶段目标

把 React 前端、NestJS BFF 和 Python Agentic RAG 服务连成一条完整的产品对话链路。

Python 服务只提供面向对话系统的政策问答 Agentic RAG 能力。前端 API 契约、用户/会话归属、流量监控、错误率与延迟可视化、对话持久化契约，以及后续账号/工作区能力，应由 NestJS BFF 和前端负责。

## 阶段状态

状态：kickoff planned。

目标分支：`stage-03-ai-chat-integration`。

当前仓库仍在 `stage-02-backend-rebuild`，并且有较多未提交的 Python 后端改动。因此本次 kickoff 没有切换分支，避免影响 Stage 02 现有工作。

## 范围

- 前端：完善 assistant 对话工作流，包括流式或 fallback 行为、引用展示、可靠性状态、对话上下文、错误恢复，以及面向任务的 UI 打磨。
- NestJS BFF：提供稳定的产品级 chat API，归一化 Python Agentic RAG 响应，保留关键诊断信息，负责流量指标和后续用户/工作区边界。
- Python 后端：保留 `POST /api/chat/agentic` 作为 Agentic RAG 执行入口，避免把产品层职责放进 Python。
- 文档：记录 API 契约、架构边界、验证门槛和延期的产品职责。

## 不包含

- 重做 Stage 02 的 Agentic RAG 内部实现。
- 把 retrieval、prompt、policy rules、citation generation 或 evidence review 移到 NestJS。
- 完整生产级认证、计费或商业化权限系统。
- 大规模 GOV.UK ingestion 或 evaluation 重构，除非只是为了验证集成链路的 smoke check。

## 成功标准

- 前端真实 assistant 问题通过 BFF 发送，而不是直接访问 Python。
- BFF 提供稳定的 `/api/chat/agentic` 产品 UI 契约。
- Python 响应中支撑 citations、clarification、reliability、conversation context 和 diagnostics 的字段被保留或被明确映射。
- 流量指标能看到 chat 请求量、延迟和错误情况。
- UI 能处理 loading、取消、失败、澄清问题、引用和最终响应状态，并且不丢失对话上下文。
- 前端 build、BFF build/tests，以及聚焦的 Python Agentic RAG smoke 或 blocker 记录通过。

## 当前评估

前端已经有 chat store、Zustand 对话持久化、Markdown 渲染、带 citation 的响应类型、streaming-first client 和 fallback query 行为。但还需要补齐产品级 assistant 体验，并且当前前端响应类型落后于 Python 扩展后的 `AgentState`。

BFF 已经有 chat controller、Python backend client、DTO 校验、timeout 和内存流量指标。当前 chat controller 仍是薄代理，还没有定义稳定的产品契约，也没有提供前端当前期待的 stream endpoint。

Python 后端已经暴露 `/api/chat/agentic`，返回包含 `citations`、`agent_state` 和可选 `conversation_id` 的 `RAGQueryResponse`。Stage 03 应消费这个契约，而不是扩大 Python 的产品层职责。

## 文档

- `requirements.md`：产品和技术需求。
- `analysis.md`：当前仓库发现和风险。
- `plan.md`：实施方案和边界。
- `tasks.md`：活跃任务清单和验证门槛。

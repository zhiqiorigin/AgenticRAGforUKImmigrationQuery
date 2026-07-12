# Backend BFF 文档索引

本目录记录 `apps/backend-bff` 的长期架构、Stage 03 模块拆分和与 Python AI 服务的边界。

## 文档

- [BFF 架构设计](./ARCHITECTURE.md)
- [BFF 模块需求与实施计划](./MODULE_REQUIREMENTS_PLAN.zh-CN.md)

## 相关边界文档

- [Python AI 与 BFF 集成边界](../backend-python/AI_BFF_INTEGRATION_BOUNDARY.zh-CN.md)
- [Stage 03 前端与 BFF 契约对齐](../frontend/STAGE03_BFF_ALIGNMENT.zh-CN.md)

## 当前结论

- `apps/backend-bff` 本身已经是 BFF 应用，`src/` 下不再新增顶层 `bff/` 产品模块。
- Stage 03 优先建设 `chat`、`python`、`monitoring`（监控）、`health`、`common`。
- `users`、`auth`、`cases`、`conversations` 先定义产品边界和上下文接口，再逐步接数据库和真实权限。
- 当前不引入 `workspaces` 主线模块；如未来需要团队协作、多租户或企业账户，再单独加入。
- Python 服务继续拥有 Agentic RAG、retrieval、embedding、citation、evaluation 和 policy answer 行为。

## 当前整改重点

详见 [BFF 模块需求与实施计划](./MODULE_REQUIREMENTS_PLAN.zh-CN.md) 中的“当前代码评估与整改要求”。

Stage 03 实现前优先处理：

- Chat Controller 从直接 proxy 改为 `Controller -> Service -> PythonClient -> Mapper`。
- 清理全局 interceptor/filter 重复注册。
- 日志禁止记录完整用户问题、knownFacts、answer 和 citation snippet。
- SSE endpoint 跳过普通 JSON response transform。
- 普通用户 ChatRequest 不接受 `system_prompt`。
- BFF 不继续扩展 LLM/RAG/vectorization 依赖。
- Python client 支持 streaming、timeout、AbortSignal 和 client disconnect。
- citation 固定为 `final.response.citations` 一次性返回。
- `src/bff` 停止扩张，作为 legacy compatibility area。

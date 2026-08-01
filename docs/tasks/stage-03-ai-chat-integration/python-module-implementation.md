# Python 模块实现记录

Stage 03 第二个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/python/python-backend.client.ts`，作为 BFF 内部唯一的通用 Python upstream client。
- `PythonBackendClient` 统一管理：
  - `PYTHON_BACKEND_URL`
  - `PYTHON_BACKEND_TIMEOUT_MS`
  - JSON `get/post/delete`
  - 文件 `upload`
  - `AbortSignal` 透传
  - timeout / cancelled / upstream error / invalid JSON / invalid stream event 映射
  - SSE 或 chunked JSON stream 解析
- `PythonAgentClient` 改为语义客户端，只暴露：
  - `agentic() -> POST /api/chat/agentic`
  - `streamAgentic() -> POST /api/chat/agentic/stream`
- 新增 Python-facing DTO：
  - `dto/python-agentic-request.dto.ts`
  - `dto/python-agentic-response.dto.ts`
  - `dto/python-stream-event.dto.ts`
- `src/bff/python-backend.client.ts` 已收敛为兼容导出，旧 `src/bff/controllers/*` 暂时不用改 import，但实际实现来自 `src/python`。
- `BffModule` 通过 `PythonModule` 获取 Python client，不再自己注册旧 client。

## 当前边界

- BFF 不实现 RAG、retrieval、citation generation、policy reasoning。
- `PythonBackendClient.stream()` 只解析 Python transport event，不把 Python 原始事件直接暴露给前端。
- 前端稳定 SSE contract 仍由 `chat` 模块负责。
- Python 当前还没有真实 `/api/chat/agentic/stream` endpoint；BFF client 已预留调用入口，后续接入时不需要改变前端 contract。

## 验证

- `pnpm --filter ./apps/backend-bff test` 通过。
- `pnpm --filter ./apps/backend-bff build` 通过。

新增 focused tests：

- `src/python/python-backend.client.spec.ts`
- `src/python/python-agent.client.spec.ts`

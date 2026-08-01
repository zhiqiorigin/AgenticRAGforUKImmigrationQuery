# Monitoring 模块实现记录

Stage 03 第四个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/monitoring`：
  - `monitoring.module.ts`
  - `monitoring.controller.ts`
  - `traffic-monitoring.service.ts`
  - `traffic-monitoring.interceptor.ts`
- `MonitoringModule` 作为全局模块在 `AppModule` 中注册一次，避免全局 interceptor 重复执行。
- 新增接口：
  - `GET /api/bff/monitoring`
  - `GET /api/bff/metrics`，保留旧接口兼容。
- 从旧 `src/bff/traffic-metrics.*` 迁移到 `src/monitoring`：
  - 旧 `src/bff/traffic-metrics.service.ts` 改为兼容导出。
  - 旧 `src/bff/traffic-metrics.interceptor.ts` 改为兼容导出。
- 监控快照现在包含：
  - HTTP route count / error count / error rate / latency
  - recent requests
  - chat lifecycle：`started`、`completed`、`cancelled`、`client_disconnect`、`timeout`、`upstream_error`、`failed`
  - Python upstream：operation、count、errorCount、timeoutCount、cancelledCount、latency
- `ChatService` 已记录 chat started / completed / failure status。
- `ChatController` 已记录 SSE client disconnect。
- `PythonBackendClient` 已记录 Python upstream completed / timeout / cancelled / upstream_error。

## 当前边界

- 当前 monitoring 仍是 in-memory，仅用于 Stage 03 开发、联调和演示。
- BFF 重启后监控数据会清空。
- 多实例部署时每个实例只记录自己的内存数据。
- 生产化时应接入 OpenTelemetry / Prometheus / centralized logging，并保持当前 snapshot contract 兼容或提供 mapper。
- 监控不记录用户问题全文、known facts 全文、answer 正文、citation snippet、prompt、raw trace 或 token 原文。

## 验证

- `pnpm --filter ./apps/backend-bff test` 通过。
- `pnpm --filter ./apps/backend-bff build` 通过。

新增/更新 focused tests：

- `src/monitoring/traffic-monitoring.service.spec.ts`
- `src/bff/traffic-metrics.service.spec.ts`
- `src/chat/chat.service.spec.ts`
- `src/python/python-backend.client.spec.ts`

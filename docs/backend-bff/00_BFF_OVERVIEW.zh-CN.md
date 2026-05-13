# UK Visa Helper NestJS BFF 设计记录

## BFF 定位

`apps/backend` 现在是 UK Visa Helper 的 Backend-for-Frontend 层。

它不再负责：

- RAG 检索。
- Agentic RAG 路由。
- 向量化。
- 文档解析。
- citation verifier。
- evaluation。

这些核心能力由 Python FastAPI 后端负责：

```text
apps/backend-python
```

BFF 的职责是给前端提供稳定、统一、可观测的 API 入口。

## 当前请求链路

```text
Frontend
  -> NestJS BFF
  -> Python FastAPI backend
  -> GOV.UK RAG / Agentic RAG services
```

默认上游地址：

```text
PYTHON_BACKEND_URL=http://localhost:8000
```

## 当前已实现能力

### 1. Python 后端代理

新增：

```text
src/bff/python-backend.client.ts
```

负责：

- 拼接 Python backend URL。
- 转发 GET / POST / DELETE 请求。
- 统一处理 timeout。
- 把上游错误转成 BFF 层错误。

### 2. Chat BFF

```text
src/bff/controllers/bff-chat.controller.ts
```

代理：

```text
POST /api/chat/simple
POST /api/chat/rag
POST /api/chat/agentic
POST /api/chat/query
```

### 3. Documents BFF

```text
src/bff/controllers/bff-documents.controller.ts
```

当前只代理 Python active API 中真实存在的接口：

```text
GET /api/documents
GET /api/documents/:id
```

上传和删除目前没有在 Python active API 中挂载，因此 BFF 暂时不暴露假接口。

### 4. Knowledge Base BFF

```text
GET  /api/knowledge-base
POST /api/knowledge-base
POST /api/knowledge-base/default
```

### 5. Import Runs BFF

```text
GET /api/import-runs
```

### 6. Health 和 Metrics

```text
GET /api/health
GET /api/bff/health
GET /api/bff/metrics
```

`/api/health` 代理 Python 后端 health。

`/api/bff/health` 检查 BFF 自身状态。

`/api/bff/metrics` 返回 BFF 内存级流量统计。

## 流量监控

当前 BFF 已加入轻量内存级 traffic metrics：

```text
src/bff/traffic-metrics.service.ts
src/bff/traffic-metrics.interceptor.ts
```

记录：

- total requests。
- total errors。
- global error rate。
- per-route request count。
- per-route error count。
- per-route average latency。
- per-route max latency。
- recent requests。

示例返回：

```json
{
  "service": "uk-visa-helper-bff",
  "totalRequests": 10,
  "totalErrors": 1,
  "errorRate": 0.1,
  "routes": [
    {
      "method": "POST",
      "path": "/api/chat/agentic",
      "count": 5,
      "errorCount": 0,
      "avgDurationMs": 120,
      "maxDurationMs": 260
    }
  ]
}
```

## BFF 还能做什么

后续 BFF 很适合继续承担：

- 前端 API 聚合。
- 请求/响应字段裁剪。
- 统一错误格式。
- 用户认证和 session。
- 权限控制。
- rate limiting。
- request id 和 trace id。
- 流量监控。
- Prometheus / OpenTelemetry 接入。
- Python 后端多服务拆分后的 API 编排。
- 对前端隐藏后端内部接口变化。

## 当前边界

当前第一版 metrics 是内存级别：

- 服务重启后数据会丢失。
- 多实例部署时每个实例各自统计。
- 不适合作为生产级监控唯一来源。

后续如果进入部署阶段，应接入：

```text
Prometheus
OpenTelemetry
Grafana
集中式日志系统
```

## 验证

已运行：

```bash
cd apps/backend
pnpm build
pnpm exec jest --runInBand
```

结果：

```text
build passed
2 test suites passed
```

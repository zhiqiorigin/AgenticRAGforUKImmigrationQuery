# Health 模块实现记录

Stage 03 第五个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/health`：
  - `health.module.ts`
  - `health.controller.ts`
  - `health.service.ts`
- 新增目标健康检查接口：
  - `GET /api/bff/health`：BFF 进程健康状态。
  - `GET /api/python/health`：Python upstream 健康状态。
  - `GET /api/health`：旧兼容入口，返回 Python upstream 健康状态。
- `HealthService` 明确区分：
  - BFF 自身可用性。
  - Python upstream 是否可达、延迟、上游原始健康摘要。
- Python health check 使用短 timeout：`2000ms`，避免 operations/health 页面被上游卡死。
- Python 不可用时，`pythonHealth()` 返回 `status: degraded | unavailable`，不向用户暴露 Python stack。
- `BffModule` 已解除旧 `BffHealthController` 注册，避免重复路由。

## 当前边界

- 旧 `src/bff/controllers/bff-health.controller.ts` 文件仍保留，但不再挂载。后续 `legacy src/bff` 清理模块时统一删除或归档。
- Python FastAPI 当前健康接口是根级 `/health`，不是 `/api/health`。新 BFF health service 调用 `/health`。
- health check 不执行 RAG 检索或昂贵 LLM 测试，只检查服务连通性和基础 upstream 状态。

## 验证

- `pnpm --filter ./apps/backend-bff build` 通过。
- `pnpm --filter ./apps/backend-bff test` 通过。

新增 focused test：

- `src/health/health.service.spec.ts`

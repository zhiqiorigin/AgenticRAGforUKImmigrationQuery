# Policy 模块实现记录

Stage 03 第六个模块已完成第一版 BFF 实现。

## 已完成

- 新建 `apps/backend-bff/src/policy`：
  - `policy.module.ts`
  - `policy.controller.ts`
  - `policy.service.ts`
  - `policy.mapper.ts`
  - `dto/policy-page-list-query.dto.ts`
  - `dto/policy-page.dto.ts`
  - `dto/policy-graph.dto.ts`
  - `dto/policy-source-status.dto.ts`
- 新增只读政策展示 API：
  - `GET /api/policy/pages`
  - `GET /api/policy/pages/:id`
  - `GET /api/policy/pages/:id/relations`
  - `GET /api/policy/graph`
  - `GET /api/policy/by-url`
  - `GET /api/policy/source-status`
- BFF `policy` 使用 Python 当前只读 `documents` API 作为数据来源，并映射为前端可消费的 `PolicyPage`。
- `source-status` 只读读取 Python `knowledge-base` 状态，不暴露 create/default/rebuild 等知识库管理能力。
- 旧 `documents` / `knowledge-base` controller 已不再挂载到 `AppModule`。

## 当前边界

- Python 当前 `SourceDocumentResponse` 不包含 parent/children/breadcrumbs/sections，因此 BFF 第一版 `relations` 和 `graph` 基于 category 做轻量结构化映射。
- BFF 不爬取 GOV.UK，不做 chunking、embedding、retrieval、policy reasoning。
- 普通用户只能查看政策页面和来源状态，不能管理知识库。

## 验证

- `pnpm --filter ./apps/backend-bff build` 通过。
- `pnpm --filter ./apps/backend-bff test` 通过。

新增 focused test：

- `src/policy/policy.service.spec.ts`

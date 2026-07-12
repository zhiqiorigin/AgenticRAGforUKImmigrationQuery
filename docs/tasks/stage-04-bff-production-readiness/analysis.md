# Stage 04 当前状态分析

## 已具备的基础

`apps/backend-bff` 当前已经完成 Stage 03 目标模块化：

```text
src/
  audit/
  auth/
  cases/
  chat/
  common/
  conversations/
  health/
  import-runs/
  monitoring/
  policy/
  python/
  users/
```

关键链路已经成型：

```text
Frontend
  -> BFF ChatController
  -> ChatService
  -> CasesService / ConversationsService / AuditLogService
  -> PythonAgentClient
  -> Python Agentic RAG
```

当前实现证明了功能可行：

- chat 不再由 controller 直接 proxy Python。
- BFF 已经有 user/case/conversation 的产品上下文边界。
- Python 只接收最小 `known_facts`，不接收完整用户资料。
- citations 仍由 Python 生成，BFF 只做归一化。
- monitoring 和 audit 已有服务接口，但都是内存实现。

## 主要缺口

### 1. 认证还是开发期实现

当前 `AuthGuard` 允许通过 header 或开发用户生成 `CurrentUser`。这适合本地联调，但生产环境不安全。

风险：

- 伪造 `x-user-id` 即可冒充用户。
- 生产环境如果忘记关闭 dev fallback，会造成资源越权。
- 当前没有真实 token 校验、session 管理、角色来源校验。

### 2. 数据没有持久化

以下模块当前使用 in-memory store：

- users
- cases
- conversations
- audit
- monitoring

风险：

- 服务重启数据丢失。
- 多实例部署时数据不一致。
- chat history 和 case facts 无法长期保存。
- audit 不能用于安全追踪。

### 3. 审计还不是合规级别

当前 audit 已有脱敏思路，但没有数据库、权限接口、保留策略和查询边界。

风险：

- 无法追踪历史事件。
- 无法审计管理员操作。
- 无法满足未来运营或安全排查。

### 4. 监控仍是开发态

当前 monitoring 是内存快照，适合开发演示，不适合作为生产唯一观测来源。

风险：

- 重启后指标清零。
- 多实例指标分散。
- 没有 p95/p99、trace、告警。
- 难以定位 Python upstream、BFF、前端取消三者的边界。

### 5. 日志脱敏仍需加固

Stage 03 已识别风险：默认日志不能记录完整 body/response，尤其不能记录用户问题、AI answer、citation snippets 和 prompt。

后续需要把日志改为结构化 metadata，并确保 streaming endpoint 不被 response wrapper 或大文本日志影响。

## 边界判断

这些能力放在 BFF 是合理的：

- auth
- users
- cases
- conversations
- audit
- monitoring
- rate limit/quota

原因：

- 它们是产品与运营能力，不是 Agentic RAG 核心能力。
- BFF 是前端稳定 API 与用户资源权限边界。
- Python AI 服务应该保持可替换，只接收授权后的最小上下文。

## 建议先后顺序

1. 先定数据库 schema 与 repository boundary。
2. 再做真实 auth，避免持久化后资源归属不清。
3. 然后迁移 conversations/cases/users。
4. 再把 chat_runs/audit 落库。
5. 最后接入 OpenTelemetry/Prometheus/结构化日志与告警。

认证和数据库可以并行设计，但实现时要先保证 user id 来源可信。

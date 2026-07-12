# Stage 04 实施计划

## 总体策略

Stage 04 不做一次性大重写。推荐分成四个可验证 workstream：

1. Auth foundation
2. Persistence foundation
3. Durable audit
4. Production monitoring

每个 workstream 都要保持当前 Stage 03 API contract 不破坏，尤其是 chat、conversations、cases、policy 和 monitoring 的前端消费方式。

## Workstream 1：真实认证

### 推荐步骤

1. 选择认证 provider。
2. 替换 `AuthGuard` 的开发期 header 逻辑。
3. 保留 `CurrentUserContext` decorator，避免 controller 大面积改动。
4. 增加 `RequireRoles` 或类似 decorator，用于 admin/operator 接口。
5. 增加 owner guard/helper：
   - `assertConversationAccess(userId, conversationId)`
   - `assertCaseAccess(userId, caseId)`
6. 在生产环境禁止 dev anonymous fallback。

### 设计原则

- Controller 只依赖 `CurrentUser`，不依赖 provider SDK。
- Provider token 不传给 Python。
- BFF 自己维护产品用户 profile。

## Workstream 2：数据库持久化

### 推荐 schema

```text
users
  id
  auth_provider
  auth_subject
  email
  display_name
  roles
  plan
  created_at
  updated_at

user_preferences
  user_id
  locale
  default_category
  stream_responses
  created_at
  updated_at

visa_cases
  id
  user_id
  title
  status
  route
  nationality
  location
  stage
  dependants
  known_facts jsonb
  missing_facts jsonb
  created_at
  updated_at
  archived_at

conversations
  id
  user_id
  case_id
  python_conversation_id
  title
  mode
  status
  context jsonb
  message_count
  created_at
  updated_at
  archived_at

conversation_messages
  id
  conversation_id
  user_id
  role
  text
  status
  response jsonb
  error
  created_at
  updated_at

chat_runs
  id
  user_id
  conversation_id
  case_id
  request_id
  status
  upstream_status
  latency_ms
  citation_count
  retrieval_count
  failure_code
  started_at
  completed_at

audit_logs
  id
  user_id
  action
  resource_type
  resource_id
  result
  request_id
  ip_hash
  user_agent_hash
  metadata jsonb
  created_at
```

### Repository boundary

不要让 controller 直接使用 ORM。每个模块保留 service contract：

```text
ConversationsController -> ConversationsService -> ConversationRepository
CasesController -> CasesService -> CaseRepository
UsersController -> UsersService -> UserRepository
AuditLogService -> AuditLogRepository
```

这样未来从 in-memory 切到 PostgreSQL 时，controller 和 frontend contract 不需要变。

## Workstream 3：持久审计

### 推荐步骤

1. 把 `AuditLogService` 改为写 `audit_logs`。
2. 增加 `AuditModule` 查询接口，但只给 admin/operator。
3. 加入 metadata sanitizer 单元测试。
4. 在 chat、case、conversation、auth 关键路径记录 audit。
5. 定义保留策略，例如 90/180/365 天。

### 查询接口建议

```text
GET /api/audit/logs?userId=&action=&resourceType=&limit=&offset=
```

普通用户不应访问全局 audit；用户可见的“活动记录”应另建受限接口，避免泄露内部操作信息。

## Workstream 4：生产监控

### 推荐步骤

1. 清理 `LoggingInterceptor`，默认只记录结构化 metadata。
2. 引入 request/correlation id：
   - 前端可传 `x-request-id`。
   - BFF 生成 fallback。
   - BFF 调 Python 时透传。
3. 引入 OpenTelemetry：
   - HTTP server span。
   - Python upstream client span。
   - chat lifecycle span。
4. 暴露 Prometheus-style metrics 或接入平台 collector。
5. 定义 dashboard 和告警。

### 日志字段建议

```json
{
  "requestId": "...",
  "method": "POST",
  "path": "/api/chat/agentic",
  "statusCode": 200,
  "durationMs": 1234,
  "userId": "...",
  "conversationId": "...",
  "caseId": "...",
  "chatStatus": "completed",
  "upstream": "python",
  "upstreamStatus": 200
}
```

禁止默认记录：

- request body 全文。
- response body 全文。
- question。
- answer。
- prompt。
- raw trace。
- token。

## 推荐阶段拆分

### Stage 04A：设计与基础设施

- 确认 auth provider。
- 确认 ORM。
- 写 schema/migration。
- 增加 repository interface。

### Stage 04B：持久化用户数据

- users/cases/conversations/messages 落库。
- 保持 API contract。
- 增加 owner check。

### Stage 04C：审计与 chat_runs

- audit_logs 落库。
- chat_runs 落库。
- cancellation/timeout/upstream_error 可追踪。

### Stage 04D：生产监控

- 结构化日志。
- OpenTelemetry/metrics。
- dashboard 与告警规则。

## 验证策略

- BFF build。
- BFF Jest unit tests。
- Repository tests。
- Auth guard tests。
- Migration 从空库跑通。
- e2e smoke：
  - 登录用户创建 case。
  - 发起 chat。
  - final answer 保存。
  - conversation history 读取。
  - audit log 写入。
  - monitoring 可看到 request/upstream/chat status。

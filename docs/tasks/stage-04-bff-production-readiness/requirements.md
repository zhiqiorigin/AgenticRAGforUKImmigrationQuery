# Stage 04 需求：真实认证、持久化、审计与生产监控

## 1. 真实认证与授权

### 目标

替换 Stage 03 的开发期用户上下文，让 BFF 具备真实用户身份、登录态校验、资源归属判断和可扩展授权边界。

### 功能需求

- 提供统一 `AuthModule`：
  - 验证 access token 或 session。
  - 注入 `CurrentUser`。
  - 输出稳定的 `userId`、`roles`、`plan`、`authProvider`。
- 所有用户私有资源必须校验归属：
  - conversations
  - messages
  - cases
  - user profile
  - audit query
- 支持开发环境 fallback，但生产环境必须关闭匿名开发用户。
- Controller 不直接解析 token；统一通过 guard/decorator 获取用户。
- Python 请求不得携带 auth token、完整 profile、billing 信息或权限明细。

### 推荐认证方案

短期建议：

- 使用外部身份提供商，例如 Clerk、Auth0、Supabase Auth 或自建 JWT。
- BFF 只验证 token 并维护产品侧 user profile。

BFF 内部 `CurrentUser` 建议字段：

```ts
type CurrentUser = {
  id: string
  email?: string
  displayName?: string
  roles: Array<'user' | 'admin' | 'operator'>
  plan?: 'free' | 'pro' | 'internal'
  authProvider?: string
}
```

### 验收标准

- 未登录访问用户私有 API 返回 401。
- 登录用户访问他人 conversation/case 返回 404 或 403。
- Chat API 自动带入当前 userId 做权限校验，但不把敏感身份信息传给 Python。
- 测试覆盖 authenticated、unauthenticated、wrong-owner 三类路径。

## 2. 数据库持久化

### 目标

把 Stage 03 in-memory 数据迁移到数据库，保证服务重启、部署扩容和多实例情况下数据不丢失。

### 需要持久化的核心表

- `users`
- `user_preferences`
- `visa_cases`
- `conversations`
- `conversation_messages`
- `chat_runs`
- `audit_logs`

### 数据职责

`users`：

- 存产品用户 profile。
- 不存 provider access token。

`visa_cases`：

- 存用户 case 上下文：route、nationality、location、stage、dependants、knownFacts、missingFacts。

`conversations`：

- 存 BFF conversation id、Python conversation id、userId、caseId、title、status、context summary。

`conversation_messages`：

- 存 user message、assistant final answer、citations、reliability、diagnostics summary。
- 不存 chain-of-thought、prompt、raw provider trace。

`chat_runs`：

- 存一次 AI 请求的生命周期状态：started、completed、cancelled、timeout、client_disconnect、upstream_error、failed。
- 存 latency、requestId、conversationId、caseId、Python upstream metadata。

### 技术建议

如果继续 NestJS：

- 使用 PostgreSQL。
- ORM 可选 Prisma 或 TypeORM。
- 当前项目已有 TypeORM 依赖，但 Stage 04 应先确认团队更偏向 Prisma 还是 TypeORM。

建议优先考虑 Prisma 的原因：

- migration 与 schema 可读性强。
- 对 JSON 字段、类型生成和测试数据较友好。

如果保留 TypeORM：

- 需要明确 entity/migration 规范。
- 不要让 entity 侵入 DTO 和 controller contract。

### 验收标准

- BFF 重启后用户 conversations/cases/messages 不丢失。
- 多用户数据隔离正确。
- 数据库 migration 可从空库跑通。
- Chat final response 与 citations 可从 conversation history 读取并重新渲染。

## 3. 持久审计

### 目标

把关键业务行为写入持久 audit log，用于安全追踪、问题排查和未来运营后台。

### 应记录事件

- auth login/logout/token verification failure。
- conversation created/renamed/archived。
- chat started/completed/cancelled/failed。
- case created/updated/archived。
- policy page viewed 或 citation opened（可选，注意不要过度采集）。
- admin/operator 操作。

### 审计字段

```ts
type AuditLog = {
  id: string
  userId?: string
  action: string
  resourceType?: string
  resourceId?: string
  result: 'success' | 'failure'
  requestId?: string
  ipHash?: string
  userAgentHash?: string
  metadata?: Record<string, unknown>
  createdAt: string
}
```

### 脱敏要求

默认不记录：

- 用户完整问题正文。
- assistant 完整答案正文。
- system prompt。
- chain-of-thought。
- raw trace。
- auth token。
- GOV.UK evidence raw chunks 全文。

如果未来需要 debug 采样，必须：

- 通过显式配置开启。
- 做截断、脱敏、权限隔离。
- 记录采样原因和访问权限。

### 验收标准

- 审计日志持久化。
- 审计 metadata 不包含敏感大文本。
- chat 取消、超时、upstream error 都有可追踪事件。
- 管理接口查询 audit 时需要 operator/admin 权限。

## 4. 生产监控

### 目标

把 Stage 03 in-memory monitoring 升级为生产可观测体系：指标、日志、trace 和告警。

### 监控维度

BFF HTTP：

- request count
- status code
- latency p50/p95/p99
- error rate
- route
- requestId/correlationId

Chat lifecycle：

- started
- completed
- cancelled
- client_disconnect
- timeout
- upstream_error
- failed
- duration

Python upstream：

- endpoint
- latency
- status
- timeout count
- network error count
- stream disconnect count

业务指标：

- conversations created
- messages saved
- cases created/updated
- citations count per answer
- clarification-needed rate

### 技术建议

- 结构化 JSON logs。
- OpenTelemetry trace。
- Prometheus metrics endpoint 或托管平台 metrics。
- requestId 从前端到 BFF，再传给 Python upstream header。
- 生产 dashboard 区分：
  - BFF 正常但 Python 不可用。
  - Python 正常但 chat quality/timeout 异常。
  - 用户取消导致的正常终止，不应算作错误率。

### 验收标准

- 有 `/api/bff/health` 与 `/api/python/health`。
- 有生产 metrics 输出或 collector 集成。
- chat timeout/upstream_error 能在监控中区分。
- 结构化日志默认不含完整 question/answer。
- 告警规则至少覆盖 Python unavailable、BFF error rate high、chat timeout high。

## 5. 跨模块要求

- 所有持久化写入必须带 `userId` 或明确的 system/operator actor。
- 所有对话与 case 查询必须走 owner check。
- SSE cancellation 需要写 chat_runs 和 audit。
- 数据库失败必须返回稳定错误，不暴露 SQL 或 stack。
- 任何需要改变 Python response/API 的字段，必须先记录在 `docs/backend-python/AI_BFF_INTEGRATION_BOUNDARY.zh-CN.md` 并报备。

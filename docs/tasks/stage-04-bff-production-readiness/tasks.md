# Stage 04 任务清单

## 总任务

- [ ] 将 Stage 03 BFF 的开发期上下文能力升级为生产可用的认证、持久化、审计和监控基础设施。

## Kickoff

- [x] 核对 Stage 03 已完成模块。
- [x] 明确真实认证、数据库持久化、持久审计、生产监控属于 BFF 产品层。
- [x] 创建 Stage 04 需求、分析、计划和任务文档。
- [x] 确认 Stage 04 分支策略：`stage/04-bff-production-readiness`。
- [ ] 确认认证 provider。
- [ ] 确认 ORM/数据库方案。

## Auth

- [ ] 选择并记录认证 provider：Clerk/Auth0/Supabase Auth/自建 JWT。
- [ ] 设计 production `AuthGuard`。
- [ ] 保留 `CurrentUserContext` contract。
- [ ] 生产环境禁用 dev fallback。
- [ ] 增加 role/permission decorator。
- [ ] 增加 conversation/case owner check。
- [ ] 增加 unauthenticated/wrong-owner tests。

## Persistence

- [ ] 选择 PostgreSQL ORM：Prisma 或 TypeORM。
- [ ] 设计 migration 规范。
- [ ] 创建 users/user_preferences schema。
- [ ] 创建 visa_cases schema。
- [ ] 创建 conversations/conversation_messages schema。
- [ ] 创建 chat_runs schema。
- [ ] 创建 audit_logs schema。
- [ ] 增加 repository layer。
- [ ] 将 UsersService 从 in-memory 切换到 repository。
- [ ] 将 CasesService 从 in-memory 切换到 repository。
- [ ] 将 ConversationsService 从 in-memory 切换到 repository。
- [ ] 确保 chat final response、citations、reliability 可持久保存。
- [ ] 增加 migration 从空库跑通验证。

## Durable Audit

- [ ] 将 AuditLogService 改为写数据库。
- [ ] 增加 audit metadata sanitizer 测试。
- [ ] 在 auth、chat、case、conversation 关键路径记录 audit。
- [ ] 记录 chat cancelled/timeout/upstream_error。
- [ ] 设计 admin/operator audit query API。
- [ ] 限制普通用户访问全局 audit。
- [ ] 定义 audit retention 策略。

## Production Monitoring

- [ ] 改造 LoggingInterceptor，默认不记录 body/response 全文。
- [ ] 统一 requestId/correlationId。
- [ ] BFF 调 Python 时透传 requestId。
- [ ] 引入 OpenTelemetry 或等价 trace 方案。
- [ ] 增加 Python upstream span/metrics。
- [ ] 增加 chat lifecycle metrics。
- [ ] 增加 Prometheus-style metrics endpoint 或平台 collector。
- [ ] 定义 dashboard：BFF、Python upstream、chat lifecycle、error rate。
- [ ] 定义告警：Python unavailable、BFF error rate high、chat timeout high。

## Verification

- [ ] `pnpm --filter ./apps/backend-bff build`
- [ ] `pnpm --filter ./apps/backend-bff test`
- [ ] 数据库 migration 从空库跑通。
- [ ] Auth guard e2e 或 controller tests。
- [ ] 用户 A 不能读取用户 B 的 case/conversation。
- [ ] BFF 重启后 conversation/case/message 仍可读取。
- [ ] audit log 持久化且不含 question/answer/prompt/raw trace。
- [ ] monitoring 能区分 completed、cancelled、timeout、client_disconnect、upstream_error。

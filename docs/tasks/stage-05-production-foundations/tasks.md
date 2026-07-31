# Stage 05 任务清单

总任务：将 Stage 04 的固定用户产品闭环升级为生产级认证、长期持久化、审计和监控。

## Kickoff

- [x] 盘点 Stage 04 申请、材料与导出持久化现状。
- [ ] 确认认证 provider。
- [x] 确认 PostgreSQL ORM 和 migration 方案：TypeORM migrations，禁止 synchronize。
- [x] 建立 Stage 05 application persistence requirements、analysis 和 plan。

## Auth 与授权

- [ ] 选择 Clerk/Auth0/Supabase Auth/自建 JWT。
- [ ] 实现 production `AuthGuard`。
- [ ] 保留 provider-neutral `CurrentUserContext`。
- [ ] 生产环境禁用 dev fixed-user fallback。
- [ ] 增加 role/permission contract。
- [ ] 增加 case/conversation owner checks。
- [ ] 增加 unauthenticated、wrong-owner 和 token failure tests。

## 产品长期持久化

- [ ] 设计 users/user_preferences schema。
- [x] 设计 visa_cases 与 application workflow/version schema。
- [ ] 设计 conversations/messages/summaries schema。
- [ ] 设计 chat_runs schema。
- [ ] 设计 audit_logs schema。
- [ ] 建立 repository layer，controller 不直接依赖 ORM。
- [ ] 将 BFF cases、application files 和 exports 切到 PostgreSQL repository。
- [ ] 前端从 BFF 恢复完整 workflow、versions 和 proposals。
- [ ] 幂等导入既有 cases.json 与 metadata.json。
- [ ] 实现永久删除与数据库/物理文件级联清理。
- [ ] 支持 BFF 重启后恢复完整申请。
- [ ] 增加 migration 从空库与升级路径验证。

## 持久审计

- [ ] AuditLogService 写入数据库。
- [ ] 审计 metadata sanitizer tests。
- [ ] 记录 auth、case、conversation、proposal 和 chat terminal events。
- [ ] 禁止保存 question/answer/prompt/raw trace/CoT。
- [ ] 实现受限 operator query。
- [ ] 定义 retention 与删除策略。

## 生产监控

- [ ] 默认日志不记录 request/response body。
- [ ] 统一 requestId/correlationId/runId。
- [ ] BFF 与 Python 跨服务传播 trace context。
- [ ] 引入 OpenTelemetry 或等价方案。
- [ ] 增加 Agent run、tool、Python upstream、SSE lifecycle metrics。
- [ ] 暴露 metrics collector endpoint。
- [ ] 定义 dashboard 和告警。

## 验证

- [ ] PostgreSQL migration 在本地 `memora_db` 成功执行。
- [ ] 申请创建、更新、列表、恢复、归档和永久删除测试通过。
- [ ] 材料/导出元数据持久化和级联删除测试通过。
- [ ] 前端、BFF、Python build/test/eval。
- [ ] 用户 A 不能访问用户 B 的资源。
- [ ] BFF 重启后所有 Stage 04 核心流程可恢复。
- [ ] audit 不含敏感正文和内部推理。
- [ ] monitoring 能区分 completed/cancelled/timeout/disconnect/upstream error。

# Stage 05 任务清单

总任务：将 Stage 04 的固定用户产品闭环升级为生产级认证、长期持久化、审计和监控。

## Kickoff

- [x] 盘点 Stage 04 申请、材料与导出持久化现状。
- [x] 复核 2026-08-01 源码现状并识别阶段文档漂移。
- [x] 确认下一纵向切片为真实认证与租户隔离。
- [x] 创建 Stage 05 kickoff 文档和独立分支。
- [ ] 确认 OIDC 身份 provider/issuer。
- [x] 确认 PostgreSQL ORM 和 migration 方案：TypeORM migrations，禁止 synchronize。
- [x] 建立 Stage 05 application persistence requirements、analysis 和 plan。

## Auth 与授权

- [ ] 冻结 provider-neutral principal、claims、role 和 token error contract。
- [ ] 选择 OIDC provider/issuer；不在 BFF 自建密码认证。
- [ ] 实现可注入 token verifier 与 production `AuthGuard`。
- [ ] 保留 provider-neutral `CurrentUserContext`。
- [ ] 生产环境 fail closed，显式开发配置才允许 fixed-user fallback。
- [ ] 增加 role/permission contract。
- [x] cases、materials、exports 和 conversations 已有 `userId` 查询边界。
- [ ] 审计所有受保护路由，补齐 chat/SSE/case/conversation owner checks。
- [ ] 增加 unauthenticated、wrong-owner 和 token failure tests。
- [ ] 前端接入登录、注册、退出、会话恢复、protected route 和 401 redirect。

## 产品长期持久化

- [ ] 设计 users/user_preferences schema。
- [x] 设计 visa_cases 与 application workflow/version schema。
- [x] 设计并迁移 conversations/messages schema。
- [ ] 设计 rolling summaries 与 workflow proposals schema。
- [ ] 设计 chat_runs schema。
- [ ] 设计 audit_logs schema。
- [x] 建立 cases/conversations repository layer，controller 不直接依赖 ORM。
- [x] 将 BFF cases、application files、exports、conversations/messages 切到 PostgreSQL。
- [x] 前端从 BFF 恢复完整 workflow 与 conversations。
- [x] 幂等导入既有 cases.json 与 metadata.json。
- [x] 实现永久删除与数据库/物理文件级联清理。
- [x] 支持 BFF 重启后恢复完整申请。
- [ ] 增加全部 migration 从空库与升级路径的自动化验证。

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

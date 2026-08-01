# Stage 05：认证、长期数据与生产基础设施

日期：2026-08-01

## 阶段状态

状态：active。申请与对话 PostgreSQL 持久化基线已完成；当前启动真实认证与租户隔离切片。

当前分支：`codex/stage-05-auth-tenant-isolation`，从已验证的 Stage 04 checkpoint 创建。

## 阶段目标

把 Stage 04 在固定开发用户下验证完成的产品流程升级为多用户、可长期保存、可审计、
可观测的生产基础设施。

## 已完成基线

- PostgreSQL 已保存申请、完整 `CaseWorkflow`、版本快照、材料/导出元数据。
- PostgreSQL 已保存 BFF conversation 和 message；申请与对话查询已有 `userId` 边界。
- 前端可从 BFF 恢复申请和对话，LocalStorage 仅作为申请启动缓存。
- BFF 已有 provider-neutral `CurrentUser`、全局 `AuthGuard` 和资源 owner checks。
- 真实 Agent stream、Agent Core、conversation memory 和多签证流程已有可运行基线。

## 当前激活切片：真实认证与租户隔离

1. 用可验证的 OIDC/JWT 会话替换固定开发用户，保留 provider-neutral `CurrentUser`。
2. 生产环境 fail closed；只有显式开发配置才允许 single-user fallback。
3. 前端登录、注册、退出、会话恢复和 401 跳转接入真实身份状态。
4. 用户首次登录幂等写入数据库；用户偏好不再保存在进程内 Map。
5. cases、conversations、messages、materials、exports 和 chat case context 全部执行 owner checks。
6. 增加用户 A 无法访问用户 B 资源的 API 集成测试，并验证 SSE 也遵守同一身份边界。

## 从原 Stage 04 移入的范围

- 真实认证和授权。
- BFF users/cases/conversations/messages 的 PostgreSQL 持久化。
- user ownership 与资源隔离。
- 持久审计和 retention。
- 结构化日志、request/correlation id、tracing、metrics、dashboard 和告警。

## 已识别的并行后续

- 当前 AI 申请 proposal 由前端根据单次回答的 extracted facts 生成，并随 workflow JSONB
  整体保存；尚无服务端权威 summary/proposal/version contract。
- 该产品闭环应作为认证后的下一纵向切片，再进入持久审计、OpenTelemetry、dashboard
  和告警，避免围绕仍会变化的数据契约做重复生产化工作。

## 非目标

- 重写 Python RAG、policy reasoning 或 citation generation。
- 在 BFF 复制 Agentic RAG。
- 在产品流程未稳定前提前做大规模多租户改造。

## 首个建议实施任务

先冻结 `AuthenticatedPrincipal -> CurrentUser` 映射、token 错误模型、开发模式 fail-closed
规则和受保护路由矩阵，并以 fake JWT verifier 完成 AuthGuard 与跨用户 owner-check 集成测试；
随后再接具体身份 provider 和前端 SDK。

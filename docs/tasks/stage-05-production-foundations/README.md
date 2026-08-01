# Stage 05：认证、长期数据与生产基础设施

日期：2026-07-23

## 阶段状态

状态：active。2026-07-27 按用户要求先启动申请 PostgreSQL 持久化切片。

推荐分支：`stage/05-production-foundations`。

当前工作树包含尚未提交的 Stage 04 申请流程与文件导出实现，因此为避免覆盖用户改动，
本切片继续复用 `stage/04-bff-production-readiness`，暂不切换分支。

## 阶段目标

把 Stage 04 在固定开发用户下验证完成的产品流程升级为多用户、可长期保存、可审计、
可观测的生产基础设施。

## 当前激活切片：Application PostgreSQL Persistence

- PostgreSQL 保存申请主记录和完整 `CaseWorkflow`。
- 每个工作流版本保存独立数据库快照。
- PostgreSQL 保存材料文件与导出文件元数据。
- 本地/私有文件存储继续保存文件字节。
- 现有 JSON 数据幂等导入 PostgreSQL。
- 永久删除申请时清除申请、版本、材料元数据、导出元数据和物理文件。
- 浏览器 LocalStorage 降级为缓存，服务器数据库成为事实源。

## 从原 Stage 04 移入的范围

- 真实认证和授权。
- BFF users/cases/conversations/messages 的 PostgreSQL 持久化。
- user ownership 与资源隔离。
- 持久审计和 retention。
- 结构化日志、request/correlation id、tracing、metrics、dashboard 和告警。

## 启动前置条件

- Stage 04 真实 Agent stream 已稳定。
- conversation memory 与 summary contract 已稳定。
- 申请流程 proposal 与多签证 template contract 已稳定。
- 政策数据 API 和前端知识展示已稳定。
- 固定用户端到端流程已经通过。

## 非目标

- 重写 Python RAG、policy reasoning 或 citation generation。
- 在 BFF 复制 Agentic RAG。
- 在产品流程未稳定前提前做大规模多租户改造。

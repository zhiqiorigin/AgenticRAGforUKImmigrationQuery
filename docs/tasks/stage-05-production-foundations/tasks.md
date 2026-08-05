# Stage 05 任务清单

总任务：Round 1 完成 Application Agent proposal 闭环；Round 2 建设生产可观测性、
Token/流量监控和前端监控中心；Round 3 再实现真实用户、认证与多租户隔离。

## Round 1（Completed）：Application Agent Proposal Workflow

- [x] 完成现有 Agent/BFF/Frontend proposal 能力审计。
- [x] 冻结“Agent 只提议，用户确认后 BFF 才正式写入”的架构边界。
- [x] 建立 `application-agent-proposal-workflow` requirements、analysis、plan 和 tasks。
- [x] Gate A：统一 template identity/legacy aliases，停止隐式升级，建立 value-only
  写接口，并分离 BFF authoritative application revision 与历史 application version。
- [x] 实现服务端 authoritative proposal domain 与原子 apply。
- [x] 接入 Python application handler/read/propose tools。
- [x] 前端切换到服务端 proposal review contract。

## Kickoff

- [x] 盘点 Stage 04 申请、材料与导出持久化现状。
- [x] 复核 2026-08-01 源码现状并识别阶段文档漂移。
- [x] 原计划确认真实认证与租户隔离切片。
- [x] 按最新产品优先级把 Stage 05 拆为 Application、Observability 和 Auth/User 三轮。
- [x] 将 Application proposal workflow 调整为 Round 1 active。
- [x] 将真实用户、认证和多租户调整为 Round 3 deferred。
- [x] 创建 Stage 05 kickoff 文档和独立分支。
- [x] 确认 PostgreSQL ORM 和 migration 方案：TypeORM migrations，禁止 synchronize。
- [x] 建立 Stage 05 application persistence requirements、analysis 和 plan。

## Round 2（Completed Baseline）：Observability Monitoring Centre

- [x] 核查 Frontend、BFF、Python 当前监控、Token、日志和路由基线。
- [x] 冻结“业务账本进 BFF PostgreSQL，高频 Trace/Metric 直达 Collector”的边界。
- [x] 建立 `observability-monitoring-center` requirements、analysis、plan 和 tasks。
- [x] 完成 Gate A：telemetry schema、隐私规则和 correlation contract。
- [x] Python 采集每次 LLM 调用 usage、耗时、重试和终止状态。
- [x] BFF 持久化 agent run、LLM usage、产品事件和审计记录。
- [x] BFF 提供受保护、分页、聚合的 operations 查询 API。
- [x] Frontend 建立统一 Telemetry Client、批量队列和 API/SSE 自动埋点。
- [x] Frontend 接入 Chat、Application、Conversation 和 ErrorBoundary 业务事件。
- [x] 实现 `/workspace/operations` 监控页面及加载、空、错误、过期状态。
- [x] 接入 OpenTelemetry Collector、Prometheus、Tempo 与基础 Grafana dashboard。
- [x] 建立 Token、错误率、延迟、SSE 中断和 Tool failure 告警；不改变 Agent budget。

## Round 3（Deferred）：Auth、User 与多租户

以下任务本轮不启动：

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

- [ ] Round 3：设计 users/user_preferences schema。
- [x] 设计 visa_cases 与 application workflow/version schema。
- [x] 设计并迁移 conversations/messages schema。
- [x] 设计 workflow proposals schema；rolling summaries 留待后续。
- [x] 设计并迁移 Agent run/LLM usage schema。
- [x] 设计并迁移 durable audit log schema。
- [x] 建立 cases/conversations repository layer，controller 不直接依赖 ORM。
- [x] 将 BFF cases、application files、exports、conversations/messages 切到 PostgreSQL。
- [x] 前端从 BFF 恢复完整 workflow 与 conversations。
- [x] 幂等导入既有 cases.json 与 metadata.json。
- [x] 实现永久删除与数据库/物理文件级联清理。
- [x] 支持 BFF 重启后恢复完整申请。
- [ ] 增加全部 migration 从空库与升级路径的自动化验证。

## 持久审计

- [x] AuditLogService 写入数据库。
- [x] 审计 metadata sanitizer tests。
- [ ] 记录 auth、case、conversation、proposal 和 chat terminal events。
- [x] 禁止保存 question/answer/prompt/raw trace/CoT。
- [x] 实现受限 operator query。
- [x] 定义 retention 策略；Agent/usage/audit 定时清理等待生产策略批准。

## Round 2 详细记录

- 完整需求、风险、实现顺序和验收门见
  `observability-monitoring-center/README.md` 与同目录 `tasks.md`。

## Round 2+：前端性能优化与生产部署基础

- [x] 路由级代码拆分：将非 shell 的 public 和 workspace 路由转为 lazy 模块。
- [x] 首屏骨架屏：实现 ContentSkeleton 组件并接入 policy graph/card-grid/list。
- [x] 政策库首屏优先级：图谱优先加载，列表与分页降为低优先级。
- [x] Tailwind CSS 4 升级适配与 design-system 变量统一。
- [x] Docker 多阶段构建：frontend（Nginx + SSR）、BFF、Python 服务。
- [x] Docker Compose 生产配置：全栈服务编排、健康检查、环境变量。
- [x] Frontend SSR entry-server 骨架搭建。
- [x] React Query 统一数据层：application、conversation、policy-library、material-list。
- [x] 前端 bundle 体积分析与 ECharts 异步 chunk 隔离评估。
- [ ] 物理移动端视觉 QA 与完整部署环境监控栈启动（deployment follow-up）。

## 验证

- [ ] PostgreSQL migration 在本地 `memora_db` 成功执行。
- [ ] 申请创建、更新、列表、恢复、归档和永久删除测试通过。
- [ ] 材料/导出元数据持久化和级联删除测试通过。
- [x] 前端、BFF、Python build/test（Round 1 Agent 行为由 deterministic tests 覆盖）。
- [ ] Round 3：用户 A 不能访问用户 B 的资源。
- [ ] BFF 重启后所有 Stage 04 核心流程可恢复。
- [x] audit 不含敏感正文和内部推理。
- [x] monitoring 能区分 completed/cancelled/timeout/disconnect/upstream error。

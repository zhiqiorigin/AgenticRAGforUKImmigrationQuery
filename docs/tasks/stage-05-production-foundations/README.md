# Stage 05：Application 优化与用户基础设施

## 三轮拆分

Stage 05 按依赖关系拆成三轮，严格顺序执行：

1. **Round 1（Completed）：Application 优化**
   - application-aware Agent routing；
   - 只读申请上下文；
   - 服务端权威 proposal；
   - 用户逐项审阅；
   - 版本校验后的原子 apply。
2. **Round 2（Completed Baseline）：可观测性与监控中心**
   - 统一 request/run/trace correlation；
   - Agent、LLM、Tool、RAG 和 SSE 指标；
   - Token 与预估成本持久账本；
   - 前端产品埋点与体验指标；
   - 受保护的 `/workspace/operations` 监控页面。
3. **Round 3（Deferred）：User、认证与多租户**
   - 真实 OIDC/JWT；
   - users/user preferences；
   - 登录、注册和 session；
   - tenant isolation 与跨用户验证。

Round 1 继续使用当前 fixed development user 和已有 `CurrentUser`/owner-check 接口。
不选择身份 provider，不改登录流程，不引入多租户数据迁移。Round 1 的数据结构仍保留
`userId` 边界，避免第三轮返工，但不把多用户能力作为 Round 2 验收条件。

## 当前核心子阶段：Application Agent Proposal Workflow

申请辅助 Agent 的审计、实现和验证已经完成。Agent 可以读取绑定申请并生成结构化修改
建议，但不能直接修改正式 workflow；只有用户逐项审阅并点击应用后，BFF 才通过版本
校验和数据库事务产生新版本。

设计与执行清单见
`application-agent-proposal-workflow/README.md`。

日期：2026-08-01

## 阶段状态

状态：Round 1 completed，Round 2 observability completed baseline。Application proposal
闭环及监控中心均已实现并完成聚焦验证；生产部署仍由环境开关保护，Round 3 真实认证与
租户隔离继续延期。

当前分支：`codex/stage-05-application-optimization`。原
`codex/stage-05-observability-monitoring` 作为 Round 2 推荐实现分支；
`codex/stage-05-auth-tenant-isolation` 保留给 Round 3。

## 阶段总目标

先把 Stage 04 的申请辅助流程升级为安全、可恢复、需要用户确认的 Agent proposal 闭环；
产品数据契约稳定后，先建立可观测性和可验证的运行成本边界，再把固定开发身份升级为
真实用户、认证和租户隔离。

## 已完成基线

- PostgreSQL 已保存申请、完整 `CaseWorkflow`、版本快照、材料/导出元数据。
- PostgreSQL 已保存 BFF conversation 和 message；申请与对话查询已有 `userId` 边界。
- 前端可从 BFF 恢复申请和对话，LocalStorage 仅作为申请启动缓存。
- BFF 已有 provider-neutral `CurrentUser`、全局 `AuthGuard` 和资源 owner checks。
- 真实 Agent stream、Agent Core、conversation memory 和多签证流程已有可运行基线。
- 路由级代码拆分：public 与 workspace 非 shell 路由均已转为 lazy 模块。
- 前端骨架屏：`ContentSkeleton` 组件支持 card-grid/list/graph 变体。
- React Query：application、conversation、policy-library、material-list 统一数据层。
- Docker 多阶段构建：frontend（Nginx + SSR node）、BFF、Python 服务。
- Docker Compose 全栈编排：健康检查、环境变量、Collector/Prometheus/Tempo/Grafana。

## Round 1（Completed）：Application 优化

1. 通用问题只使用 `knowledge_base_search`。
2. 申请辅助问题进入 `application_assistant`；查看任务只读，修改任务只能针对前端提交的
   form data 字段 value 生成 typed proposal。
3. proposal 在 BFF 独立持久化，不再由前端从 extracted facts 临时推导。
4. 用户逐项接受、拒绝或编辑；未点击 apply 前正式 workflow 不变。
5. BFF 以 base application revision、目标字段冲突检查、事务和幂等键执行 apply。
6. 高频 revision 与低频 application version snapshot 分离，autosave 不产生大量完整快照。
7. 停止 assistant extracted facts 自动写入正式 case facts。

## Round 2（Completed Baseline）：可观测性与监控中心

- 设计与执行清单见 `observability-monitoring-center/README.md`。
- BFF 负责可信身份关联、业务事件、Token/成本账本和监控查询 API。
- Python 负责 Agent、模型、Tool 和 RAG 原始运行测量。
- Frontend 负责产品行为、Web 性能、API/SSE 体验数据以及监控页面。
- PostgreSQL 保存需审计和归属的数据；高频 metrics/traces 不写入业务主表。
- `/workspace/operations` 只读取 BFF 聚合 API，不直连 Python、Prometheus 或数据库。
- 当前固定开发用户阶段仅允许显式开发开关访问；Round 3 后绑定 operator/admin 权限。

## Round 3（Deferred）：User、认证与多租户

- 用可验证的 OIDC/JWT 会话替换固定开发用户。
- 前端登录、注册、退出、会话恢复和 401 跳转。
- users/user preferences 持久化。
- 全资源 tenant isolation 和跨用户负向测试。
- 认证与 proposal lifecycle 的持久审计。

Round 2 不执行 `auth-tenant-requirements.md`、`auth-tenant-analysis.md` 和
`auth-tenant-plan.md` 中的实现任务；这些文档保留为 Round 3 kickoff 输入。

## Round 3 之后的后续

- 更长期的跨租户成本分摊、容量预测和商业套餐额度。
- 基于生产基线持续调整告警阈值与 retention。

## 非目标

- 重写 Python RAG、policy reasoning 或 citation generation。
- 在 BFF 复制 Agentic RAG。
- Round 2 内实现真实登录、多用户迁移或大规模租户改造。
- Agent 自动提交 GOV.UK 表单或未经用户确认修改正式申请。

## 下一步

Round 2 仅剩目标部署环境中的监控栈启动、告警阈值调优及长期 retention 策略确认。
前端性能优化（骨架屏、路由拆分、React Query）和生产部署基础（Docker、SSR、Docker Compose）
均已完成基线实现；物理移动端 QA、ECharts 按需拆包和生产环境部署验证留待后续。
Agentic RAG 专用评估管道不属于本轮。业务开发顺序随后进入 Round 3 的真实用户、认证、
角色与租户隔离。

# Stage 04 BFF 生产化能力建设

日期：2026-07-23

## 阶段状态

状态：active。

分支：`stage/04-bff-production-readiness`。

Stage 04 从 Stage 03 检查点 `3afe7c3` 创建。启动基线已通过 BFF build
以及 14 个 Jest suites、37 项 tests；下一步是确认认证 provider 和
ORM/数据库方案。

## 阶段目标

在 Stage 03 已完成的 `apps/backend-bff` 模块化架构基础上，把当前仍是开发期/in-memory 的能力升级为可持续演进的生产化基础设施：

- 真实认证与授权
- 数据库持久化
- 持久审计
- 生产监控

这些能力仍然属于 BFF 产品层，不进入 `apps/backend-python`。Python AI 服务继续只负责 Agentic RAG、检索、证据、引用、答案生成和评估。

## 当前基线

Stage 03 已有：

- `auth`：开发期当前用户上下文。
- `users`：in-memory 用户资料与偏好。
- `cases`：in-memory 签证 case 上下文。
- `conversations`：in-memory 对话与消息。
- `audit`：in-memory 审计记录。
- `monitoring`：in-memory 请求、chat lifecycle、Python upstream 指标。

这些模块已经证明功能链路可行，但不能作为生产数据源。

## 成功标准

- BFF 有真实登录态，所有用户资源按 user ownership 隔离。
- conversations、messages、cases、users、audit logs 存入数据库。
- chat 请求能在数据库中持久保存用户消息、assistant final response、citations、reliability、case facts 更新。
- audit log 持久、可查询、脱敏，不保存 chain-of-thought、prompt、raw trace 或完整敏感正文。
- monitoring 支持生产观测：结构化日志、metrics、trace/correlation id、Python upstream 状态、chat lifecycle 状态。
- BFF 仍然不复制 Python RAG/policy reasoning 逻辑。

## 文档

- `requirements.md`：详细需求与边界。
- `analysis.md`：当前实现评估。
- `plan.md`：推荐技术路线与分阶段方案。
- `tasks.md`：实施任务清单与验收门槛。

## 非目标

- 不在本阶段重写 Python Agentic RAG。
- 不在 BFF 中实现政策推理、retrieval、embedding、reranking 或 citation generation。
- 不引入团队 workspace/multi-tenant 模型，除非产品明确需要。
- 不一次性实现完整商业计费、订阅、套餐和企业权限。

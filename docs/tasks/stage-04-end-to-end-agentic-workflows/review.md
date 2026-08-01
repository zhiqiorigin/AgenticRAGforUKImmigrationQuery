# Stage 04 System Milestone Review

日期：2026-08-01

## Review Conclusion

当前分支已达到可提交的开发里程碑基线。Agent Core、三层混合检索、真实 SSE、
conversation/case 持久化、申请工作区、政策导航和前端交互可以作为一个统一版本提交。
本 review 未发现阻止开发里程碑提交的构建或测试问题。

## Verification

- `pnpm --filter ./apps/frontend build`：通过。
- `pnpm --filter ./apps/backend-bff build`：通过。
- `pnpm --filter ./apps/backend-bff test -- --runInBand`：18 suites、55 tests 通过。
- `python -m pytest -q`：514 tests 通过，25 条既有 deprecation warnings。

## Residual Risks

### 1. 完整论文评测尚未在本 checkpoint 重跑

本次验证覆盖三端构建和自动化测试，但没有重新执行完整离线 Agent/RAG 评测数据集。
根 README 中的核心指标必须引用已有、可追溯的评测产物，并明确模型、数据集、时间和
运行配置，不能将单例 smoke 当作最终论文结果。

### 2. Stage 05 生产化仍未完成

真实认证、多租户隔离、持久审计、共享 Event/Checkpoint Store、生产监控和完整 migration
升级路径仍属于 Stage 05。当前固定开发用户模式适合论文原型与本地演示，不应描述为
生产级签证服务。

### 3. 超长对话仍需服务端游标分页

前端已对超过 40 条的聊天消息启用动态高度虚拟列表，但消息读取接口仍会一次返回完整会话。
数千条消息场景需要基于游标的倒序分页和“向上加载更早消息”。

### 4. 前端主 chunk 仍偏大

Vite 构建通过，但仍报告大于 500 kB 的既有 chunk warning。后续可按工作区页面和政策图谱
进行路由级拆包，不阻塞当前 checkpoint。

### 5. 旧 Agent V2 仅作为回归基线保留

生产兼容入口已使用新 Agent Core；旧 graph/node/policy 仍被 characterization 和论文评测
测试导入。应在完整 parity 评测之后单独清理。

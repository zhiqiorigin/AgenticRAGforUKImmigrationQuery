# Application Agent Proposal Workflow

日期：2026-08-01

状态：Round 1 Completed（2026-08-01）。

当前分支：`codex/stage-05-application-optimization`。

范围说明：本轮沿用 fixed development user 和现有 BFF user/owner-check abstraction。
真实登录、用户体系和多租户隔离属于 Stage 05 Round 2，不阻塞本轮实现。

## 目标

让 Agent 能够在绑定的签证申请中：

1. 在用户没有提供 `caseId` 时自行检索并解析目标申请；
2. 读取经过授权、大小受限的申请上下文；
3. 结合 GOV.UK 检索结果回答申请相关问题；
4. 只针对表单 submission data 中的字段 value 生成结构化修改提案；
5. 让用户逐项比较、接受、拒绝或编辑；
6. 只有在用户明确点击应用后，才由 BFF 原子写入正式申请并产生新版本。

核心安全不变量：

> Agent 不能直接修改正式申请。模型输出永远只是 proposal；只有经过身份校验、
> 所有权校验、结构校验和版本校验的用户命令可以改变正式 workflow。

路由采用两层 Agent 决策：顶层模型只判断通用政策域或 Application 域；进入统一的
`application_assistant` 后，再由受约束的 typed planner 判断查看、修改或澄清。工具权限
仍由 handler allowlist 和 Harness 强制执行，模型的分类结果不会直接获得写权限。

## 产品路由

| 用户意图 | Handler / Workflow | 可用能力 | 结果 |
| --- | --- | --- | --- |
| 通用政策问题 | `basic_qa_react` | `knowledge_base_search` | 带来源的回答 |
| 查看申请 | `application_assistant:inspect` | `application_case_search`、`application_context_read`、可选 `knowledge_base_search` | 只读回答，不产生 proposal |
| 修改申请 | `application_assistant:propose_change` | `application_case_search` → `application_context_read` → 可选 search → `application_change_propose` | 当前值与建议值的 proposal |
| 多个申请无法唯一解析 | `application_assistant` | `application_case_search` | 返回可点击的申请选择卡 |
| 没有任何申请 | `clarify` | `application_case_search` | 提示创建申请 |
| 用户点击应用 proposal | BFF command，不经过模型 | proposal apply transaction | revision +1，并创建一份 application version |

`application_change_propose` 只构造和校验提案，不是数据库 mutation tool。
修改路线必须成功读取同一申请的当前版本后才能调用 propose；查看路线不会获得 proposal
执行阶段，即使模型输出了修改参数也必须由 Harness 拒绝。

## 已交付实现

1. 已统一 canonical template id/version、legacy aliases 和 exact-version resolver。
2. 已建立 `ApplicationFormDataV1`、value-only 写入、dirty-field batching，以及彼此独立的
   application revision/version/field revision。
3. 已建立服务端 proposal 状态机、owner-scoped API、幂等 apply、immutable snapshot、
   conversation receipt 和 audit outbox 原子事务。
4. 已给 Python 注册 application case search/context read/change propose tools，并通过
   run-local read receipt 强制先检索、再读取、后建议。
5. 已让 Frontend 使用服务端 proposal，逐项审阅后显式 apply，并在 Chat 中显示持久化
   system receipt。
6. 已为所有公开工具事件增加受信任别名，前端不会展示内部函数名。
7. 已完成 monorepo build、BFF/Python tests 和本地页面渲染检查；详见
   [tasks.md](tasks.md)。

详细内容见：

- [requirements.md](requirements.md)
- [analysis.md](analysis.md)
- [plan.md](plan.md)
- [tasks.md](tasks.md)
- [round-1-architecture-audit.md](round-1-architecture-audit.md)

## Definition of Done

- 普通政策问题不会获得 application 工具。
- 用户无需在问题中提供 `caseId`；Agent 可以检索并解析当前申请。
- Agent 不能猜测 `caseId`，多个候选无法唯一确定时必须让用户选择。
- Agent 只能读取当前 user context 下工具返回的 case 快照。
- Agent 的任何输出都不会自动改变正式 workflow 或 confirmed facts。
- Agent 活动界面只显示面向用户的工具别名，不显示 Python 函数名或内部 tool id。
- proposal 可逐项比较、编辑、接受和拒绝，并能跨刷新恢复。
- apply 使用服务端 revision 和目标字段 `baseFieldRevision` 检查；目标字段冲突返回
  `409 proposal_conflict`，模板或提案基础不可用返回 `409 proposal_stale`。
- 无关字段被修改时，目标字段重新校验通过后 proposal 仍可应用。
- 自动保存可以增加 revision，但不会生成完整历史快照。
- 同一个 apply request 重试不会产生多个 application versions。
- 成功 apply 后整批建议只产生一份不可变 application version 和不含敏感正文的审计事件。
- 前端、BFF、Python 的 contract/build/test/eval gate 通过。

# Round 1 Requirements and Architecture Audit

日期：2026-08-01

结论：审计中识别的 Gate A-D 架构阻塞已在 Round 1 实现中解除。本文保留实施前问题记录，
用于解释为何本轮先冻结 schema identity、Form Data 写入面和服务端版本权威，再扩展
Agent tools。

## 1. 已确认正确的核心边界

- 通用政策问题继续使用 Basic QA + GOV.UK search。
- Application 问题进入独立 Handler，不扩张 Basic QA 权限。
- 查看任务只读；修改任务必须先读取当前表单。
- Agent 只能生成 field value proposal，不能修改 schema、step、material 或 metadata。
- 用户明确确认前，正式申请不能变化。
- 正式 apply 由 BFF 执行，不由 Python Tool 或模型执行。
- apply 成功后 Chat 显示 BFF 生成的结构化 System receipt。
- 真实用户、OIDC/JWT 和跨租户验证属于 Round 2。

## 2. 阻塞问题

### P0-1：Schema identity 当前不一致

`CaseWorkflow.templateId` 由 `templates.ts` 生成，例如
`student-application-template`；真正驱动前端 Schema Renderer 的 JSON id 是
`student-visa-application-flow`。当前前端通过 route 查找 JSON，而不是通过
case 的 template id/version 精确解析。

影响：

- BFF 无法根据 case template id 找到前端实际渲染的 schema；
- Agent proposal 无法证明 target field 来自同一模板；
- “按旧版本校验”目前没有可靠身份基础。

修正：

- 建立 canonical schema id/version；
- 为已有 template ids 提供显式 legacy alias；
- 新 case 保存 canonical schema reference；
- 禁止用 route 作为长期 template identity。

### P0-2：前端会隐式升级已保存模板

`reconcileApplicationTemplate()` 每次恢复申请都用当前 `createWorkflowFromTemplate()`
覆盖 template id/version，并把当前模板内容与旧 workflow 合并。

影响：

- 旧申请无法按原版本复现；
- proposal base template 与用户实际看到的模板可能漂移；
- stale/version 校验失去含义。

修正：

- 加载时只解析 case 已绑定的 exact schema version；
- 模板升级必须是显式 migration command；
- 未知旧版本进入 read-only，不得自动套用最新版。

### P0-3：BFF 不是 Form Data 和 application revision 的权威

`CreateCaseDto/UpdateCaseDto` 只校验 workflow 是 object。`CasesService.update()` 接受客户端
整份 JSONB，并从客户端 workflow 的 `version` 取值；没有 compare-and-swap。

影响：

- 客户端可以改变 schema/metadata/version；
- 多标签页可以相互覆盖；
- proposal revision/target conflict 检测不可靠；
- value-only 安全边界不存在。

修正：

- 新增 `ApplicationFormDataV1` DTO；
- v1 value 类型按现有 UI 收窄为 `string | null`；
- 所有手工编辑和 proposal apply 使用同一个 BFF value-only reducer；
- application revision 只由 BFF 增加；
- 更新使用 `WHERE application_revision = baseRevision` 或 row lock；
- application revision 与不可变 application version snapshot 分离，普通 autosave 不保存
  完整历史快照。

Round 1 可以先通过 adapter 从现有 `workflow.fields[].value` 投影 Form Data，无需立刻
重写全部 JSONB 存储；但新的写 API 不能再接受整份 workflow。

### P0-4：当前 Chat 会自动写入 Agent facts

`ChatService.syncCaseFromResponse()` 把 `agentState.extractedFacts` 直接合并进 case
`knownFacts`；Frontend 也会对每个 final response 调用 `proposeAssistantFacts()`。

影响：

- 用户未确认时正式 case 已变化；
- 普通回答可能产生本地 proposal；
- BFF 和 Frontend 同时维护不一致的事实状态。

修正：

- 在 Application proposal 接入前先停止自动 merge；
- `assistant-proposed` 与 `case-confirmed` 分层；
- 只有 BFF apply transaction 可以产生正式 Form Data change。

### P0-5：Application Agent 生产路径尚不可运行

当前：

- `RouteAgent` 没有 production workflow rules，且 `decide()` 是同步规则；
- `WorkflowHandlerRegistry` 为空；
- Tool Catalog 只注册 `knowledge_base_search`；
- `application_context_read` 无 provider；
- tool allowed handler 是旧的 `application_context_react`；
- `HarnessRunContext.runtime_scopes` 默认为空；
- read input 仍是 `summary|facts|progress|materials`，没有动态 fields/form data；
- tool 仍依赖 runtime 预先提供 `case_id`，不能自行 case search。

修正：

- 增加 structured application intent classifier，并明确是否把 Router 改为 async；
- 注册 `application_assistant` 和三个 application tools；
- runtime bundle 提供 bounded portfolio/snapshots；
- read tool 使用 resolved `caseRef`，不是模型或用户提供的 case id；
- runtime context 保存 read receipt；
- application tools 取得明确 runtime scopes。

### P0-6：Conversation case selection 与现有绑定规则冲突

Frontend 创建 conversation 时通常直接绑定当前 application。BFF
`assertCaseBinding()` 禁止已存在 conversation 使用不同 case；未绑定 conversation
也没有“选择后绑定一次”的 command。

修正后的语义：

1. 已绑定 conversation：bound case 优先级最高，不能被 active-page hint 覆盖；
2. 未绑定 conversation：Agent 可以返回 case selection；
3. 用户选择后由 BFF 执行 bind-once；
4. 已绑定对话若要处理另一申请，应新建对话，不允许静默换绑。

### P0-7：Apply 与 Chat receipt 必须原子

当前 conversation repository 与 cases repository 分别保存。若先修改申请，再追加 receipt，
receipt 失败会造成“申请已修改但 Chat 没有结果”；反过来也可能产生虚假成功消息。

修正：

同一个 TypeORM transaction 必须完成：

1. 锁定 proposal 和 case；
2. revision/CAS 与目标字段冲突检查；
3. value-only reducer；
4. case workflow/version 保存；
5. immutable workflow snapshot；
6. proposal accepted；
7. idempotency result；
8. structured conversation action receipt。

### P0-8：共享 schema 与现有 renderer 存在双来源

当前 `templates.ts` 构造 `CaseWorkflow.fields/steps/materials`，
`views/application/workflows/*.json` 驱动 Schema Renderer。两者通过 route 和 field id
约定配合，但没有 contract test 证明完整一致。

修正：

- 共享包必须先建立 canonical registry 和一致性测试；
- 测试每个 route 的 schema field id 都能在 Form Data projection 中解析；
- Python 不复制 schema；
- BFF/Frontend 使用同一 condition semantics。

## 3. 重要但非阻塞的 P1 问题

### P1-1：Value 类型范围过宽

计划曾定义 `string | number | boolean | string[] | null`，但当前 `WorkflowField.value`
和所有 store update 都是 string。Round 1 应先冻结为 `string | null`，以后再通过 schema
version 升级 typed values。

### P1-2：Proposal 状态机不完整

原状态机缺少 `ready_to_apply`，却包含持久化 `applying/failed`。

建议：

```text
pending_review -> partially_reviewed -> ready_to_apply -> accepted
                                           |              |
                                           +-> rejected   +-> stale
```

- `applying` 是前端 request 状态，不必成为长期 proposal 状态；
- transient `apply_failed` 是 action receipt，proposal 可保持 `ready_to_apply` 重试；
- 所有 change 都 reject 时直接标记 proposal rejected，不增加 revision，也不创建
  application version。

### P1-3：Public tool event 会静默丢弃 Application tools

`PublicAgentTool` 尚未包含 application tool names。Event emitter 遇到未知 tool 会返回
`None`，因此前端完全看不到调用，而不仅是显示名不好看。

修正：

- 扩展 public enum/contract；
- 建立单一 presentation registry；
- event 增加 `displayName`；
- Frontend 未知工具使用安全 fallback。

### P1-4：Harness run state 不能放在单例缓存

Harness 当前持有跨 run 的 `_completed` 和 `_call_counts`。Application read receipt 应放在
`HarnessRunContext` 或独立有界 run store，不能新增到单例全局字典并无限增长。

### P1-5：System receipt 数据重复与隐私

Conversation receipt 只持久化 proposal/case/version/count/field ids 等引用。详细旧值和
新值从 owner-scoped proposal API 读取并结构化渲染，避免在 conversation 中复制敏感值。

## 4. 修正后的 Round 1 实施顺序

### Gate A：Schema 与写入权威

1. 冻结 canonical template identity 和 legacy aliases。
2. 建立共享 schema registry/condition contract。
3. 建立 `ApplicationFormDataV1` projection adapter（`string | null`）。
4. 禁止 implicit template upgrade。
5. 实现 BFF value-only manual update + server-owned revision/CAS。
6. 分离高频 application revision 与低频 application version checkpoint。
7. 停止 Chat extracted facts 自动写入。

### Gate B：Proposal domain

1. proposal/change/idempotency migration。
2. exact-version validator。
3. decision 状态机。
4. target-value conflict check + atomic apply + 单个 application version snapshot +
   conversation receipt。
5. bind-once conversation case command。

### Gate C：Application Agent

1. structured route/task-mode contract。
2. request-scoped portfolio/snapshot bundle。
3. `application_case_search`。
4. 重写 `application_context_read` 的动态 fields/Form Data contract。
5. run-local read receipt。
6. value-only `application_change_propose`。
7. public tool activity contract。

### Gate D：Frontend

1. schema registry/template identity migration。
2. value-only API 和 authoritative refresh。
3. 移除本地 `proposeAssistantFacts/applyProposal` 权威行为。
4. server proposal review。
5. case selection/bind-once UI。
6. System receipt card 和 tool aliases。

### Gate E：验证

- contract fixtures across Python/BFF/Frontend；
- exact template/version and legacy alias tests；
- manual edit/proposal concurrent revision CAS 和 target-value conflict；
- autosave 不产生完整 version snapshot；
- 无关字段变化不使 proposal 整体失效；
- no mutation before apply；
- all-rejected no-version-change；
- apply/receipt atomic rollback；
- conversation-bound case isolation；
- tool routing/read-before-propose；
- stream/non-stream parity；
- refresh restore and accessibility。

## 5. Readiness 判断

Round 1 已完成 Gate A-D，实现边界与安全不变量已经落入代码。Gate E 已通过 monorepo
build、BFF 64 项测试、Python 517 项回归测试和本地页面渲染检查；一个既有流式取消测试
在当前环境会挂起，因此被明确排除并记录，而不是计入通过结果。

## 6. Final design validation（2026-08-01）

最终复核确认总体边界成立：Agent 只读并提出 value-only proposal，BFF 拥有正式数据和
事务，Frontend 负责审阅，用户显式 apply 后才产生正式变化。

本轮又修正了以下容易在实现期出错的设计：

1. 分离高频 `applicationRevision`、低频 `applicationVersion` 和模板版本。
2. 增加 BFF-owned `fieldRevision`，避免无关字段导致整份 proposal stale，也能识别
   字段修改后改回原值的 ABA 冲突。
3. 明确 Agent snapshot 只保证 read receipt 时点一致，不承诺模型运行期间绝对最新；
   proposal 持久化和 apply 都必须再次检查。
4. 明确 `portfolio + snapshotsByCaseRef` 的 runtime-only、预算、分页和过期语义。
5. 明确 Stage 04 `workflowVersion`/snapshot 的迁移与 legacy proposal 处理。
6. 明确 apply 使用单一 transaction coordinator 和 durable audit outbox。
7. 解决 receipt 不保存敏感值但 transcript 要恢复逐项 diff 的保留期矛盾。
8. 明确 frontend dirty-field batching、导航 flush 和冲突恢复，避免按键级 revision。
9. Python 只处理不透明 `caseRef`，数据库 `caseId` 只能由 BFF 注入。

设计层面没有剩余的架构阻断项；剩余风险属于实现验证，必须通过 Gate A migration/contract
tests、Gate B transaction/concurrency tests 和 Gate C Agent process eval 后才能宣布
Round 1 ready。

# Implementation Plan

## 2026-08-01 Architecture Audit Correction

实现前先执行
[`round-1-architecture-audit.md`](round-1-architecture-audit.md) 的 Gate A。
当前不能直接从 Agent tools 开始：现有 case template id 与前端 flow schema id 不一致，
Frontend 会隐式升级 template，BFF 仍接受整份 workflow/version，proposal stale 和
value-only mutation 因此尚无可靠基础。

Round 1 采用渐进式兼容方案：

- 对外冻结 `ApplicationFormDataV1`，value 为 `string | null`；
- BFF adapter 从现有 `workflow.fields[].value` 投影/回写；
- 新写接口只接受 field values + base revision，不接受整份 workflow；
- 将高频并发控制 `applicationRevision` 与低频历史快照 `applicationVersion` 分离；
- 全量 JSONB 正规化可以后续迁移，但 schema identity、revision CAS 和 value-only
  reducer 必须本轮完成。

## Stage 05 轮次边界

本计划属于 Round 1，只复用当前 fixed development user 与已有 owner-check abstraction。
真实 user store、OIDC/JWT、登录流程和跨租户集成测试属于 Round 2。Round 1 不应为等待
身份 provider 而暂停，也不应删除已有 `userId` 数据边界。

## 方案选择

采用“server-authoritative proposal + explicit apply command”。

Application 查看路线使用 bounded ReAct：

1. Reason：typed planner 判断 `identity | fields | progress | materials | summary`；
2. Act：搜索授权申请并按问题需要读取真实动态投影；
3. Observe：获得本次 run 的 authoritative snapshot；
4. Answer：模型基于 observation 回答具体问题。

宽泛的完整性、问题和建议询问读取 `summary`，不能退化为固定的 X/Y 步骤回复。明确的
步骤询问仍读取 `progress`。修改意图在 Observe 后进入 typed value-only proposal，
而不是直接写正式表单。

不采用以下方案：

- **直接 application update tool**：模型可越过 review，风险不可接受。
- **仅使用 Harness `USER_CONFIRMATION`**：缺少跨请求业务状态、版本锁和事务。
- **继续把 proposal 放在 workflow JSONB**：无法可靠做状态约束、查询、幂等和并发控制。
- **任意 JSON Patch**：target surface 太大，难以按模板验证。
- **Python 直连产品数据库**：违反 BFF 数据所有权边界并扩大权限。

## Workstream A：共享 contract

冻结 v1 schema：

- `ApplicationTaskMode`: `inspect | propose_change | clarify`
- `ApplicationContextSnapshot`
- `ApplicationPortfolioItem`
- `ApplicationCaseSearchResult`
- `CaseSelectionRequired`
- `ApplicationChangeDraft`
- `ApplicationProposalDraft`
- `ApplicationProposal`
- `ProposalDecision`
- `ApplyProposalRequest/Response`
- stable error codes

建议使用 JSON Schema/OpenAPI contract test 确保 Python、BFF、Frontend 三端一致。

proposal change v1 只支持 schema field value replacement/clear。

### Dynamic application template contract

建立 BFF 可使用的 versioned template registry。每个 case 通过
`templateId + templateVersion` 精确解析 schema：

```typescript
type ResolvedApplicationTemplate = {
  id: string
  version: number
  route: string
  fields: FieldDefinition[]
  steps: StepDefinition[]
  materials: MaterialDefinition[]
}
```

第一阶段把现有 `templates.ts`、`workflow-schema.ts` 和 v2 JSON schema 提取为新的
monorepo 共享领域包，例如：

```text
packages/application-domain/
  schemas/
    student/3.json
    skilled-worker/2.json
    family/2.json
    visitor/3.json
  src/
    contracts.ts
    registry.ts
    conditions.ts
    reducer.ts
    validator.ts
```

- Frontend 使用 registry + conditions 渲染对应流程。
- BFF 使用同一 registry + validator + reducer 校验并 apply proposal。
- Python 不复制模板定义，只消费 BFF 根据该 schema 生成的安全动态投影。

这样前端和服务端不会出现相同 `fieldId` 含义不同的问题。

表单实例单独保存 submission data：

```typescript
type ApplicationFormData = {
  schemaVersion: 1
  templateId: string
  templateVersion: number
  applicationRevision: number
  applicationVersion: number
  values: Record<string, string | null>
}
```

Schema 决定如何渲染；`ApplicationFormData.values` 才是前端提交、BFF 保存和 Agent
proposal 最终允许变更的数据。

`application_context_read(fields)` 返回动态 descriptor + submission value：

```json
{
  "template": { "id": "student-application-template", "version": 3 },
  "fields": [
    {
      "id": "cas_number",
      "label": "CAS number",
      "dataType": "text",
      "required": true,
      "visible": true,
      "value": "..."
    }
  ]
}
```

proposal validator 根据 resolved template 查找 target，并执行 route/version-specific
类型、枚举、条件可见性和必填校验。未知模板或版本进入 read-only safe degradation。

正式 apply 的 reducer 也来自共享领域包：

```typescript
const nextWorkflow = applyWorkflowChanges({
  template: registry.resolve(workflow.templateId, workflow.templateVersion),
  formData,
  changes: acceptedChanges,
})
```

BFF reducer 只允许写 `formData.values[fieldId]`。`updatedAt`、source、application
revision/version
等 metadata 由服务端生成，Agent 不能提供。BFF 返回新的 form data 后，Frontend 用相同
template/version 重新渲染；不会额外同步一份“Agent 表单状态”。

### Revision 与历史快照

`applicationRevision` 和 `applicationVersion` 必须分开：

| 操作 | Revision | 创建完整 Version Snapshot |
| --- | --- | --- |
| 普通字段 autosave | +1（每批写入一次） | 否 |
| Agent 读取/生成 proposal | 不变 | 否 |
| proposal decision/reject | 不变 | 否 |
| proposal apply 成功 | +1 | 是，一批变更一份 |
| apply stale/conflict/failed | 不变 | 否 |
| 阶段确认、提交前确认、显式 checkpoint | 按写入增加 | 是 |

历史版本用于用户理解、恢复和审计；revision 只用于并发控制，因此 revision 数值很大不是
问题，但不得同步生成同等数量的完整 JSONB 快照。前端输入应按 field/section 批量提交，
不能把每个按键变成一次 revision。

每个字段另有 BFF-owned `fieldRevision`。proposal change 保存
`baseFieldRevision`，apply 只在目标字段 revision 未变化时继续。这样既允许无关字段更新，
也能识别“字段被修改后又改回原值”的 ABA 冲突；不能只比较字符串值。

### Existing data migration

现有 `workflowVersion` 同时承担 revision 和 snapshot number，迁移必须显式处理：

1. 新增 `application_revision` 和 `application_version`，不直接重用含义模糊的旧列。
2. `application_revision` 初始回填为现有 `workflow_version`；后续每批正式写入递增。
3. `application_version` 回填为该 case 已有有效 checkpoint 的最大连续序号；现有 snapshot
   rows 保留为 legacy checkpoints，不重写历史内容。
4. 新增 BFF-owned `field_revisions jsonb`（或等价规范化表），给现有字段回填
   `fieldRevision = application_revision`。首次写入后开始精确字段级跟踪；
   legacy proposal 不允许跨迁移 apply。
5. 新增 schema/template identity columns 或受校验的 projection，迁移后禁止客户端提交
   revision、version、fieldRevision。
6. rollout 期间 BFF 可以短期双读旧字段，但只写新字段；兼容窗口结束后删除旧写路径。
7. migration 必须覆盖空库、现有 Stage 04 数据、rollback 前置检查和重复执行保护。

如果未来表单出现可重复人员、地址或旅行记录，不使用自由 JSONPath，而扩展语义 answer
locator：

```typescript
type AnswerRef = {
  fieldId: string
  instanceId?: string
}
```

`instanceId` 必须来自 read result，由服务端创建和验证。

## Workstream B：BFF authoritative domain

新增：

- `application_workflow_proposals`
- `application_workflow_proposal_changes`
- 可选 `application_workflow_proposal_decisions`，或把 decision 保存在 change row
- apply idempotency key/result 约束

API 草案：

- `GET /cases/:caseId/application-context`
- `GET /cases/:caseId/proposals`
- `GET /cases/:caseId/proposals/:proposalId`
- `PATCH /cases/:caseId/proposals/:proposalId/changes/:changeId`
- `POST /cases/:caseId/proposals/:proposalId/reject`
- `POST /cases/:caseId/proposals/:proposalId/apply`

内部 service：

- resolve exact application template/version
- validate draft against current workflow/template
- create proposal at base revision，并保存每个目标字段的 base value
- transition decision/status
- apply accepted changes with transaction/revision CAS + target-value conflict check
- create one application version checkpoint and audit metadata

同时停止 `ChatService.syncCaseFromResponse` 将 assistant-inferred facts 自动写入正式
`knownFacts`。如需保留，它们只能进入 conversation memory 的 proposed/inferred 层。

Apply 需要一个 BFF transaction coordinator，使用同一个 TypeORM transaction manager
完成 case/Form Data、checkpoint、proposal、idempotency result、conversation receipt 和
audit outbox row。不能由多个 service 各自 `save()` 后假设整体原子。外部 metrics/logging
只在 commit 后发送。

## Workstream C：Python application workflow

新增生产 handler：

- `application_assistant`
- application intent rule/workflow
- tool allowlist：
  - `application_case_search`
  - `application_context_read`
  - `knowledge_base_search`
  - `application_change_propose`

实现 request-scoped `ApplicationPortfolioProvider` 和 `ApplicationContextProvider`，
数据来自 BFF 在当前 user context 下生成的 portfolio index/snapshot。

BFF 为每次 run 构造 `portfolio + snapshotsByCaseRef` runtime bundle。bundle 不进入普通
prompt，只能由 runtime-scoped tools 读取；它必须设置 case/field/character 上限和有效期。
如果 active cases 超过 bundle 上限，返回可分页的 case selection，不允许静默丢弃候选。

`application_case_search`：

- 不要求用户提供 `caseId`；
- 接受可选 route、title、stage 和 current-application hint；
- 只返回工具验证过的不透明 `caseRef`；
- 唯一匹配时解析目标申请；
- 多个候选无法消歧时返回 typed selection candidates；
- 普通政策问答不能调用该工具。

`application_change_propose`：

- 不写数据库；
- 只接受 `fieldId + proposedValue + reason`；
- 校验模型参数和本次 snapshot 中存在的 field；
- 拒绝 schema、step、material 和 metadata mutation；
- 产生 typed proposal draft；
- draft 带服务端注入的 `baseApplicationRevision` 和目标字段 base values；
- final response 只引用该 draft，不声称已修改申请。

Handler 使用显式状态机，不让模型自由跳转：

```text
route_application
  -> resolve_case
  -> classify_task_mode
       -> inspect
            -> read_context
            -> optional_policy_search
            -> answer_without_proposal
       -> propose_change
            -> read_current_context
            -> optional_clarify_or_policy_search
            -> validate_read_token
            -> build_proposal
            -> answer_with_pending_proposal
```

`read_current_context` 成功后由 Harness 保存不可伪造的
`ApplicationReadReceipt(caseRef, applicationRevision, sections)`。proposal tool 必须引用
Harness 注入的 receipt；模型参数中不接受自由填写的 base revision。这样可以强制落实
“先查看当前表单，再建议修改”。

Receipt 与 run id 绑定并有短时有效期。BFF 收到 final draft 后再次检查目标字段的
`fieldRevision`；已变化或 receipt 过期时返回 `proposal_generation_conflict`，要求重新读取，
不能把旧建议包装成最新 proposal。

路由安全条件：

- 无申请：clarify/create application；
- 多个 case 无法消歧：返回 selection UI，暂停 proposal workflow；
- 非 application intent：basic QA；
- application intent：case search -> context read -> application handler；
- 涉及政策判断时仍必须 search，proposal citation 只能引用本轮 accepted evidence。

## Workstream D：Chat/BFF bridge

1. BFF 获取当前 user context 下的 bounded portfolio index、active hint 和可用 snapshot。
2. portfolio runtime context 随 chat request 传给 Python，但不直接注入模型 prompt。
3. Agent 通过 case search tool 解析目标；必要时返回 case selection。
4. 解析成功后通过 context read 获取具体申请区域。
5. Python final response 返回可选 proposal draft。
6. BFF 校验并持久化 draft。
7. BFF 将持久化后的 proposal reference 放入统一 chat response/SSE final。
8. conversation message 保存 proposal id/case binding，不重复保存完整敏感上下文。

失败策略：

- proposal 持久化失败不能伪装成功；
- 可以保留回答，但返回明确 `proposalUnavailable` 状态；
- SSE 重放用 run/message 唯一键避免重复 proposal。

## Workstream E：Frontend

- 移除 final response -> `proposeAssistantFacts` 本地推导。
- 用 BFF 返回的 proposal id 获取/订阅 authoritative proposal。
- 复用 `WorkflowProposalReview` 的 visual diff，action 改为 API mutation。
- 所有 decision 默认 pending。
- apply 成功后使用 response Form Data 替换 store，并刷新 proposal/activity/revision/version。
- target conflict 显示具体冲突字段；模板或 proposal 基础不可用时显示 stale。无关字段变化
  由 BFF 重校验目标字段后继续，不在客户端合并。
- loading、重复点击、部分失败、离线恢复和无障碍状态提示齐全。

Manual form edit 不按键发送请求。Frontend 维护 dirty field set，按 blur、短 debounce 或
显式保存把多个 value 合成一批；导航/切换 case 前 flush，失败时保留 dirty 状态并允许重试。
每批请求携带 `baseApplicationRevision`，409 后获取 authoritative Form Data，并针对 dirty
字段显示冲突，不能静默覆盖或丢弃本地输入。

### Interaction feedback and durable receipts

Apply 不通过 Python Agent，也不要求模型生成第二条回答。BFF 在 proposal apply transaction
成功后生成 `ApplicationActionReceipt`，并以结构化 system/application-action message
追加到原 conversation。

Receipt 本身只保存非敏感摘要和 proposal reference。详细旧值/新值继续来自 owner-scoped
proposal change rows；这些 rows 的保留期不得短于 receipt 的详细展示期。详细数据到期后，
恢复 transcript 时降级成字段 label、数量和版本摘要，不能既删除 proposal values 又承诺
永久显示逐项 diff。

建议扩展：

```typescript
type ConversationMessageKind = 'chat' | 'application_action'

type ConversationMessage = {
  // existing fields
  kind: ConversationMessageKind
  applicationAction?: ApplicationActionReceipt
}
```

Apply response：

```json
{
  "application": {
    "applicationRevision": 42,
    "applicationVersion": 7,
    "formData": {}
  },
  "proposal": {
    "id": "proposal-1",
    "status": "accepted"
  },
  "receipt": {
    "type": "changes_applied",
    "proposalId": "proposal-1",
    "caseId": "case-1",
    "applicationTitle": "Student visa application",
    "affectedFieldCount": 2,
    "affectedFieldIds": ["nationality", "cas_number"],
    "applicationRevision": 42,
    "applicationVersion": 7,
    "occurredAt": "..."
  }
}
```

Frontend 状态：

1. 点击 Apply 后显示 `Applying changes…`，按钮禁用。
2. 收到成功 response 后用 authoritative Form Data 刷新表单。
3. 将原 proposal card 更新为 `Applied`。
4. conversation timeline 展示 receipt card：
   `2 changes applied to Student visa application`。
5. conflict/stale/failed 时展示明确的 `No changes were applied`，不做乐观成功。

Receipt 本身只保存引用和非敏感摘要。用户展开详细 diff 时，从 proposal API 获取数据，
避免在 conversation message 中复制敏感 form values。

Chat transcript 目标形态：

```text
User
  把我的国籍改成法国

Agent activity
  ✓ Application finder
  ✓ Application review
  ✓ Suggested changes

Assistant
  I prepared 1 suggested change for your Student visa application.

Proposal
  Nationality
  China -> France
  [Reject] [Accept]

System
  Changes applied
  Student visa application
  Nationality: China -> France
  Workflow version 13
```

System block 不是 assistant text，也不触发新的模型调用。它由 BFF apply response 和
持久化 proposal changes 组成，Frontend 使用专用 `ApplicationActionReceiptCard`
结构化渲染。

## Workstream F：Public tool presentation

当前 `PublicAgentEvent` 已有 tool `name` 和 lifecycle `label`，
`runtime/events.py` 也有受信任 `_TOOL_LABELS`；但
`AgentActivityTimeline.tsx` 仍直接显示 `activity.name`。

改造：

1. 扩展 `PublicActivityEvent`，增加 `displayName`。
2. 将 `_TOOL_LABELS` 升级为 typed presentation registry：

```python
class PublicToolPresentation(BaseModel):
    display_name: str
    started_label: str
    completed_label: str
    failed_label: str
```

3. 为四个 application/general tools 注册公开名称。
4. BFF 对 Public Agent Event 原样转发 `displayName`，不重新生成别名。
5. Frontend `AgentActivity` 增加 `displayName`，按 `name` 聚合、按
   `displayName` 渲染。
6. 把 `<code>{activity.name}</code>` 改成普通文本，并为旧事件提供
   `Assistant tool` fallback。
7. 如果后续引入 i18n，Frontend 可用稳定 `name` 查找本地翻译；服务端
   `displayName` 继续作为协议回退值。

不能把 Function Calling description 当作 UI 名称，因为它面向模型、可能较长并会随
prompt/tool schema 调整。公开别名属于版本化 transport contract。

## Workstream G：验证

### Python

- route matrix：general/application/no-case。
- case resolution：conversation binding、active hint、唯一匹配、多候选、零候选。
- task mode：inspect 不产生 proposal；propose_change 必须先 read。
- propose-before-read、cross-case receipt 和 stale receipt 必须失败。
- handler tool allowlist 和 runtime scope。
- context budget/redaction。
- invalid target/operation。
- proposal evidence grounding。
- prompt injection 不可触发 mutation。

### BFF

- entity/migration/repository/service/controller。
- 当前 user context 下的 wrong-case/wrong-proposal ownership。
- stale CAS、并发双 apply、idempotent retry。
- edited value schema validation。
- Student/Skilled Worker/Family/Visitor template-specific validation。
- unknown/old template version safe degradation。
- schema immutability 和 value-only reducer tests。
- apply success receipt、conflict/stale/failed no-success-receipt 和 conversation restore tests。
- transaction rollback 不产生半个 workflow/version。
- chat stream 与非流式 contract 一致。
- extracted facts 不再自动成为 confirmed case facts。

### Frontend

- server proposal render。
- accept/reject/edit 和禁用条件。
- conflict/stale 409、retry 和 authoritative refresh。
- tool alias、未知工具 fallback 和旧事件兼容。
- applying/applied/conflict/stale/failed feedback 与刷新恢复。
- accessibility 与 responsive review。

### 建议命令

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test -- --runInBand
cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agentic_rag_eval
```

## 文件级预估

Python：

- `app/core/agent_core/service.py`
- `app/core/agent_core/router.py`
- `app/core/agent_core/contracts.py`
- `app/core/agent_core/tools/application_context.py`
- 新 application handler/proposal tool
- `app/schemas/chat.py`
- agent core tests/evals
- public event schema/tool presentation registry tests

BFF：

- `src/cases/*proposal*`
- TypeORM entities + migration
- `src/chat/chat.service.ts`
- chat request/response DTO + mapper
- proposal/ownership/concurrency tests

Frontend：

- `src/store/useApplicationStore.ts`
- `src/store/useChatStore.ts`
- `src/features/application/WorkflowProposalReview.tsx`
- cases/proposal API and shared types
- `src/types/api.ts`
- `src/features/chat/agentRun.ts`
- `src/components/chat/AgentActivityTimeline.tsx`
- 新 `src/components/chat/ApplicationActionReceiptCard.tsx`

## 第一实现切片

先完成 Gate A：统一 canonical template identity/legacy aliases，停止加载时隐式升级，
建立 `ApplicationFormDataV1` 兼容投影和 value-only manual update API，并让 BFF 独占
application revision 的 compare-and-swap 推进，同时把 revision 与历史 application
version snapshot 分离。随后再实现 proposal domain 和 apply transaction。否则 proposal
的 target、base revision 和冲突判定都建立在不稳定基线上。

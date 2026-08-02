# Requirements

## 1. 用户结果

当用户在某个申请上下文中询问“帮我填写、更新、规划或检查申请”时，系统应读取该申请，
回答问题，并把建议以可比较的变更卡片展示。用户可以逐项接受、拒绝或编辑；正式申请在
点击“应用已接受的更改”以前保持不变。

## 2. 范围

### 本轮身份假设

- 继续使用当前 fixed development user。
- 复用已有 `CurrentUser`、`userId` 和 case owner-check 边界。
- 不接入 OIDC/JWT，不实现登录注册，不做多用户数据迁移。
- proposal schema 保留 `userId`，但跨租户能力不是 Round 1 的交付目标。

### 包含

- 通用问答与 application-assistance 的路由分流。
- 只读申请上下文工具。
- 只针对前端 form submission data 字段 value 的 typed proposal。
- 步骤、材料和 schema 可读取与解释，但本轮不可由 Agent 修改。
- proposal 服务端持久化、恢复、逐项决定和原子 apply。
- base application revision、目标字段冲突检测、幂等和审计。
- chat/SSE 返回 proposal reference。
- 前端差异比较与用户确认。

### 暂不包含

- Agent 自动提交 GOV.UK 表单。
- Agent 自动上传、删除或替换材料文件。
- 用自然语言直接执行不可逆动作。
- 任意 JSON Patch、任意 JSONPath 或模型提供的数据库字段名。
- 任意或静默 proposal rebase；仅允许服务端对 proposal 涉及的目标字段做安全重校验。

### 版本模型

- `applicationRevision` 是高频、单调递增的并发控制号。每次正式 Form Data 写入只增加
  一次 revision，不要求保存完整历史快照。
- `applicationVersion` 是低频、具有业务意义的不可变快照序号，不等同于 revision。
- BFF 为每个字段维护服务端 `fieldRevision`。一次写入涉及的所有字段使用该次新的
  `applicationRevision` 作为 `fieldRevision`；模型和前端不能提交或修改它。
- 普通字段自动保存只更新当前 draft 和 `applicationRevision`，不得为每次输入或 autosave
  生成完整 application version。
- 只有以下节点默认创建新的 application version：
  - application 创建；
  - 一批已接受的 Agent proposal 被成功 apply；
  - 用户完成阶段确认或提交前确认；
  - 用户显式创建版本或执行恢复。
- proposal decision、reject、失败的 apply、只读 Agent 操作都不增加 revision，也不创建
  application version。

## 3. 功能需求

### FR-1 路由

- 通用政策问题继续走 `basic_qa_react`，只允许政策检索工具。
- application handler 内部必须把任务分类为：
  - `inspect`：查看、总结、检查进度、列出材料或解释当前字段；
  - `propose_change`：填写、修改、更新或清空 form data 中的字段 value；
  - `clarify`：目标申请、目标字段或新值不足。
- 用户不需要在自然语言中提供 `caseId`。
- 识别到 application intent 后，Handler 使用 `application_case_search` 检索当前 user
  context 下的申请摘要。
- case resolution 优先级：
  1. conversation 已确认绑定的 application；
  2. 前端当前打开且经 BFF 校验的 application hint；
  3. 用户话语中的 route/title/stage 与唯一候选匹配；
  4. 当前只有一个 active application；
  5. 其他情况返回候选列表供用户选择。
- 模型不得生成、猜测或从文本中接受未经工具验证的 `caseId`。
- 多个候选无法唯一解析时必须返回 typed `case_selection_required`，不能随意选择。
- 没有申请时提示创建申请，不调用 application context/proposal 工具。
- 已绑定 conversation 不允许被 active-page hint 或模型静默换绑；处理另一申请需要新建
  conversation。
- 未绑定 conversation 在用户选择 case 后由 BFF bind-once。
- route decision 必须记录 handler/workflow id，但不能记录用户正文或内部推理。

### FR-1A 查看与修改执行顺序

- `inspect` 固定执行：
  `case_search -> context_read -> optional policy_search -> answer`。
- `inspect` 采用 bounded ReAct：模型先判断所需观察范围，工具读取真实申请投影，模型再
  基于观察结果生成针对用户当前问题的回答；不得在读取后统一返回固定的进度模板。
- 只有明确询问步骤、完成数量或完成比例时才使用 `progress` 投影。询问申请是否完整、
  是否存在问题、是否就绪或需要哪些改进时，必须使用 `summary`，综合字段、步骤和材料。
- final answer 只能陈述 snapshot 可支持的事实。没有外部政策证据时不得把表单完整性检查
  表述为法律资格判断、获批保证或 GOV.UK 合规结论。
- `inspect` 的 final response 必须满足 `applicationProposalDraft = null`。
- `propose_change` 固定执行：
  `case_search -> context_read -> optional clarify/policy_search -> change_propose -> answer`。
- `application_change_propose` 只能在同一 run 内已经成功读取同一个 `caseRef` 和
  `applicationRevision` 后执行。
- `application_context_read` 必须使用 BFF 为本次 run 构造的 authoritative snapshot；
  snapshot 表示 read receipt 创建时的数据，不宣称整个模型运行期间绝对最新，也不得复用
  浏览器缓存或旧 conversation 中的表单值。
- proposal 的 `baseApplicationRevision` 和每个目标字段的 `currentValue` 必须来自该次
  read result，不能由模型提供或修改。
- BFF 持久化 proposal 时为每个 change 注入 `baseFieldRevision`；模型不能看到或提供该值。
- read receipt 必须有 run binding、创建时间和短时有效期。过期 receipt 不得生成 proposal。
- 修改请求缺少目标、新值或必要事实时必须 clarify，不能生成空泛 proposal。
- 用户说“修改/更新”仍然只创建 pending proposal；正式 mutation 继续由用户点击 apply 触发。

### FR-2 检索和读取申请

- `application_case_search` 是 read-only、idempotent、runtime-scoped。
- 搜索结果只返回 bounded portfolio summary：
  `caseRef`、title、route、stage、status、updatedAt。
- `caseRef` 是工具返回的不透明引用；模型不能依赖其格式。
- `application_context_read` 只接受本次 run 的 case search 已实际返回/选择的 caseRef；
  即使 runtime bundle 中存在其他 snapshot，也不能绕过 search 直接读取。
- case search 只能在 application intent 已成立后调用，普通政策问答不能枚举申请。

- `application_context_read` 是 read-only、idempotent、runtime-scoped。
- 上下文按 `summary | fields | progress | materials` 分区并有数量/字符预算。
- Agent tool result 返回不透明 `caseRef`、`applicationRevision`、`applicationVersion`、
  route、template
  id/version 和所请求的安全投影。
- Agent 不得假设所有申请具有固定字段。read result 必须来自该 case 实际绑定的
  `templateId + templateVersion`。
- `fields` 投影把 schema descriptor 与 submission value 明确分层，包括 field id、
  section、label、data type、required/visible state、allowed options，以及该 field id
  在 form data JSON 中的当前 value。
- `progress` 和 `materials` 同样从该 template/workflow 的实际 step/material ids 读取。
- 通用 contract 只统一 envelope；Student、Skilled Worker、Family、Visitor 等 route
  的实际字段、步骤、材料和条件规则保持动态。
- Frontend renderer、BFF validator/reducer 和 Agent context projection 必须以同一个
  versioned schema asset 为依据，禁止维护三套字段定义。
- schema 是不可变的表单定义；application form data 是提交和保存的可变 JSON。
- proposal 的 `fieldId` 必须等于前端 schema 使用的 field id。
- apply 成功后只更新前端提交的同一份 form data JSON，不创建单独的 Agent 表单副本。
- schema 条件变化（例如一个字段影响其他字段的 visible/required 状态）必须使用与前端
  相同的 condition semantics 重新计算。
- Python 不直接连接 BFF 的产品数据库。
- BFF 使用当前 user context 完成 portfolio/case ownership 校验，并提供 request-scoped
  portfolio index、当前 application hint 和按 caseRef 索引的 bounded snapshots。
- snapshots 只放在工具运行时上下文，不直接拼入模型 prompt；数量、字段数和总字符数都
  必须受限。超出 portfolio 上限时返回分页/选择状态，不能静默截断后宣称没有其他申请。

### FR-3 提案

- Agent 可以返回零个或一个 proposal draft。
- 每项 change 只针对 form submission value，不使用自由 JSON Patch：
  - `fieldId`: schema 中稳定存在的 field id
  - `currentValue`
  - `proposedValue`: Round 1 为 `string | null`；`null` 表示清空
  - `reason`
  - `severity`: `normal | requires_confirmation | conflict`
  - 可选 GOV.UK citation reference
- Round 1 Agent 不得修改 label、component、data type、required、options、conditions、
  section、step、material、template id/version 或 workflow structure。
- progress/materials 可以读取和解释，但它们的修改不属于 v1 form-value proposal。
- BFF 必须重新校验 field id、value 类型、枚举、长度、模板条件、base revision 和目标
  字段当前值。
- BFF 必须使用 proposal 绑定的准确 template id/version 校验，不能使用“最新模板”
  静默解释旧申请。
- field id 必须来自该次 read snapshot；目标在其他 route 存在也不能跨模板使用。
- 遇到未知、缺失或不受支持的 template/version 时允许只读展示，但禁止生成或 apply
  proposal，并返回稳定的 `application_template_unsupported`。
- 模型不能设置 proposal 为 accepted，也不能伪造 user decision。

### FR-4 持久化与状态机

服务端 proposal 状态：

`pending_review -> partially_reviewed -> ready_to_apply -> accepted`

终止或旁路状态：

`rejected | conflicted | stale | expired`

- proposal 与 `userId`、`caseId`、conversation/message/run、base application
  revision 以及各目标字段的 base value/base field revision 绑定。
- Python draft 只引用 `caseRef`；BFF 根据本次 run 的受信任映射注入持久化 `caseId`，
  模型不能提交数据库 case id。
- 同一个 proposal 不允许出现重复 `fieldId` change。
- decisions 单独持久化，刷新或换设备后可恢复。
- accepted/rejected/conflicted/stale proposal 不可再次编辑。
- 状态转换由 BFF 执行并校验。
- `applying` 是前端 request 状态，不作为长期 proposal 状态。
- transient `apply_failed` 是 action receipt；proposal 保持 `ready_to_apply` 以便重试。
- 如果所有 change 都被拒绝，proposal 直接进入 rejected，不增加 application revision，
  也不产生新 application version。

### FR-5 用户确认与应用

- 逐项 decision 支持 `accept | reject | edited`。
- `edited` 值必须重新执行同一字段校验。
- apply 是独立的 BFF HTTP command，并使用当前 user context；不能通过聊天文本或
  tool confirmation 触发。
- apply 时必须再次读取并锁定最新 authoritative Form Data，不能直接写入 Agent 当时读取
  的旧 snapshot。
- apply 必须在数据库事务中：
  1. 锁定/检查 proposal 和 case owner；
  2. 检查 proposal 仍可应用；
  3. 读取最新 application revision 和 Form Data；
  4. 如果 revision 已变化，逐项比较 proposal 保存的 `baseFieldRevision` 与最新字段
     revision；legacy 数据没有 field revision 时才回退到严格 raw-value 比较；
  5. 目标字段 revision 未变化时重新执行 schema 校验后允许继续；目标字段已变化时返回
     `409 proposal_conflict`，不得覆盖用户的新值；
  6. 对已接受变更执行 allowlisted reducer；
  7. application revision 只增加一次，并创建一份新的不可变 application version；
  8. proposal 标记 accepted；
  9. 保存 idempotency result；
  10. 追加 structured conversation action receipt；
  11. 在同一事务写 durable audit/outbox row；事务提交后再异步发送外部日志或 metrics。
- 仅有无关字段发生变化时不得让整份 proposal 失效；目标字段冲突才返回
  `409 proposal_conflict`。模板版本已失配或 proposal 无法再验证时返回
  `409 proposal_stale`。两种情况都不得发生部分写入。
- apply 接受 idempotency key；网络重试只能得到同一结果。
- 外部日志、metrics 或 tracing 失败不能制造“表单已修改但 apply 返回失败”的假失败；
  事务内只写 durable metadata/outbox，外部副作用在 commit 后执行。
- BFF 在持久化 Python proposal draft 时也要重新读取当前 case：目标字段已经变化或 read
  receipt 已过期时，不展示貌似最新的 proposal，而是返回可重试的
  `proposal_generation_conflict`。

### FR-6 Chat contract

- Python final response 输出 typed `applicationProposalDraft?`，不混入 `extractedFacts`。
- BFF 先持久化并返回 `applicationProposal` summary/reference。
- SSE final 事件和非流式响应使用同一 contract。
- BFF 不再把 assistant inferred facts 自动合并进正式 `knownFacts`。
- conversation memory 必须区分 `case-confirmed`、`user-stated` 和
  `assistant-proposed`，只有前两者可以按既有规则进入可信申请上下文。

### FR-7 前端

- UI 显示当前值、建议值、原因、影响和引用。
- 默认所有 change 为 pending，不预选接受。
- 有未决定 change 时禁用 apply。
- apply 期间防重复提交；成功后以服务端返回的 workflow 替换本地状态。
- `409` 时显示陈旧状态，不在客户端强行合并。
- proposal 不再由 `agentState.extractedFacts` 在 Zustand 中临时推导。
- 交互内容必须清楚区分：
  - `proposal_ready`：已准备修改建议，尚未修改正式表单；
  - `applying`：正在提交，不能宣称已经修改；
  - `changes_applied`：BFF 事务成功，正式 Form Data 已更新；
  - `proposal_rejected`：用户已放弃建议；
  - `proposal_stale`：模板或提案基础已不可安全使用，未应用；
  - `proposal_conflict`：目标字段已被修改，未覆盖；
  - `apply_failed`：应用失败，正式表单未变化。
- apply 成功后，原 proposal 卡状态必须更新，并在 conversation 中追加持久化的
  application action receipt，例如“已更新 Student visa application 的 2 个字段”。
- “已修改”文案必须来自 BFF transaction result，不能由模型生成或由前端乐观假设。
- 刷新页面、切换申请或恢复 conversation 后，action receipt 和 proposal 最终状态必须保留。

### FR-7A Application action receipt

- BFF 定义 typed `ApplicationActionReceipt`：

```typescript
type ApplicationActionReceipt = {
  type:
    | 'proposal_ready'
    | 'changes_applied'
    | 'proposal_rejected'
    | 'proposal_stale'
    | 'proposal_conflict'
    | 'apply_failed'
  proposalId: string
  caseId: string
  applicationTitle: string
  affectedFieldCount: number
  affectedFieldIds: string[]
  applicationRevision?: number
  applicationVersion?: number
  occurredAt: string
}
```

- receipt 由 BFF 生成并持久化为 structured conversation content；模型不能提供其
  `type`、版本、数量或成功状态。
- conversation receipt 默认只保存 field ids/labels、数量、版本和引用，不重复保存敏感
  value。需要显示修改前后值时，Frontend 通过 owner-scoped proposal API 获取。
- proposal/change 的保留期不得短于引用它的 conversation receipt；超过详细数据保留期后，
  transcript 降级显示字段 label、数量和版本摘要，不再承诺展示旧值/新值。
- apply API 必须同时返回 authoritative Form Data、application revision、application
  version 和 receipt。
- 事务失败时不得产生 `changes_applied` receipt。

### FR-7B Chat transcript presentation

- Application 操作必须完整呈现在用户发起问题的 Chat 界面，不要求用户跳转到其他页面
  才能理解执行结果。
- transcript 顺序固定为：
  1. user question；
  2. Agent tool activity（只显示公开别名和状态）；
  3. assistant answer + pending proposal review；
  4. user accept/reject/edit interaction；
  5. BFF-generated system response。
- 成功 system response 必须显示：
  - `Changes applied`；
  - application title；
  - 每个已应用字段的 schema label；
  - previous value -> applied value；
  - applied field count；
  - new application version/revision/time。
- 修改前后值来自已持久化 proposal/change rows，不由模型重新总结。
- System response 使用 structured renderer，不把服务端返回内容当作任意 Markdown/HTML。
- rejected/conflict/stale/failed 分别显示明确 system response，并说明没有修改正式表单。
- tool activity 在运行中可展开显示；完成后可以折叠，但 system response 和最终状态必须始终
  在 conversation restore 后可见。

### FR-8 工具公开名称

- Public Agent Event 必须同时区分：
  - `name`：稳定的机器标识，用于聚合、测试、trace 和兼容；
  - `displayName`：面向用户的安全别名；
  - `label`：随 started/completed/failed 变化的状态文案。
- `displayName` 和 `label` 必须来自服务端受信任 registry，不接受模型输出。
- 前端不得直接渲染 Python 函数名、模块路径、tool arguments 或内部 tool id。
- 前端按 `name` 聚合重复调用，但用 `displayName` 展示。
- 未识别工具必须显示统一回退名称，例如 `Assistant tool`，不能回退显示原始函数名。
- UI 使用普通文本而不是 `<code>` 样式，并保留 `aria-label` 和状态文本。
- v1 英文别名：

| `name` | `displayName` |
| --- | --- |
| `knowledge_base_search` | `GOV.UK guidance search` |
| `application_case_search` | `Application finder` |
| `application_context_read` | `Application review` |
| `application_change_propose` | `Suggested changes` |

- 状态文案示例：
  - started：`Reviewing your application`
  - completed：`Your application was reviewed`
  - failed：`Your application could not be reviewed`

## 4. 非功能需求

- 所有 proposal API 都必须使用现有 user context 和 case ownership 检查；真实 token
  verification 延至 Round 2。
- application context 和 proposal payload 必须有 schema、数量和字符预算。
- proposal/current value、Form Data 和 application snapshots 属于个人数据，不得进入普通
  application logs、metrics、trace attributes 或模型调试事件。
- 审计只保存 id、状态、数量、版本和时间，不保存完整问题、回答、材料内容或 CoT。
- metrics 至少覆盖 proposal created/accepted/rejected/conflict/stale/failed 和 apply latency。
- Round 1 覆盖错误 case/proposal 归属；完整跨租户负向测试在 Round 2 完成。
- 工具错误不能被静默吞掉，用户应得到可恢复的错误状态。

## 5. 验收场景

1. 用户问通用费用问题，只发生 knowledge search，不检索申请列表。
2. 用户只有一个申请并问“我还缺什么”，Agent 自动解析该申请，无需用户提供 id。
3. “查看我的材料进度”只读申请并回答，不产生 proposal。
4. 用户有多个申请并问“帮我更新申请”，系统返回申请选择卡，不擅自选择。
5. 用户说“更新我的学生签证申请”，只有一个 route 匹配时自动选择。
6. 用户在 Case A 中说“把我的国籍改成法国”，系统先读取当前国籍和 application revision，
   再显示 proposal；Case A 尚未变化。
7. 未发生 context read 的 propose tool call 被 Harness 拒绝。
8. 用户拒绝该项，刷新后仍是 rejected，Case A 不变。
9. 用户编辑建议值后接受，点击 apply，revision 只增加一次且只创建一个 application
   version。
10. proposal 创建后用户修改了无关字段，目标字段未变；apply 重新校验后仍可成功。
11. proposal 创建后用户修改了 proposal 的目标字段；apply 返回 conflict，用户新值不丢失。
12. 使用错误 case/proposal 归属时拒绝操作；完整跨用户验证延至 Round 2。
13. 重复发送同一 idempotency key，不产生第二个 application version。
14. 高频自动保存可以增加 revision，但不会生成大量完整历史快照。
15. Tool timeline 显示 `Application review`，而不是 `application_context_read`。
16. 未知工具不会把原始内部名称暴露给前端用户。
17. Student 和 Skilled Worker 申请读取到各自不同的字段/材料集合。
18. Agent 不能把 Student 的 `cas_number` change 应用到 Skilled Worker 申请。
19. 旧 template version 按原版本验证；未知版本安全降级为只读。
20. Agent 尝试修改 required/options/step/material 时被 schema validator 拒绝。
21. apply 后只有 form data JSON 的目标 field value 和服务端 metadata 发生变化。
22. apply 成功后聊天中显示持久化“已修改”回执，刷新后仍存在。
23. stale/conflict/failed apply 显示“未修改”，且不会出现成功回执。
24. Chat transcript 按 user -> tools -> assistant proposal -> system result 顺序展示。
25. 成功 system result 能逐项显示 field label、旧值和新值。

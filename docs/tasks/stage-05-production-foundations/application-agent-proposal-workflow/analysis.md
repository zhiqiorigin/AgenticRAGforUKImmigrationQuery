# Current-State Analysis

## 结论

仓库已经具备约一半的产品外形，但缺少决定生产安全性的服务端闭环：

- Python 有 application read tool 的接口骨架，但生产 catalog 未注册、没有 provider，
  也没有 application handler/workflow。
- 当前 Agent 没有 application portfolio/case discovery tool，因此不能在缺少 `caseId`
  时自行解析目标申请。
- Agent Harness 已有 allowlist、runtime scope、user confirmation 等授权原语，但当前
  chat API 没有可靠的跨请求 approval/resume 协议。
- 前端已有 proposal review UI 和 base version 检查，但 proposal 由客户端从
  `extractedFacts` 推导，决定与应用都只是本地 Zustand mutation。
- BFF 已持久化完整 workflow 和 version snapshot，但接受整份 workflow JSONB 更新，
  没有 proposal 实体、状态机、原子 compare-and-swap apply。
- BFF 当前会在 Agent 回答完成后直接把 `extractedFacts` 合并进 case `knownFacts`。
  这违反“用户接受后才成为正式内容”的新要求。

因此不能只新增一个“修改表格”工具。直接 mutation tool 会绕开 owner check、版本控制、
用户可见 diff 和审计，并放大 prompt injection 或模型误判的影响。

## 1. Python Agent Core

### 已有能力

- `AgentRoute` 已区分 basic QA、workflow、clarify 和 refuse。
- `RouteDecision` 已支持 `handlerId` 和 `workflowId`。
- `WorkflowHandlerRegistry` 已存在，测试覆盖自定义 workflow rule。
- Tool Catalog 能声明 handler allowlist、授权模式、副作用和幂等性。
- Harness 能检查 `tool:<name>` runtime scope 和 `USER_CONFIRMATION`。
- `application_context_read` 已定义 snapshot/provider protocol，并声明为
  runtime-scoped read-only tool。

### 缺口

- `AgentCoreService` 生产 catalog 只注册 `knowledge_base_search`。
- `RouteAgent` 生产配置没有 application rules；workflow registry 为空。
- application provider 没有 concrete implementation。
- 没有 typed proposal tool/output。
- `AgentRunRequest` 虽然带 user/case id，但 runtime scopes 默认为空。
- `authorization_required` 只是 run 内部状态，没有前后端可恢复的授权命令。
- chat response schema 没有 application proposal。

### 判断

Harness 的 `USER_CONFIRMATION` 适合“暂停某个 Agent run 后批准工具调用”，不适合作为
正式申请写入的唯一保护。申请 apply 是独立业务命令，Round 1 由 BFF 在新请求中重新检查
当前 user context、重新读取版本并执行事务；真实 token verification 在 Round 2 接入。

## 2. BFF

### 已有能力

- chat request 会把当前 BFF user context 和 owner-checked case id 传给 Python。
- `visa_cases` 已保存 workflow JSONB 和 `workflowVersion`。
- repository 已保存不可变 workflow version snapshot。
- cases/conversations/materials 已有 user ownership 边界。

### 缺口与风险

- `CasesService.update` 接受客户端整份 workflow，并相信其中的 `version`。
- 保存和 version 检查之间没有 compare-and-swap，两个客户端可能覆盖彼此。
- 同一个 `workflowVersion` 同时承担并发 revision 和历史 checkpoint 两种职责。高频
  autosave 因而可能持续生成完整 JSONB snapshot，并让 proposal 因无关字段编辑频繁
  stale。
- proposal 目前嵌在 workflow JSONB 中，没有独立 owner/status/version 约束。
- 没有 proposal controller、repository、entity、migration 或审计事件。
- `ChatService.syncCaseFromResponse` 调用 `mergeAgentState`，把 assistant extracted facts
  直接写入 `knownFacts`；这会在用户未接受 proposal 时改变正式 case。
- BFF response DTO 没有 proposal reference。

### 数据所有权判断

产品申请数据归 BFF 管理；Python 不应直接连接 `visa_cases`。第一版推荐由 BFF 在已完成
当前 user context 检查后，把 bounded portfolio index、当前 application hint 和裁剪过的
snapshot 放入 Python request。Python 注册 request-scoped provider：

- `application_case_search` 从 portfolio index 解析目标申请；
- `application_context_read` 只读取工具已经解析出的 case snapshot。

这避免 BFF -> Python -> BFF 的循环调用，也不扩大 Python 的数据库权限。若以后上下文过大，
再设计带 service authentication 的内部分页读取 API。

前端可以把当前打开的 application id 作为不可见 hint 自动传递，但它只是 resolution
优先级的一部分，不要求用户知道或输入 id，也不允许模型直接信任未经 provider 校验的 hint。

## 3. Frontend

### 已有能力

- `WorkflowProposalReview` 已有逐项 accept/reject/edit 交互。
- proposal 类型已覆盖 field、step、material、severity、reason 和 citations。
- `applyProposal` 检查 `baseWorkflowVersion`，能标记 stale。
- Chat message 已能关联并显示由某条 assistant message 产生的 proposal。

### 缺口与风险

- `useChatStore` 对每个 final response 都调用 `proposeAssistantFacts`。
- `proposeAssistantFacts` 只把 extracted facts 映射成字段 update，无法表达步骤和材料。
- proposal id、当前值、状态和 decision 都由客户端产生。
- decision、reject 和 apply 通过 500ms autosave 把整份 workflow 回写 BFF。
- apply 的版本检查只发生在当前浏览器内；刷新、多标签页或多设备可绕过。
- 成功应用后没有以服务端 authoritative workflow 回填。

### 可复用部分

UI 的 compare/review 结构可以保留，但 store action 应改成调用 proposal API，展示的数据和
最终 workflow 都以 BFF 返回为准。

## 4. “表格”数据模型判断

当前申请不是二维 spreadsheet，而是 schema-driven `CaseWorkflow`：

- `fields`：申请事实；
- `steps`：流程进度；
- `materials`：材料状态和备注；
- v2 template：字段类型、校验、条件可见性、必填条件和 GOV.UK source ids。

当前 `WorkflowField` 把 label/type/required 等定义和 value 混在同一个对象中。面向 Agent
写入时应进一步正规化为：

```text
immutable form schema + mutable form submission data
```

所以工具不能接受任意单元格坐标或 JSON path。它只接受 schema 中稳定的 `fieldId` 和
新的 JSON value，由 BFF 依据准确 v2 template 做类型、枚举、条件和长度校验。Round 1
不开放 schema、step 或 material 修改。

当前 `templates.ts` 已为 Student、Skilled Worker、Family 和 Visitor 构造不同 workflow，
并写入 `templateId/templateVersion`；`workflow-schema.ts` 提供 v2 schema parser。
但模板和 parser 的权威实现目前主要在 Frontend，BFF 只把 workflow 当作 JSONB 保存，
尚不能独立证明一个 change 对指定 template/version 合法。

Round 1 因此需要建立服务端 template registry/validator。固定的是通用 envelope：

```text
case + route + template reference + schema projection + submission data
```

不固定的是每种 route 下的 field ids、条件、allowed values 和提交数据。Agent 读取的是
具体 case 的 resolved template projection 与对应 form data，而不是一张预设的通用签证表。

## 5. 威胁与失败模式

| 风险 | 当前暴露 | 设计控制 |
| --- | --- | --- |
| 模型未经确认写正式申请 | extracted facts 自动 merge | proposal 与 apply 完全分离 |
| 越权读取其他用户 case | Python 只收到 id，provider 未定义 | BFF owner check 后传 bounded snapshot |
| prompt injection 请求任意字段 | 自由 facts map | target allowlist + schema validation |
| 并发覆盖 | 整份 JSONB autosave | application revision + transaction/CAS |
| 重试产生重复版本 | 无 apply command | idempotency key + unique result |
| 陈旧当前值误导用户 | 客户端本地 compare | 服务端保存 base revision/target base values |
| 高频保存制造大量快照 | revision 与 history version 混用 | revision 高频递增，version 只在业务 checkpoint 创建 |
| 无关字段让 proposal 失效 | 全局 version 严格相等 | revision 变化后逐项检查 proposal 目标字段 |
| proposal 假装已接受 | 客户端可改 status | BFF 状态机，模型不能提交 decision |
| 审计泄露敏感内容 | 尚未定义 | 只记录 metadata，不记录正文 |

## 6. 推荐边界

```text
Current user context
    |
    v
Frontend review UI
    | chat(caseId)                     | explicit apply(proposalId)
    v                                  v
BFF owner check -> bounded snapshot    BFF transaction + version check
    |                                  |
    v                                  v
Python application_assistant           visa_cases + workflow_versions
    | case-search/read/policy-search/propose
    v
typed proposal draft -> BFF validate/persist -> Frontend diff
```

最重要的边界是：Python 负责推理和建议，BFF 负责产品数据、授权、状态机与 mutation，
Frontend 负责把差异和明确选择呈现给用户。

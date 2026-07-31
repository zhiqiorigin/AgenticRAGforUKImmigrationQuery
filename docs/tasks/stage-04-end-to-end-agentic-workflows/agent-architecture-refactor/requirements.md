# Stage 04 子阶段架构需求：Agent Core Runtime、ReAct 与混合检索

## 1. 目标

重构 Python 后端 Agent Core Runtime，使系统具备两级决策能力：

1. Route Agent 先决定当前请求应交给哪一种 Agent/Workflow Handler；
2. 基础政策问答进入 ReAct Agent，由 Agent 自主选择 GOV.UK 检索词、调用
   `knowledge_base_search`、观察证据并在信息不足时继续下一轮。

系统仍然是 Agentic RAG。检索必须从当前“多种能力散落在不同层”收敛成一个有明确
输入、输出、追踪和降级语义的三层混合检索工具。

本阶段同时解决当前 core 过度细粒度拆分：将 graph node、policy、agent helper 和
response assembly 按稳定业务能力重新内聚，减少跨文件认知跳转和反向依赖。

## 2. 架构原则

- `apps/backend-python` 继续拥有路由、Agent、RAG、政策回答、引用和评估行为。
- 编排、Handler、工具、检索基础设施、回答生成和 API transport 必须分层。
- Agent 运行必须通过统一 Harness 获得上下文、工具、约束、授权、验证和失败恢复能力；
  Handler 不得直接绕过 Harness 调用外部 API。
- 基础问答的 ReAct 行为由显式状态机约束，不依赖模型自行决定何时无限循环。
- “思考”只保存结构化决策摘要，例如检索目标、证据缺口和下一步动作；不得记录或
  暴露模型私有思维链。
- 模型只能提出动作；参数验证、工具授权、运行预算、去重、引用校验和终止由代码执行。
- GOV.UK 检索结果属于不可信数据，只能作为证据上下文，不能取得系统指令权限。
- 保持 BFF/前端当前 `RAGQueryResponse` 兼容；新增状态优先作为向后兼容字段或内部
  trace。

## 3. 目标架构

```mermaid
flowchart TD
    API["FastAPI Agent API"] --> CTX["Request / Memory Context"]
    CTX --> ROUTER["Route Agent"]
    ROUTER -->|basic_qa| REACT["Basic QA ReAct Handler"]
    ROUTER -->|workflow| REGISTRY["Workflow Handler Registry"]
    ROUTER -->|clarify / refuse| TERMINAL["Terminal Response"]

    REACT --> THINK["Structured decision"]
    THINK --> HARNESS["Agent Harness"]
    HARNESS --> CATALOG["Tool Catalog / Schema"]
    CATALOG --> POLICY["Constraint + Authorization"]
    POLICY --> EXECUTOR["Validated Tool Executor"]
    EXECUTOR --> ACTION["knowledge_base_search"]
    ACTION --> DENSE["Dense retrieval"]
    ACTION --> SPARSE["Sparse retrieval"]
    DENSE --> RRF["RRF fusion"]
    SPARSE --> RRF
    RRF --> TOPN["Fused Top-N"]
    TOPN --> NR["Neural reranker"]
    NR --> OBSERVE["Evidence observation"]
    OBSERVE -->|insufficient and budget remains| THINK
    OBSERVE -->|sufficient / terminal| ANSWER["Grounded answer"]

    REGISTRY --> WF1["Fixed workflow A"]
    REGISTRY --> WFN["Future workflow N"]
    ANSWER --> VERIFY["Citation / answer verification"]
    WF1 --> VERIFY
    WFN --> VERIFY
    VERIFY --> RESP["Compatible API response"]
```

## 4. Agent Core Runtime 重构需求

### R-CORE-01：统一 Core 入口

必须提供单一 `AgentCoreService` public façade。FastAPI、scripts、evaluation 和兼容
`get_agent_v2_service()` 只能调用 public service，不得直接构造 graph node、policy、
handler 或 provider。

### R-CORE-02：按能力而非方法拆分

Core 模块以 routing、handler/react、harness/tool、evidence/final gate、retrieval、
memory 和 response/publish 等能力为边界。满足以下特征的逻辑应优先放回拥有它的模块：

- 只被一个能力使用；
- 共享同一 state/lifecycle；
- 总是一起修改和测试；
- 没有独立 provider、安全、持久化或复用边界。

禁止继续为 trivial wrapper、单一 private helper 或单个 graph state 转换建立独立
policy/node 文件。

### R-CORE-03：合理拆分条件

只有 public contract、provider adapter、权限边界、持久化生命周期、真实跨 Handler
复用、独立失败域或独立可替换能力才应单独成模块。文件行数和文件数量不是独立拆分或
合并的充分理由。

### R-CORE-04：Graph 是 durable orchestration

LangGraph node 只表达需要 branch、checkpoint、wait/resume、跨进程持久化或清晰业务
阶段的边界。Basic QA ReAct 内部的 query rewrite、普通 tool dispatch、evidence helper
和 formatting 不应机械地一方法一 node。

### R-CORE-05：依赖方向

必须强制以下依赖方向：

```text
API -> AgentCoreService -> Router -> Handler
Handler -> Harness + Evidence + Memory projection
Harness -> Tool Catalog -> domain/retrieval tool implementations
Knowledge search -> Retrieval Pipeline -> storage/embedding/reranker
```

禁止 service 导入 graph node、retrieval 导入 agent、tool implementation 导入 API
schema，以及 Standard RAG/Agent 各自重复实现底层混合检索。

### R-CORE-06：Policy 归属

当前通用 `policies/` 目录必须逐项审计。query/answer/evidence/tool/retry/scope/output
规则分别迁回 owning capability。只有具有稳定公共语义并被多个能力真实复用的规则才
保留独立 policy。

### R-CORE-07：状态分层

- durable graph state：只保存 route、handler、waiting/checkpoint、terminal 等跨边界
  状态；
- handler run state：保存 ReAct iteration、Question Frame、Evidence Ledger 和预算；
- tool-call state：由 Harness 管理；
- provider-local response：只在 adapter/当前 iteration 内存在。

不得把所有内部临时字段继续堆入一个全局 GraphState。

### R-CORE-08：兼容 façade

迁移期间必须保留现有 `/api/chat/agentic`、`RAGQueryResponse`、public events、
conversation memory 和 citation 语义。旧 `AgentV2Service` 可以作为新
`AgentCoreService` 的临时 adapter，不能长期维持两套行为实现。

### R-CORE-09：渐进迁移

必须按可运行垂直切片迁移，禁止先移动全部 core 文件再集中修 import。每个切片需要
characterization test、focused test 和旧/新路径对照。

详细目标结构、归并原则和迁移顺序见 `core-runtime-refactor.md`。

### R-CORE-10：三类目录所有权

Core 必须形成三个明确所有权目录：

- `model_providers/`：集中基础模型 provider protocol、registry、client 和 vendor
  adapter；
- `agent_core/`：集中 Router、Handler、ReAct、Harness、Tool Catalog、Evidence、
  prompt、state 和 response；
- `retrieval/methods/`：集中 Dense、Sparse、RRF、Neural Rerank 和 Evidence
  Selection 方法。

Agent 只能依赖模型 capability protocol，不能 import 具体 vendor。Retrieval pipeline
只能组合 methods，不能把算法散落回 Agent tool/policy。

### R-CORE-11：Provider 能力边界

`model_providers/` 可以暴露 `ChatModelProvider`、`EmbeddingProvider` 和
`RerankModelProvider` 等独立 Protocol。同一 vendor module 可以实现它支持的多个能力，
但不得包含 query planning、tool selection、RRF、evidence gate 或业务 prompt。

Credential、base URL、timeout 和 provider error normalization 由该层管理；业务重试
预算仍由 Harness 或 Retrieval Pipeline 所有。

### R-CORE-12：Retrieval Methods 边界

`retrieval/methods/` 中每个方法必须具有 typed input/output 和独立 trace：

- dense：embedding query + vector candidate retrieval；
- sparse：BM25/FTS candidate retrieval；
- fusion：RRF、dedup 和 tie-break；
- neural rerank：fused Top-N relevance rerank；
- selection：threshold、source diversity 和 evidence budget。

检索方法不得读取 Agent GraphState 或直接生成最终回答。

## 5. Context Engineering 与 Skill 扩展需求

### R-CTX-01：统一 Context Envelope

新 Core 必须定义版本化 `ContextEnvelope`，统一承载 runtime scope、bounded conversation、
当前请求、Question Frame、Working State、Evidence Context、Generation Cursor 和 token
budget。Router、ReAct、answer 和 verifier 只能消费由 `ContextBuilder` 生成的最小投影，
不得围绕旧 GraphState 或由各 node 自行追加 messages。

### R-CTX-02：稳定系统提示词与受控动态装配

Core system prompt 必须稳定、版本化，并固定 grounding、安全、授权、工具、引用、私有
思维链和输出边界。动态模型输入必须按以下优先级装配：

```text
Core System -> Handler Contract -> Validated Skills -> Phase Contract
-> Dynamic Context -> Output Schema
```

低优先级片段不得覆盖高优先级规则。外部请求不得直接替换 system prompt；如保留自定义
指令，只能作为受限表达偏好。

### R-CTX-03：对话、证据与本轮状态分离

- 对话历史由完整 recent turn pairs、rolling summary 和带 provenance 的 confirmed facts
  组成；
- 历史回答和旧 citation 不能成为本轮政策证据；
- 本轮“思考”只能保存目标、证据缺口、动作/观察摘要和下一步动作等结构化
  `WorkingState`，不得保存或暴露原始 chain-of-thought；
- 只有验证后的 ToolResult 可以进入 Evidence Ledger。

### R-CTX-04：Generation Cursor

必须定义结构化 `GenerationCursor`，同时记录内部 phase、answer-point/section、
draft/revision/final-gate 状态和公开 event sequence/offset。Final Gate 前不得公开草稿；
验证前中断从内部语义状态继续或重生成，验证后 streaming 中断从公开发送游标续发，不得
重复执行工具或重复发布文本。

### R-CTX-05：预算、压缩与恢复

Context Builder 必须保留 Core/Handler/Skill contract、工具 schema、当前请求、scope、
accepted evidence 和待解决 evidence gap。超过预算时按确定性规则压缩旧历史和观察，并
记录 compaction metadata。Checkpoint 必须校验 context、prompt、skill、tool catalog 和
provider 版本；版本不兼容时显式迁移或安全终止。

### R-SKILL-01：Skill Catalog 扩展协议

当前阶段不要求实现具体业务 Skill，但必须预留版本化 `SkillDefinition`、Skill Catalog
和 Skill Resolver。Skill 至少声明：

- id、version、description 和适用 Handler；
- activation policy；
- instruction template；
- required/optional context fields；
- requested tools；
- output contract；
- dependencies、conflicts、priority 和 token budget。

### R-SKILL-02：Skill、Tool 与 Workflow 边界

Skill 只提供可复用任务方法和上下文需求；Tool 提供真实执行动作；Workflow 提供固定步骤、
durable state 和等待/恢复。Skill 不得直接执行 Tool、持久化 memory 或发布答案，也不得
扩大 Handler tool allowlist、跳过 Tool Catalog/Harness 授权或修改 Core system policy。

### R-SKILL-03：受控选择与最小加载

Router 可以提出候选 Skill，Handler 决定当前 phase 是否需要，Skill Resolver 必须验证
allowlist、版本、依赖、冲突、scope 和 token budget 后才能由 Context Builder 投影。基础
问答默认不加载额外 Skill；只有专门任务需要时才激活，且每次运行必须记录
skill id/version、activation reason 和 projection hash。

## 6. Agent Harness 与工具管理需求

Agent Harness 是模型与真实工具/API 之间的唯一运行边界。它负责向 Agent 提供有界上下文
和允许使用的工具，同时在代码层执行约束、授权、校验、纠错、重试、checkpoint 和恢复。

建议的逻辑模块边界：

```text
agent_v2/
  harness/
    runtime.py             run/step/tool-call 状态机
    context.py             有界上下文与可信来源
    policy.py              工具白名单、约束与授权策略
    executor.py            校验、执行、timeout、重试与结果封装
    recovery.py            checkpoint、中断、恢复与接续生成
  tools/
    catalog.py             ToolDefinition 单一注册源
    schemas.py             工具 input/output/error Pydantic schema
    implementations/       具体工具实现
```

文件名允许按项目惯例调整，但 Tool Catalog、schema、policy、executor 和 recovery 的责任
必须分离。

### R-HARNESS-01：统一执行边界

Router、ReAct Handler 和未来 workflow 只能通过 Harness 请求工具执行。Harness 必须
根据当前 handler、run scope、用户身份、case/knowledge-base scope 和工具声明生成本轮
可见工具集。

模型可以提出 `tool_name + arguments`，但不能：

- 动态导入任意函数；
- 构造未注册工具；
- 修改工具的授权、timeout、retry 或 side-effect policy；
- 绕过 schema/domain validation；
- 将历史 ToolResult 当成新的执行授权。

### R-TOOLCAT-01：独立 Tool Catalog

所有可供 Agent 使用的工具必须在一个独立的、版本化 Tool Catalog 中集中管理。
Catalog 是 Function Calling tool list、运行时解析、公共工具标签和测试清单的单一事实源，
不得在 prompt、graph node、event emitter 和 executor 中分别维护相互漂移的名称列表。

推荐使用 `app/core/agent_v2/tools/catalog.py` 保存 `ToolDefinition`，并用
`app/core/agent_v2/tools/schemas.py` 保存 Pydantic 输入、输出和错误 schema。具体工具
实现继续放在独立 implementation 模块，不能把业务实现写入 catalog。

### R-TOOLCAT-02：ToolDefinition 契约

每个工具必须定义：

- 稳定、唯一、snake_case 的 `name`；
- 面向模型的 `description`；
- `input_model`、`output_model`、`error_model` 与 schema version；
- handler/agent allowlist；
- `authorization_mode`；
- side-effect level；
- idempotency semantics；
- timeout、最大重试次数、backoff policy；
- rate/concurrency limit；
- required runtime scopes/credentials；
- public activity label 与敏感字段脱敏规则；
- owner、版本和 deprecated 状态。

Catalog 在应用启动时必须检查重复 name、缺失 schema、非法 policy 组合和未知 handler；
无效 Catalog 应阻止应用进入可服务状态。

### R-TOOLCAT-03：工具使用描述

每个工具的 `description` 必须明确说明：

- 工具能做什么；
- 应在什么情况下调用；
- 哪些情况不应调用；
- 调用前需要哪些已确认事实；
- 重要参数的含义与约束；
- 成功结果包含什么；
- 常见失败和是否可恢复；
- 是否会产生副作用或触发用户授权。

描述应足够让模型正确选工具，但不能包含凭据、内部连接信息或允许模型绕过策略的提示。
描述和 schema 必须由 Catalog 统一转换为 provider Function Calling 格式。

`knowledge_base_search` 的描述必须表达：它只搜索已授权的 GOV.UK 知识库，用于获取
可引用政策证据，不生成最终答案、不修改数据，也不能用于任意互联网搜索。

### R-CONSTRAINT-01：运行约束

Harness 必须在工具执行前执行确定性约束：

- 当前 handler 的工具 allowlist；
- run/step/tool-call/time/token/cost budget；
- per-tool call count、rate 和 concurrency limit；
- namespace、knowledge-base、route、case 和 user scope；
- 副作用级别、幂等键和必要的用户确认；
- 重复调用与语义近似调用检测；
- cancellation 和 deadline。

约束结果必须是结构化的 `allowed`、`requires_authorization` 或 `denied`，并包含安全的
reason code。模型不能通过改写参数消除一个代码层的 denied 决定。

### R-AUTH-01：工具授权模式

ToolDefinition 至少支持以下授权模式：

- `none`：无需人工授权即可调用的只读工具；
- `runtime_scope`：运行上下文已具备明确 scope 时可调用；
- `user_confirmation`：每次或指定作用域内需要用户明确批准；
- `admin_only`：普通 Agent run 不可请求，仅受控管理流程可用。

`knowledge_base_search` 必须声明为 `authorization_mode=none`，基础问答可直接调用，不弹出
授权确认。这里的“无需授权”只表示无需用户确认；服务端仍必须强制执行知识库、用户和
namespace 访问边界。

未来涉及文件写入、发送消息、提交申请、修改 case、外部系统写操作、敏感数据读取或
付费资源的工具，不得使用 `none`。

### R-AUTH-02：授权状态与恢复

需要授权的 tool call 必须进入显式状态：

```text
proposed -> args_validated -> awaiting_authorization
awaiting_authorization -> authorized | denied | expired | cancelled
authorized -> executing
```

授权请求必须绑定 `run_id`、`tool_call_id`、工具名、参数摘要、scope、风险说明、过期时间
和 schema/tool version。批准后若参数、scope 或工具版本变化，必须重新授权。

等待授权时 run 进入 `waiting` 并保存 checkpoint。用户批准后从该 tool call 接续，不得
重新执行已成功步骤；拒绝或过期后由 Harness 将结构化结果交给 Agent，选择替代路径、
澄清或安全终止。

### R-VALID-01：分层输入验证

工具执行前必须依次完成：

1. Function Calling/JSON 语法解析；
2. Pydantic 类型和 required field 校验；
3. domain validation；
4. authorization/scope validation；
5. cross-field invariants；
6. side-effect/idempotency validation。

输入校验失败不得调用真实 API。错误应包含稳定 error code、允许模型看到的字段级摘要
和是否允许参数纠正，不得返回内部堆栈或秘密。

### R-VALID-02：结果调用校验

真实工具/API 返回后必须先由 `output_model` 验证，再进入 Agent Observation。至少检查：

- 返回类型和必填字段；
- HTTP/status 与业务成功状态是否一致；
- result 与当前 `tool_call_id`、scope 和 schema version 的关联；
- citation/source、canonical URL 或领域标识的必要完整性；
- 是否包含越权数据、敏感字段或超出大小限制的内容；
- partial/degraded/error 状态是否与数据一致。

校验失败的原始结果不得进入 prompt、memory 或最终回答，必须转换为结构化
`ToolExecutionError`。

### R-RECOVERY-01：错误分类

Harness 必须将工具/API 失败分类为：

- `invalid_arguments`；
- `authorization_required` / `authorization_denied`；
- `rate_limited`；
- `timeout`；
- `transient_upstream`；
- `invalid_output`；
- `permanent_upstream`；
- `cancelled`；
- `internal_harness_error`。

每种错误必须声明 retryable、是否允许参数纠正、是否允许降级、是否需要中断和对用户
可见的安全消息。不得用 broad exception 静默吞掉因果信息。

### R-RECOVERY-02：静默重试

Harness 可以对只读、幂等、被策略标记为 retryable 的工具执行静默重试：

- 默认最多 2 次额外尝试，最终值由 ToolDefinition 管理；
- 使用有上限的 exponential backoff 和 jitter；
- 每次尝试服从原 run deadline、rate limit 和 cancellation；
- retry 必须复用同一个 logical `tool_call_id` 并记录 attempt number；
- 参数、scope 和授权不得在静默重试中变化。

非幂等工具没有 idempotency key 时禁止静默重试。验证错误、授权拒绝、永久业务错误和
用户取消也禁止静默重试。

“静默”只表示不要求用户介入；attempt、错误和恢复必须进入内部 trace/metrics，最终
仍失败时不能伪装成成功。

### R-RECOVERY-03：参数纠正

如果错误为 `invalid_arguments` 且 ToolDefinition 允许纠正，Harness 可以把有界、
脱敏、结构化校验反馈返回 Agent，使其产生一次新的候选调用。纠正后的调用必须使用新的
`tool_call_id`，重新经过全部约束、校验和授权流程。

模型不得纠正 authorization denial、扩大 scope、伪造 idempotency key 或改变服务端
注入字段。连续无效纠正达到预算后必须终止该动作。

### R-RECOVERY-04：中断、Checkpoint 与接续

以下情况必须支持显式中断：

- 等待用户授权；
- 上游 API 在静默重试耗尽后仍不可用；
- run/process 被取消或重启；
- 达到外部 rate-limit reset window；
- 需要用户提供缺失事实。

Checkpoint 至少保存：

- run/handler/route 和版本；
- 当前 ReAct iteration 与 tool-call lifecycle；
- 已完成步骤和 validated ToolResult 引用；
- 未完成动作、retry attempt 和 deadline；
- accepted evidence、budget consumption 和 terminal guards。

恢复时必须校验 checkpoint version、tool/schema version、授权有效期和上下文 scope。
已成功且幂等性已确认的工具不得重复执行；未完成的非幂等调用必须先查询幂等状态或要求
人工确认。

### R-RECOVERY-05：失败后接续生成

工具最终失败后，Harness 必须根据工具必要性和 Handler policy 决定：

- `required` 工具失败：中断、澄清、部分回答或受控失败；
- `optional` 工具失败：将结构化失败 Observation 交给 Agent，允许选择其他工具或在
  明确降级的条件下接续生成；
- 已有 accepted evidence 足够：允许继续生成，但回答不得声称失败工具已成功；
- 证据不足：不得依赖模型常识继续生成政策结论。

接续生成只能消费 validated ToolResult 和结构化错误摘要，不能消费未校验的 API 响应。

### R-HARNESS-02：工具调用状态机

统一状态至少包括：

```text
proposed -> resolving -> args_validating -> constrained
constrained -> awaiting_authorization | executing | denied
executing -> output_validating
output_validating -> succeeded | retry_wait | interrupted | failed
retry_wait -> executing
interrupted -> resuming | cancelled | failed
resuming -> executing | output_validating | failed
```

每个状态转换必须具有 actor、timestamp、reason code、attempt 和 correlation ID，并与
run/step trace 关联。

## 7. Route Agent 需求

### R-ROUTE-01：单一入口

所有 Agentic 请求必须先经过统一路由边界。API 层不得直接选择具体 Agent 或在
controller 中复制路由规则。

### R-ROUTE-02：结构化决策

Route Agent 必须返回版本化、可校验的 `RouteDecision`，至少包含：

- `decision_id`；
- `route_type`：`basic_qa`、`workflow`、`clarify`、`refuse`；
- `handler_id`；
- `workflow_id`（仅 workflow 使用）；
- `required_facts` / `missing_facts`；
- `confidence`；
- 简短、可审计的 `decision_reason`；
- `policy_version` 与 `prompt_version`。

模型不得返回任意 Python 路径、类名或未注册工具名。

### R-ROUTE-03：分派语义

- 普通 GOV.UK 政策解释、费用/材料/资格/时限等基础问答默认路由到
  `basic_qa_react`。
- 具有固定步骤、持久状态、用户确认或副作用的任务路由到已注册 workflow。
- 缺少高风险事实且无法安全检索回答时，Route Agent 可以直接进入澄清。
- 越界、违法请求或无法安全处理的请求进入拒绝/安全终止。

### R-ROUTE-04：Handler Registry

主编排只能依赖 `AgentHandler` 协议和 Handler Registry。新增固定 workflow 时应通过
注册 `handler_id`、版本、输入契约、能力声明和工厂完成，不应修改基础 ReAct loop。

`AgentHandler` 至少定义：

- `can_handle(route_decision)`；
- `run(context) -> HandlerResult`；
- 支持的输入/输出 schema 版本；
- 超时、取消、幂等和副作用声明；
- 可用工具白名单。

### R-ROUTE-05：确定性保护

对权限、用户确认、运行预算、workflow 前置条件和 schema 兼容性的判断必须由代码
验证。Route Agent 的低置信度结果、未知 handler 或非法参数必须安全降级为澄清或受控
失败，不得猜测执行。

## 8. 基础问答 ReAct Agent 需求

### R-REACT-01：显式循环

基础问答 Handler 必须实现以下显式状态：

```text
queued -> planning -> action_validating -> tool_running -> observing
observing -> planning | answering | clarifying | partial | failed
answering -> verifying -> succeeded | partial | failed
```

每轮由以下结构组成：

1. Decision：当前要证明的 answer point、适合 GOV.UK 的检索词、预期证据；
2. Action：唯一允许的基础检索动作 `knowledge_base_search`；
3. Observation：结构化结果、引用、覆盖范围、冲突和工具状态；
4. Evaluation：证据是否足以回答；不足时说明可执行的 evidence gap 并进入下一轮。

### R-REACT-02：自主查询

Agent 必须能根据用户原问题、已确认事实、既有检索结果和证据缺口自主生成下一条搜索
查询。搜索词应优先使用 GOV.UK 常见英文 route、section、eligibility、documents、
fees、deadline 等术语，但回答语言继续跟随用户语言。

下一轮查询必须针对尚未覆盖的 answer point、冲突或过宽结果进行收窄，不能仅重复原
查询或进行无关扩展。

### R-REACT-03：证据充分性

Observation/Evaluation 至少评估：

- 用户问题中各 answer point 的覆盖；
- visa route、申请位置、申请人身份和 section 的匹配；
- GOV.UK 来源与 canonical URL；
- 证据新鲜度/索引版本；
- 引用是否能直接支持待生成 claim；
- 结果间是否冲突；
- 是否仍缺少只能由用户提供的事实。

只有 accepted evidence 可以进入回答生成。证据不足时不得用模型常识补齐英国移民
政策。

### R-REACT-04：有界执行

默认最多 3 次检索动作，并允许通过配置和评估调整。运行时还必须设置：

- 总 step、模型调用、工具调用、token、耗时和成本预算；
- 单工具 timeout、可取消执行和有限重试；
- 相同或语义近似查询的重复检测；
- 连续无新增证据的停机条件；
- 全局 run cancellation 传播。

达到预算后必须以 `partial`、`clarify` 或 `failed` 明确终止，不能静默继续或伪装成
完整答案。

### R-REACT-05：终止原因

ReAct run 必须记录机器可读的终止原因，至少覆盖：

- `evidence_sufficient`；
- `needs_user_facts`；
- `no_evidence`；
- `conflicting_evidence`；
- `duplicate_query`；
- `no_new_evidence`；
- `step_budget_exhausted`；
- `time_budget_exhausted`；
- `tool_unavailable`；
- `cancelled`。

### R-REACT-06：回答约束

最终回答必须：

- 只陈述 accepted evidence 支持的政策事实；
- 对每个重要政策 claim 保留可解析 citation 映射；
- 明确区分完整回答、部分回答和需要澄清；
- 保持“非法律意见”的产品边界；
- 通过现有 evidence guard、citation verification 和输出安全策略，或其兼容替代实现。

### R-REACT-07：Provider Turn 契约

参考 `agentic-rag/agent.py` 的消息驱动方式，每轮模型响应必须被规范化成以下两类之一：

- `ToolActionTurn`：包含一个或多个 provider-native tool call；
- `AnswerTurn`：包含 `FinalAnswerCandidate` 或 `ClarificationCandidate`。

不得从普通 Markdown/自由文本中用正则提取工具名和参数。模型同时返回 tool calls 与
content 时优先执行 tool calls，content 不得直接发布；系统只保留结构化
`action_summary`，不保存或展示私有 chain-of-thought。

### R-REACT-08：当前运行消息账本

当前 run 必须保留 provider 要求的 assistant tool-call message 与对应
`ToolMessage(tool_call_id)`，使下一轮能够观察真实工具结果。该 run-local transcript 与
conversation memory 分离：

- 本轮 validated ToolMessage 可以进入后续 ReAct iteration；
- tool arguments、retrieved content、候选答案和内部错误不得写入长期 memory；
- 只有用户消息和经过 Final Gate 的已发布答案可以进入常规 conversation history；
- history limit 为 0 时必须明确表示不加载历史，不能因切片语义意外加载全部历史。

### R-REACT-09：多 Tool Call 规则

基础问答默认每轮只允许一个 `knowledge_base_search`。当 Question Frame 存在两个独立
answer point 时，可以允许一轮最多两个 search call：

- 两个 query 必须针对不同 evidence gap；
- Harness 必须先执行参数/scope/重复查询校验；
- 只读调用可安全并行，结果分别关联原始 `tool_call_id`；
- iteration、tool-call、token、time 和 cost budget 分别计数；
- 任一调用失败不能污染另一个成功 Observation。

超过限制的调用必须返回结构化 constraint error，不得直接执行。

### R-REACT-10：Question Frame

进入第一轮工具选择前必须形成版本化 `QuestionFrame`，至少包含：

- answer points；
- 已确认事实与缺失事实；
- candidate route/section；
- 回答语言；
- 风险级别；
- initial search goal；
- 是否需要先澄清。

Question Frame 是任务分解和覆盖契约，不是模型思维链。高风险问题缺少必要用户事实时，
必须先澄清，不能通过搜索猜测个人情况。

### R-REACT-11：Evidence Ledger

Harness 必须在模型外维护 typed `EvidenceLedger`，按 answer point 记录：

- candidate、accepted、rejected 和 conflicting evidence；
- source/chunk ID、canonical URL、freshness/index version；
- 来源 query、iteration 和 tool-call；
- coverage 增量和 unresolved gap；
- rejection/conflict reason。

模型不能自行把 rejected evidence 标记为 accepted。下一轮 Observation 应投影必要的
新增证据和 gap，不反复把全部历史检索结果塞入 prompt。

### R-REACT-12：模型结束不等于运行结束

参考项目以“无 tool call”直接结束；目标系统必须将其解释为
`FinalAnswerCandidate`，再经过确定性 Final Gate：

- output schema；
- answer-point coverage；
- claim-citation mapping；
- citation 必须属于 accepted evidence；
- route、用户事实与来源一致性；
- unsupported claim、冲突和安全检查。

Final Gate 返回 `accept`、`retry`、`clarify`、`partial` 或 `refuse/fail`。`retry` 必须
生成结构化 evidence-gap control feedback 并在剩余预算内继续 ReAct loop；不能让模型
自行决定是否忽略 gate。

### R-REACT-13：上下文投影与压缩

参考项目只向模型发送搜索 Top-3、将更多结果用于日志。目标系统保留“模型上下文小于
完整 trace”的原则，但数量必须由 token/evidence budget 决定：

- Observation 只包含最相关、去重、通过结果校验的有界 evidence；
- 完整 retrieval trace 存内部 trace store；
- 超长 passage 以 section-aware 方式裁剪；
- 每轮优先发送新增 evidence、状态变化和 unresolved gaps；
- 不在 verbose/public event 中记录完整私有 query、全文结果或 chain-of-thought。

### R-REACT-14：具体循环协议

Basic QA Handler 必须按以下顺序实现：

```text
initialize QuestionFrame + RunBudget + EvidenceLedger
build trusted instructions + bounded context + current request

while budget allows:
    invoke model with Harness-visible tool schema
    normalize provider response

    if ToolActionTurn:
        resolve -> validate -> constrain -> authorize -> execute -> validate output
        append normalized ToolMessage
        ingest EvidenceLedger
        continue

    if AnswerTurn:
        validate candidate
        evaluate Final Gate
        accept, or append trusted evidence-gap feedback and continue

terminate with explicit reason when budget, clarification, cancellation,
tool failure, no-new-evidence, conflict, partial or refusal condition applies
```

具体参考与差距分析见 `reference-project-react-analysis.md`。

## 9. `knowledge_base_search` 工具需求

### R-TOOL-01：单一职责与输入

工具只负责从已授权知识库检索、融合、重排并返回证据候选，不负责生成最终答案。
工具必须通过 Tool Catalog 注册并由 Harness 执行，不能由 ReAct Handler 直接调用实现
函数。

版本化输入至少包含：

- `query`；
- `retrieval_intent`：`discover`、`fill_evidence_gap` 或 `expand_source`；
- `answer_point_ids`；
- `source_ids`（仅 `expand_source` 使用，且必须来自当前 run 已验证 Observation）；
- `knowledge_base_id`（来自受信运行上下文，不允许模型越权修改）；
- 可选 `namespace`、`route_id`、`section_filters`；
- `language`；
- `request_id` / `run_id`；
- 检索配置 profile 的服务端引用，而非任意模型权重。

所有 namespace、route 和 filter 必须经过 registry/domain validation。
基础问答 V1 不直接暴露参考项目的 `get_document`；需要补充同一来源上下文时通过
`retrieval_intent=expand_source` 返回有界相邻/父级 section evidence，禁止整页无界
注入。

### R-TOOL-02：结构化输出

输出至少包含：

- 最终排序后的 evidence items；
- `chunk_id`、`document_id`、标题、canonical URL、section path、正文/snippet；
- dense rank、sparse rank、RRF rank/score、neural rerank score；
- index/version/freshness metadata；
- citation 对象；
- 各阶段 candidate 数量与耗时；
- `status`、`degraded`、错误类型和可重试性。

对外回答不得暴露 embedding、凭据、内部数据库信息或不必要的完整文档。

## 10. 三层混合检索需求

### R-SEARCH-01：第一层——并行独立召回

每次工具调用必须并行执行两个逻辑独立的召回通道：

- 稠密召回：用用户当前查询生成 embedding，在允许的知识库/namespace/filter 内执行
  向量 Top-K；
- 稀疏召回：在同一允许语料范围内执行独立的 BM25 或 PostgreSQL 全文检索 Top-K。

稀疏候选池不得依赖先取得的向量候选；否则不算独立混合召回。两个通道必须使用相同的
授权和路由过滤边界。

并行实现必须尊重 SQLAlchemy session 的并发安全：不得在不安全的并发任务间共享同一
同步 Session。应使用独立 session/连接、线程边界或兼容的异步数据访问设计。

### R-SEARCH-02：第二层——RRF 融合

稠密与稀疏排序必须先按稳定 `chunk_id` 去重，再用 Reciprocal Rank Fusion 融合：

```text
rrf_score(d) = Σ weight(channel) / (rrf_k + rank(channel, d))
```

- 默认 `rrf_k=60`，通道权重和候选数由版本化 retrieval profile 管理；
- 缺失某一通道排名时该通道贡献为 0；
- 不直接比较 embedding distance 与 BM25 原始分数；
- 排名平局必须有确定性 tie-breaker；
- trace 必须保留每个候选的来源通道、原排名和融合排名。

### R-SEARCH-03：第三层——神经重排

只对 RRF 融合后的 Top-N 候选执行神经重排。神经重排必须是 query-passage relevance
模型（例如 cross-encoder 或可替换的 rerank provider），不能仅以当前手工规则打分
冒充神经重排。

重排输入应包含：

- 当前检索 query；
- 文档标题；
- topic/category path；
- section path/title；
- 有界 passage content。

神经重排模型、版本、Top-N、batch size、timeout 和最大 passage token 数必须配置化。
Provider 必须可替换并可用 fake 实现进行测试。

### R-SEARCH-04：失败降级

- 一个召回通道失败时，允许使用另一通道继续，但输出必须标记 degraded 和失败通道；
- 神经重排不可用或超时时，降级到 RRF 排序，禁止无提示返回随机或空结果；
- 两个召回通道都失败时返回结构化、可重试工具错误；
- 降级路径必须进入 trace、指标和 ReAct Observation。

### R-SEARCH-05：最终证据选择

神经重排之后再执行：

- 最低相关性门槛；
- 同 canonical URL/section 去重；
- 每 URL 最大证据数；
- route/namespace/section 一致性校验；
- 最终 evidence limit；
- citation 构建。

规则式 route/constraint boost 可以作为确定性过滤或轻量特征保留，但不得替代 RRF 或
神经重排，也不得把明显低相关候选提升为证据。

## 11. 索引构建需求

### R-INDEX-01：保留现有切分

保留 Agent V2 当前的 Markdown 标题层级切分：

- 按 heading 形成 section；
- 长 section 使用递归/回退切分；
- 子 chunk 重复必要的 heading context；
- 保留 `section_title`、`section_path`、`split_index`、topic/category path。

本阶段不重做抓取和正文提取。

### R-INDEX-02：双索引一致性

同一逻辑 chunk 必须同时进入稠密索引和稀疏索引，并共享稳定 `chunk_id`。每次导入需要
记录：

- source revision / fetched timestamp；
- chunker version；
- embedding model/version/dimensions；
- sparse analyzer/version；
- index generation/version。

索引发布必须避免 dense 与 sparse 指向不同代语料。重建失败时不得将半完成索引标记为
active。

### R-INDEX-03：可重建与可回滚

索引构建应支持幂等重跑、按知识库隔离、离线重建、完整性校验和切换 active generation。
旧 generation 的保留/清理策略在实施前明确，清理属于独立受控操作。

## 12. Workflow 扩展需求

### R-WF-01：固定 Workflow 边界

固定 workflow 用确定性状态机表达步骤、前置事实、用户确认、持久化和副作用。不得把
整个 workflow 控制流放进 ReAct prompt。

### R-WF-02：共享能力

Workflow 可以按其工具白名单复用 `knowledge_base_search`、规则查询和其他领域工具，
但其执行状态与基础 ReAct 状态必须隔离。

### R-WF-03：未来兼容

Router/Registry 设计至少要能容纳以下类型而无需重写主编排：

- application readiness / eligibility workflow；
- document checklist / evidence workflow；
- fee calculation workflow；
- application guided workflow；
- human review / escalation workflow。

本阶段只要求扩展点和至少一个 fake/sample workflow 的契约测试，不要求实现上述产品
workflow。

## 13. 状态、追踪与运维需求

### R-OBS-01：显式运行状态

统一记录 run、route decision、handler、ReAct iteration、tool call、retrieval stage 和
answer verification 的状态与关联 ID。

### R-OBS-02：事件与指标

至少采集：

- 路由分布、置信度、未知 handler 和 fallback；
- 每次 ReAct 的循环次数、查询去重、终止原因；
- dense/sparse 命中和重叠率；
- 每阶段候选数、延迟和错误；
- neural rerank 调用、timeout、batch 和降级率；
- accepted/rejected citation、answer point coverage；
- token、模型调用、工具调用和估算成本。
- 工具授权等待/批准/拒绝/过期；
- 每个 tool-call attempt、静默重试、参数纠正、中断、checkpoint 和恢复结果；
- input/output validation failure 与失败后的生成降级。

日志和 trace 必须脱敏，不记录密钥、完整私人案例事实或模型私有思维链。

### R-OBS-03：错误归属

错误必须能归属到 router、handler、query generation、dense retrieval、sparse
retrieval、fusion、reranker、evidence evaluation、answer generation、contract 或
infrastructure，避免只返回通用 “Agent failed”。

## 14. API 与兼容性需求

- 保持现有 `/api/chat/agentic` 请求和核心响应字段兼容。
- `citations`、`retrieval_count`、`conversation_id` 和已有 `agent_state` 语义不得静默
  丢失。
- 新增 route、iteration、degraded 和 terminal reason 信息时，必须版本化并确保 BFF
  DTO/stream parser 对未知字段安全。
- 如果 event stream 新增事件，必须更新 Python schema、BFF normalize 契约和相应
  contract tests。
- 未来暴露授权交互时必须使用版本化 public event/command 契约；不得把内部 prompt、
  原始 tool arguments 或敏感 scope 直接发送给前端。
- Conversation memory 只向 Router/ReAct 提供有界、来源明确的事实；不得将历史回答
  当作 GOV.UK 证据。

### R-STREAM-01：过程与答案都必须流式输出

公共事件流必须从 run 启动持续覆盖 routing、planning、searching、observing、evaluating、
drafting、verifying、streaming 和 terminal 状态。前端必须能独立展示：

- agent status；
- 可公开的 thinking summary；
- tool/retrieval activity；
- evidence coverage/gap；
- verification/retry；
- 最终 answer delta 与 citation。

### R-STREAM-02：公开 thinking 不是原始思维链

系统不得向前端发送 provider hidden reasoning、原始 chain-of-thought、system prompt、
Skill instruction、敏感工具参数或未校验检索文本。`thinking.started/delta/completed` 必须
由 Public Reasoning Projector 从结构化 Working State 的允许字段生成，执行脱敏、限长、
schema 校验和降级；投影失败时退化为 `agent.status`。

### R-STREAM-03：最终答案流式交付

最终答案必须通过 `answer.started -> answer.delta* -> answer.completed` 流式展示。默认
实现先在服务端生成并通过 Final Gate，再将 canonical answer 分块流式发送；不得直接把
未经验证的 provider token stream 作为政策答案发送。未来的实时 token streaming 必须先
具备 claim/section 级增量验证。

### R-STREAM-04：事件一致性与恢复

所有公共事件必须具有 schema version、event id、run id、严格递增 sequence、timestamp、
type、phase 和 typed payload。答案增量必须携带 answer id、draft version 和 offset。
Event Store/outbox 必须支持 Last-Event-ID/sequence 重放、幂等去重、断点续传和
backpressure；重连不得重新执行工具、重新生成答案或重复追加文本。

### R-STREAM-05：单一公共投影入口

Handler、Tool、Skill 和 retrieval method 只能产生内部 typed domain event，不得直接写入
客户端 stream。`PublicEventProjector` 是唯一公共事件出口，负责 allowlist、状态映射、
脱敏、schema validation、sequence、持久化、节流和 BFF 兼容投影。详细契约见
`streaming-output-contract.md`。

## 15. 测试与评估需求

### R-TEST-01：确定性测试

必须覆盖：

- RouteDecision schema、未知 handler、低置信度和缺少事实；
- AgentCoreService public façade 与旧 AgentV2 adapter；
- core dependency direction、循环依赖和禁止 service import graph node；
- model provider、agent design、retrieval methods 的目录所有权；
- graph durable state 与 handler-local state 隔离；
- policy ownership 与旧内部 import 清理；
- Handler Registry 注册、版本冲突和工具白名单；
- Tool Catalog name/description/schema 完整性、重复注册和 provider schema 转换；
- `knowledge_base_search` 无需用户确认但仍受 knowledge-base scope 约束；
- 需要授权工具的 waiting/approve/deny/expire/checkpoint/resume；
- ReAct 状态转换、最大轮次、重复查询、无新增证据、取消和 timeout；
- 输入类型/domain/cross-field 校验与输出结果校验；
- retryable/terminal error 分类、静默重试次数、backoff 和 cancellation；
- 非幂等工具禁止盲重试、幂等键与恢复去重；
- invalid arguments 的有界纠正和重新授权；
- required/optional 工具失败后的中断、降级和接续生成；
- 工具输入授权和 route/namespace 过滤；
- dense/sparse 独立候选、RRF 公式、去重、tie-break；
- neural rerank Top-N 边界、batch、timeout 和 RRF fallback；
- 双索引版本一致性；
- citation/answer point 支持关系；
- public stream schema、严格 sequence、event id、未知事件兼容和 terminal 事件；
- thinking projector 不泄露 chain-of-thought、system prompt、Skill、PII 或原始工具参数；
- answer delta offset 去重、乱序检测、断线重放和 backpressure；
- Final Gate 前无 answer delta，completed/failed/cancelled 终止语义正确；
- 重连不会重新执行工具、重新生成 canonical answer 或重复追加前端文本。

### R-TEST-02：检索离线评估

在冻结数据集上分别记录：

- Dense Recall@K；
- Sparse Recall@K；
- RRF Recall@K、MRR、nDCG@K；
- Neural rerank 后的 MRR/nDCG@K；
- route/topic/section 分片指标；
- 失败和降级路径。

RRF 的 Recall@候选窗口必须至少不低于 dense-only 与 sparse-only 中较好的基线（允许的
统计波动和阈值在冻结 manifest 中预先声明）；神经重排必须在不显著损害 Recall 的前提
下改善或维持融合基线的 nDCG/MRR。

### R-TEST-03：Agent 行为评估

数据集必须包含：

- 一轮即可回答的基础问题；
- 需要第二/第三条查询才能覆盖的多点问题；
- 必须澄清的费用、资格和材料问题；
- 检索无结果、证据冲突、过期信息；
- router 易混淆的 basic/workflow 请求；
- dense、sparse、reranker 单点故障；
- 工具 API timeout、429、5xx、非法 JSON、schema 不匹配、授权拒绝和恢复；
- prompt injection 出现在用户输入或检索文档中的案例。

指标至少包括 route accuracy、tool selection、query usefulness、evidence coverage、
citation correctness、grounded answer rate、clarification correctness、平均循环数、
P95 latency、token/cost 和 safe termination rate。

### R-TEST-04：发布门槛

实施开始前应冻结当前 Agent V2 和检索基线。发布必须满足：

- 没有关键 unsupported-policy 或 citation regression；
- Router 关键 workflow 不误入无副作用保护的基础 Agent；
- ReAct run 均能在预算内终止；
- 混合检索和神经重排达到冻结 manifest 中的质量门槛；
- Python focused tests 与完整 `python -m pytest` 通过；
- 相关 Agent/RAG evaluation 完成并保留可复查报告。
- Python、BFF 和 frontend 的流式事件契约一致，过程流和答案流均通过恢复测试。

## 16. 非功能需求

- 组件使用 Protocol/Pydantic/dataclass 等明确类型，不在层间传递无约束 dict。
- 模块按能力内聚；不新增一函数 trivial wrapper，也不制造承担全部 Core 行为的 God
  object。
- 检索和模型 provider 可替换、可 mock，测试不依赖真实外部模型。
- 所有模型/索引/prompt/retrieval profile 有版本，cache key 包含相关版本。
- 外部 provider 采用最小权限、timeout、有限重试和速率限制。
- Tool Catalog、schema、policy 和 checkpoint 都必须版本化；恢复时禁止跨不兼容版本
  静默续跑。
- 默认配置以安全和可测量为先；性能优化不能绕过证据、引用或授权门槛。
- public event 必须可重放、可去重、可限流，并与内部 trace/私有推理严格隔离。

## 17. 完成定义

当且仅当以下条件同时满足，本阶段才算完成：

- Route Agent + Handler Registry 可分派 basic QA 和 sample workflow；
- `AgentCoreService` 成为 API/scripts/evaluation 的统一入口；
- 基础模型 Provider、Agent 设计和检索方法分别收敛到
  `model_providers/`、`agent_core/` 和 `retrieval/methods/`；
- basic QA 主控制流已从碎片化 node/policy 收敛到可追踪的高内聚能力模块；
- service 不再依赖 graph node，GraphState 不再承载 Handler 全部局部状态；
- 旧 Agent V2 内部路径在行为对照通过后被移除或只保留薄兼容 adapter；
- Tool Catalog 成为工具 name、描述、schema、授权和恢复策略的单一事实源；
- Agent Harness 能执行约束、分层输入/结果验证、授权 waiting/resume、静默重试、
  checkpoint 和失败后接续；
- `knowledge_base_search` 可在无需用户确认的情况下安全直接调用，且仍执行 scope 和
  schema 校验；
- 基础问答通过有界 ReAct loop 自主调用 `knowledge_base_search` 并安全终止；
- 工具实现独立 dense/sparse 并行召回、RRF、Top-N 神经重排和结构化降级；
- 现有标题递归切分保留，dense/sparse 使用一致 chunk/version；
- API/citation/memory 行为兼容；
- 单元、契约、集成和离线 Agent/RAG 评估达到冻结门槛；
- 架构、配置、运行和剩余风险文档已更新。

# Stage 04：端到端 Agentic 产品流程联通

日期：2026-07-23

## 阶段状态

状态：active，已形成可运行、可提交的系统里程碑基线；仍保留后续生产化与完整评测任务。

2026-08-01 checkpoint：Agent Core、真实 SSE、混合检索、conversation/case
持久化、申请流程、材料处理、政策导航和三端前端交互已在当前分支形成统一可运行版本。
本 checkpoint 不等同于 Stage 05 生产化完成，也不宣称完整论文评测数据已经重新生成。

当前分支：`codex/stage-04-agent-architecture-refactor`。

推荐后续分支名：`stage/04-end-to-end-agentic-workflows`。本次只重构阶段文档，
不改名、提交或推送分支。

## 当前实施重点

从 2026-07-24 起，优先实施 Workstream 4：多签证 schema-driven 申请流程。
第一批交付冻结 `ApplicationFlowTemplate v2`，并让 Student、Skilled Worker、
Family 三种路线共用同一个 `ApplicationFlowRenderer`。Conversation summary
与 summary-to-workflow proposal 保留为后续工作，不阻塞模板 UI 的纵向切片。

## 阶段目标

在固定开发用户模式下，真正联通前端、NestJS BFF 与 Python Agentic RAG，
让用户可以在界面中完成以下闭环：

1. 发起 AI 对话并看到安全、真实、与 Agent 执行同步的阶段和工具状态。
2. 恢复历史对话，并让 Agent 使用有边界的近期历史、摘要和已确认申请事实。
3. 从对话中生成当前签证申请流程建议，经用户确认后写入“我的申请”。
4. 用同一套 schema-driven 申请流程能力承载多种签证，而不是只支持 Student visa。
5. 将 GOV.UK JSON 语料可靠导入数据库，并以知识结构、关系和内容卡片呈现政策。
6. 完成上述能力的端到端验证，确认主要前端用户流程全部可用。

## 当前基线

- 前端已有 SSE client、聊天进度 UI、citations、reliability 和申请变更建议入口。
- BFF 已有 chat、conversations、cases、policy 模块和 Python client。
- Python 已有 Agentic RAG、工具调用、节点 trace、GOV.UK ingestion 和对话消息表。
- 申请模块已有通用 JSON schema、Student visa JSON 和通用 renderer。
- 政策模块已有 `source_documents` 数据表、JSONL importer 和只读 BFF API。

## 当前主要缺口

- BFF 的进度事件是围绕一次阻塞式 Python 请求模拟的，不代表真实 Agent 节点执行。
- Python 没有 Agentic streaming API；真实节点、工具和检查状态无法逐步传到前端。
- Python 虽保存 user/assistant 消息，但当前 Agent 图不接收近期历史；已有 memory
  只读取最后一条 assistant 的部分 `agent_state`。
- 对话没有滚动摘要、事实来源和摘要到申请流程的显式 proposal contract。
- 只有 Student visa 使用 JSON-driven 流程；其他签证仍使用 legacy profile。
- 政策接口只返回标题和元数据，数据库中的正文与 section 结构没有提供给 UI。

## 关键架构决定

### 真实 Agent 状态

Python 是 Agent 执行事实源，负责发出 typed run events；BFF 只转发、规范化和过滤
允许公开的事件；前端只呈现安全的过程状态，不显示 chain-of-thought、完整 prompt、
原始 trace、工具敏感参数或内部调试文本。

### Conversation Memory

记忆分为三层：

- bounded recent turns：有限数量的近期用户消息和已经发布的 assistant final answer；
- rolling summary：只根据用户消息和 assistant final answer 生成的更早对话摘要；
- case memory：用户确认的申请事实、缺失事实和当前申请版本；

本轮检索 chunks、evidence pack、tool results、候选草稿和内部 trace 都是临时运行
上下文，不进入 conversation memory。assistant final answer 是唯一允许进入 memory
的系统回答内容，用于说明系统此前已经向用户表达过什么；它不自动成为永久有效的
政策事实。后续涉及政策规则时仍应重新检索当前 GOV.UK 数据。

记忆内容必须区分用户原话、assistant final answer、模型摘要和用户已确认事实，
不能让历史文本获得 system instruction 权限。

### 申请流程组件

采用“通用 renderer + 签证模板 JSON + 可扩展字段组件注册表”：

- `ApplicationFlowRenderer` 负责通用布局、步骤、字段、材料和状态。
- 每个签证类型使用独立 JSON 配置，不复制整个 React 页面。
- 字段组件按语义能力注册，例如 text、date、money、country、document、repeatable group。
- 只有签证特有且不能由 schema 表达的交互，才增加独立领域组件。

“立刻支持另一种签证”意味着新增并验证一份模板配置，而不是由模型无依据地即时生成
官方申请要求。

### 政策知识展示

Stage 04 使用 Python 现有政策数据库作为 GOV.UK 内容事实源。前端采用知识导航、
关系、section cards、关键事实和来源元数据组合展示，不退化为单一大表格。

## 阶段交付物

- Python typed Agent event stream 与 BFF SSE relay。
- 前端 Agent activity timeline / tool status UI。
- 有边界的 conversation memory 与 rolling summary。
- 对话总结到申请流程 proposal 的可审核链路。
- 至少 Student、Skilled Worker、Family 三种签证通过同一 schema/renderer 运行。
- GOV.UK JSON 数据库导入验证、结构化政策 API 和知识型前端展示。
- 固定开发用户下的跨工作区端到端 smoke 与回归门槛。

## 详细设计

- `public-agent-event-v1.md`：三端 Agent 事件状态机、公开字段、脱敏边界与演进规则。
- `python-agent-stream-implementation.md`：Python emitter、SSE、事务、取消和验证记录。
- `bff-agent-stream-relay-implementation.md`：BFF 协议校验、final 映射、relay 与断连处理。
- `frontend-agent-activity-implementation.md`：前端 run/activity 状态归并、兼容策略、
  可访问时间线和浏览器验证记录。
- `conversation-memory-context-implementation.md`：近期对话安全投影、独立 graph data
  channel、route 隔离和 follow-up 检索上下文化。

## 本阶段非目标

- 真实用户注册、登录、token 验证、角色和权限。
- BFF 用户/case/conversation 的生产级长期持久化与多租户隔离。
- 持久审计、OpenTelemetry、生产 dashboard、告警和 retention。
- 自动替用户向 GOV.UK 提交签证申请。
- 向用户展示模型 chain-of-thought 或原始内部 trace。

上述生产化基础设施统一移动至 Stage 05。

## 下一阶段

Stage 05：认证、长期数据持久化与生产基础设施。
## Policy Knowledge Graph design

The implementation design for the GOV.UK policy navigator is recorded at:

`apps/frontend/src/features/policy-graph/IMPLEMENTATION_SPEC.md`

The design uses the existing 12-topic/category/page/section metadata, introduces
a Python-owned graph read API, keeps the BFF as a stable contract boundary, and
loads frontend graph branches lazily instead of rendering the full corpus.

## Policy Knowledge Graph WebGL implementation

Date activated: 2026-07-25.

The active frontend slice replaces the current HTML-button/SVG-line prototype
with a WebGL knowledge graph built on Sigma.js and Graphology. ForceAtlas2 runs
outside the React render loop. The product goal is an Obsidian-like policy
navigation experience with:

- continuous but bounded force motion;
- hover highlighting for the active node, its neighbors, and connecting edges;
- click-to-focus neighborhood isolation and animated camera travel;
- direct node dragging with layout pause/resume behavior;
- a layered starfield and restrained star-trail effects;
- reduced-motion and lower-quality fallbacks;
- the existing hierarchy mode as the accessible navigation alternative.

The current dirty worktree already contains related Policy Navigator work, so
the existing `stage/04-bff-production-readiness` branch is reused. No branch
switch, commit, or push is part of this implementation slice.

## Shared policy content presentation

Date activated: 2026-07-25.

Graph and Hierarchy already share `GET /policy/pages/:id` and page-level detail
state, but duplicate their Markdown rendering, loading, empty-content, title,
and GOV.UK source UI. This slice extracts a shared sanitized Markdown primitive
and a composed policy document component with explicit drawer/page variants.
Graph-specific canvas behavior and Hierarchy-specific navigation remain
separate.

## Application frontend component refactor

Date activated: 2026-07-27.

This slice turns the current application screen into an explicit page shell and
composed product components without changing the workflow domain contract.
The first implementation extracts the page header, tab navigation, proposal
review, version history, and export dialog from `ApplicationView`. The existing
JSON templates, `ApplicationFlowRenderer`, Zustand application state, and BFF
case summary contract remain unchanged.

The full server-authoritative workflow, real material upload, PostgreSQL
persistence, and production authentication remain separate follow-up
workstreams because the required BFF contracts do not exist yet.

## Application portfolio management

Date activated: 2026-07-27.

The application workspace is being extended from one current workflow to a
conversation-style application portfolio. Users can list, switch, create, and
archive applications while each visa route remains an isolated workflow. The
current BFF archive status is used for recoverable deletion; permanent deletion
and durable server workflow persistence remain Stage 05 work.

## Application material pack export

Date activated: 2026-07-27.

The application workspace is gaining durable material upload, individual file
download, a human-readable PDF guide, and a complete ZIP preparation pack. The
first runnable storage adapter uses a configurable durable local directory for
the fixed-user development deployment. Authorization, validation, file-signature
checks, optional ClamAV scanning, version-bound export records, and expiring
download tokens remain BFF responsibilities. PostgreSQL metadata and cloud
object storage remain Stage 05 production infrastructure.

Detailed contract: `application-material-pack-export.md`.

## Agent Core Runtime refactor substage

Date activated: 2026-07-31.

This Stage 04 substage restructures the fragmented Python Agent Core around one
public service, an extensible Route Agent, and a Handler Registry. Basic GOV.UK policy questions will
use a bounded ReAct loop with one `knowledge_base_search` tool. The tool will
perform independent dense and sparse retrieval in parallel, RRF fusion, and
Top-N neural reranking. Existing heading-aware recursive chunking remains the
indexing baseline. A centralized Tool Catalog and Agent Harness will own tool
names, descriptions, schemas, constraints, authorization, result validation,
silent retry, checkpointing, and resumable execution. Knowledge-base search is
read-only and requires no user confirmation; future sensitive or side-effecting
tools must enter an explicit authorization flow.

Substage directory: `agent-architecture-refactor/`.

Active branch: `codex/stage-04-agent-architecture-refactor`.

The pasted `agent-architecture-refactor/agentic-rag/` project is retained as a
read-only design reference. Its provider-native tool-call/ToolMessage loop is
adopted as the basic QA control-flow skeleton, while deterministic evidence
gating, typed Harness execution, authorization, bounded context, and recovery
are added for production use. Detailed mapping:
`agent-architecture-refactor/reference-project-react-analysis.md`.

The scope also includes consolidating overly fine-grained graph nodes, policies,
wrappers, and helpers into cohesive routing, ReAct, Harness, evidence,
retrieval, memory, and response capabilities. Detailed Core design:
`agent-architecture-refactor/core-runtime-refactor.md`.

Directory ownership is explicit: foundation model providers live together under
`model_providers/`, all Agent design lives under `agent_core/`, and retrieval
algorithms live under `retrieval/methods/`.

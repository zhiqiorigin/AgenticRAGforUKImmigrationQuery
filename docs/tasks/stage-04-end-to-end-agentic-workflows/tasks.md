# Stage 04 任务清单

总任务：在固定开发用户模式下，联通真实 Agentic chat、conversation memory、
历史总结到申请流程、多签证流程和政策知识展示。

## Kickoff 与基线

- [x] 核对原 Stage 04 生产化任务。
- [x] 检查 frontend、BFF、Python 的 chat/stream 实现。
- [x] 检查 conversation/message 存储与 memory 注入。
- [x] 检查申请 schema、renderer、Student JSON 和 legacy fallback。
- [x] 检查 GOV.UK importer、数据库模型、policy API 和前端政策页。
- [x] 重写 Stage 04 README、requirements、analysis、plan、tasks。
- [x] 将认证、产品长期持久化、持久审计和生产监控移动 Stage 05。
- [ ] 记录三端 build/test/eval 基线。
- [x] 记录 2026-08-01 三端 build/test checkpoint：frontend build、BFF build/tests、
  Python full pytest；完整离线论文 eval 仍作为独立后续项。

## 0. 跨服务契约

- [x] 定义 public Agent run/event 状态机与 terminal states。
- [x] 定义 event `runId`、`sequence`、timestamp、stage/tool payload。
- [x] 定义内部事件到公开事件的 allowlist/redaction。
- [ ] 定义 `ConversationMemoryContext`。
- [ ] 定义 rolling `ConversationSummary` schema。
- [ ] 定义 `ApplicationWorkflowProposal` 与 version/stale contract。
- [ ] 定义 `ApplicationFlowTemplate v2`。
- [ ] 定义 `PolicyPageDetail/Section/Relation`。
- [x] 在 Python、BFF、frontend 实现 `PublicAgentEvent v1` typed contract。
- [x] BFF 对 Python stream event 执行 schema version、allowlist 和 exact-key 校验。
- [x] 固化 Python camelCase wire serializer。
- [ ] 为 Python、BFF、frontend 建立 contract fixtures。

## 1. 真实 Agentic stream

### Python

- [x] 在 graph/node/tool execution boundary 接入 request-scoped typed emitter。
- [x] 在 query planning、retrieval、evidence review、answer、critic 边界发真实事件。
- [x] 工具事件只记录安全 tool id、用户可见用途和 outcome。
- [x] 建立 public event projector，禁止 raw trace/CoT/prompt/敏感参数。
- [x] 实现 `/api/chat/agentic/stream`。
- [x] 支持 final/error/cancelled terminal events。
- [x] 测试事件顺序、唯一 terminal、错误、事务和取消。
- [x] 保持 public lifecycle 与 internal evaluation trace 相互独立。

### BFF

- [x] `ChatController` 使用 Python stream，而不是阻塞式 `agentic`。
- [x] 删除模拟 progress 和完整答案 80 字符切片逻辑。
- [x] relay Python answer delta、activity、final 和 error。
- [x] `final.response` 经过 `ChatResponseMapper`，禁止 relay raw Python agent state。
- [x] 按 `runId + sequence` 校验连续性、去重并拒绝倒序/跳号事件。
- [x] 将浏览器断连传递给 Python。
- [x] 保留 final response 的 conversation/case 同步。
- [x] 普通与流式 chat 共享 prepare/complete/fail 生命周期。
- [x] 增加 upstream malformed event、timeout、cancel 和 disconnect tests。

### Frontend

- [x] 扩展 stream parser 与 Agent activity 类型。
- [x] 将单个 `message.progress` 扩展为有序 activity list。
- [x] 显示当前步骤、已完成步骤、工具运行和失败状态。
- [x] 工具状态使用用户可理解的描述，不显示内部参数。
- [x] 保留停止、重试、citations、reliability、clarification。
- [x] 增加精简 `aria-live` 状态播报和原生键盘可展开详情。
- [ ] 完成移动端浏览器 smoke。

## 2. Conversation Memory

- [x] 查询同一 conversation 的最近 N 轮消息。
- [x] memory projector 仅选择用户消息和已发布的 assistant final answer。
- [x] 排除 retrieval chunks、evidence pack、tool results 和 raw citation snippets。
- [x] 排除候选回答、critic/reflection 中间结果、node trace 和 raw agent state。
- [x] 对 recent turns 执行 turn、单条字符和总字符三重硬限制。
- [ ] 设计 turn/token 双重预算。
- [ ] 仅根据用户消息、assistant final answer 和已确认 case facts 创建/更新 summary。
- [ ] summary 保留目标、事实、未决问题、纠正和来源。
- [ ] 标记 user-stated、assistant-inferred、case-confirmed facts。
- [ ] 用户纠正后使旧事实失效。
- [x] route 改变时隔离或重新确认旧 route memory。
- [x] 将 recent turns 与 confirmed case facts 分层传入 Agent graph。
- [ ] 将 rolling summary 传入 Agent graph。
- [x] 使用独立 `conversation_memory` data channel，不把历史混入运行期 `messages` 总线。
- [x] 新一轮政策判断重新检索，不把历史 final answer 当作当前政策依据。
- [x] assistant final answer 不能改写当前 retrieval query。
- [ ] 增加 prompt injection 与 instruction/data separation tests。
- [x] 增加无 DB/空历史/无效 ID/不存在 ID 的降级测试。
- [ ] 增加 memory 命中、纠正、route isolation 和长对话 eval cases。

## 3. 历史总结生成签证申请流程

- [ ] 增加 conversation summary 查询接口。
- [ ] 实现 summary-to-workflow proposal service。
- [ ] 输出 route、known/missing facts、steps、materials、citations、conflicts。
- [ ] 每条高风险建议要求 evidence link 或待确认标记。
- [ ] proposal 记录 conversation id、summary version、application version。
- [ ] 对旧 application version proposal 标记 stale。
- [ ] BFF 暴露稳定 DTO，不实现政策推理。
- [ ] 前端增加“从本次对话生成/更新申请流程”动作。
- [ ] 扩展审核 UI 支持步骤和材料，而不只是 facts。
- [ ] 用户确认后才更新正式申请和版本记录。
- [ ] 增加拒绝、部分接受、冲突和撤销测试。

## 4. 多签证 schema-driven 申请流程

- [x] 盘点 Student、Skilled Worker、Family 的共同与差异字段。
- [x] 记录 `ApplicationFlowTemplate v2` 的产品、契约和数据边界设计。
- [x] 只按真实需求升级 workflow schema v2。
- [x] 支持条件字段/条件必填。
- [ ] 支持 repeatable group。
- [x] 支持语义字段和验证规则。
- [x] 支持步骤依赖；保留现有 not-applicable 状态。
- [x] 支持字段/材料/步骤 policy source 与 policy updated time 契约。
- [x] 建立字段 component registry。
- [x] 迁移并验证 Student template v2。
- [x] 新增 Skilled Worker template。
- [x] 新增 Family template。
- [x] 三种 route 均使用 `ApplicationFlowRenderer`。
- [x] 三种 route 不再回退 `LegacyProfileTab`。
- [ ] 记录仍不能由 schema 合理表达的领域差异。
- [ ] 为模板加载、schema validation、缺失引用和条件逻辑增加测试。

## 5. GOV.UK 数据库与政策知识展示

### Ingestion / Python

- [ ] 固定一份代表性 GOV.UK corpus fixture 与版本。
- [ ] 验证 JSONL schema、URL 去重、content hash 和 replace 行为。
- [ ] 验证重复导入幂等。
- [ ] 将 sections、category path、topic、crawl/update time 保留到数据库 metadata。
- [ ] import run 记录成功、跳过、失败和 chunk 数。
- [ ] policy detail API 返回正文 section 和来源元数据。
- [ ] policy relation API 使用真实 category/topic/path 数据。
- [ ] 增加 category/topic/search/pagination tests。

### BFF

- [ ] 扩展 policy DTO 和 mapper。
- [ ] 保留分页、空库、Python unavailable 和 invalid id 的稳定错误。
- [ ] 不在 BFF 复制 GOV.UK 内容解析和知识推理。

### Frontend

- [ ] category/topic 使用知识导航结构。
- [ ] 页面详情按 section cards 展示。
- [ ] 显示来源、更新时间、page type 和 GOV.UK 链接。
- [ ] 展示 parent/children/related 路径。
- [ ] 提供搜索、筛选和空状态。
- [ ] 保留无障碍列表/树；关系可视化作为增强。
- [ ] 联通“询问 AI”和“与我的申请比较”。

## 6. 端到端验收

- [ ] 固定用户创建当前申请并绑定 conversation/case。
- [ ] UI 状态与 Python 实际 Agent 事件顺序一致。
- [ ] 工具调用可见但不泄露 CoT、prompt、raw trace 或敏感参数。
- [ ] 停止生成能取消 Python run，且不会保存伪 completed。
- [ ] 历史追问正确使用近期对话和摘要。
- [ ] 下一轮 memory 不包含上一轮 retrieval chunks、tool results 或内部 trace。
- [ ] 涉及政策规则的追问会重新检索，而不是只复用历史 final answer。
- [ ] 用户纠正事实后旧事实不再影响回答。
- [ ] 历史总结能生成可审核流程，确认后更新申请版本。
- [ ] Student 完整流程 smoke。
- [ ] Skilled Worker 完整流程 smoke。
- [ ] Family 完整流程 smoke。
- [ ] GOV.UK 数据导入后能在知识界面显示 section 和关系。
- [ ] 政策页可进入 AI 对话并比较当前申请。

## 7. 验证门槛

- [x] `pnpm --filter ./apps/frontend build`
- [x] `pnpm --filter ./apps/backend-bff build`
- [x] `pnpm --filter ./apps/backend-bff test`
- [ ] `python -m pytest`（`apps/backend-python`）
- [ ] `python -m app.evaluation.run_agent_system_eval`
- [ ] `pnpm build`
- [ ] 桌面与移动端浏览器 smoke。
- [ ] 记录 Agent 质量、memory、成本、安全和政策依据残余风险。
## Policy Knowledge Graph implementation

- [x] Audit the existing crawler hierarchy, document metadata, chunk metadata, BFF policy mapper, and frontend Policy Navigator.
- [x] Record the cross-service implementation specification.
- [x] Implement the Python complete graph bootstrap schema and service for the active knowledge base.
- [x] Add Python hierarchy integrity and complete-corpus service tests.
- [x] Implement stable BFF graph DTOs, proxy mapping, relations, and contract tests.
- [x] Build the complete-index Obsidian-style graph frontend and in-site content drawer.
- [ ] Add page outline and server-side policy graph search endpoints.
- [ ] Add the equivalent accessible hierarchy view, responsive states, and browser smoke tests.

### WebGL frontend slice

- [x] Confirm the existing HTML/SVG renderer is not suitable for continuous force animation.
- [x] Select Sigma.js + Graphology + ForceAtlas2 Worker.
- [x] Define hover neighborhood, focus, drag, camera, cinematic, reduced-motion, and cleanup requirements.
- [x] Add frontend graph dependencies and lockfile changes.
- [x] Implement the `PolicyGraph` to Graphology adapter.
- [x] Implement Sigma renderer lifecycle and cleanup.
- [x] Implement ForceAtlas2 worker start, pause, resume, and teardown.
- [x] Implement hover neighbor and connecting-edge highlighting.
- [x] Implement click focus, reset, and camera animation.
- [x] Implement drag behavior without force-layout contention.
- [x] Implement starfield, star-trail, entrance, and focus effects.
- [x] Add reduced-motion and performance-quality fallbacks.
- [x] Split graph scene, controls, data adapter, and interaction hooks.
- [x] Preserve page detail selection and hierarchy fallback.
- [x] Remove obsolete HTML/SVG prototype code.
- [x] Run frontend build and lint.
- [x] Replace the 100-page placeholder graph with the complete Python-owned 479-page bootstrap.
- [x] Preserve validated page-to-page parents and reveal direct children for topic and branch focus.
- [x] Display the indexed GOV.UK page count in the graph UI.
- [ ] Complete desktop/mobile/reduced-motion browser smoke.

### Shared policy content presentation

- [x] Inspect Graph and Hierarchy policy detail rendering.
- [x] Confirm both modes already share `GET /policy/pages/:id`.
- [x] Confirm chat Markdown has chat-specific rendering behavior.
- [x] Extract a reusable sanitized Markdown primitive.
- [x] Extract shared policy document loading/content/empty/source presentation.
- [x] Replace duplicate Graph and Hierarchy detail markup.
- [x] Run focused frontend lint and build.

### Hierarchy workspace polish

- [x] Keep the desktop Hierarchy workspace inside the available viewport.
- [x] Extend the policy list and document card to the bottom of the workspace.
- [x] Give the policy list and document card independent scrolling.
- [x] Standardize thin, rounded, button-free scrollbars across the frontend.
- [x] Strengthen the hierarchy cards, navigation, selected state, empty state, and document typography.
- [x] Preserve natural document scrolling on mobile.
- [x] Run focused frontend lint and build.
- [ ] Complete desktop and mobile browser visual QA when the browser session can attach.

### Shared GOV.UK policy document presentation

- [x] Expose source snapshot capture and update timestamps through Python and the BFF.
- [x] Render source, page type, and available snapshot dates in the shared policy document header.
- [x] Apply one GOV.UK-inspired Markdown treatment to Graph and Hierarchy.
- [x] Limit Graph/Hierarchy variants to container layout and Graph close behavior, not document typography.
- [x] Scroll the Graph title and metadata with the document while keeping only the close control fixed.
- [x] Run focused Python, BFF, and frontend verification.

## 8. Application frontend component architecture

- [x] Inspect the current application page, flow renderer, Zustand store, and
  existing dirty worktree.
- [x] Record the user operation flow and frontend component architecture.
- [x] Reuse `stage/04-bff-production-readiness` without switching branches.
- [x] Extract the application page header and tab navigation.
- [x] Extract the create-application wizard and guided-flow container.
- [x] Extract proposal review and version history panels.
- [x] Extract the application export dialog and JSON export builder.
- [x] Keep current schema-driven workflow behavior and accessibility labels.
- [x] Run `pnpm --filter ./apps/frontend build`.
- [x] Record browser QA and server-contract follow-up risks.

## 9. Application portfolio management

- [x] Inspect frontend application state and BFF cases contracts.
- [x] Confirm existing BFF list and archive behavior.
- [x] Record switching, creation, deletion, and persistence boundaries.
- [x] Persist a frontend workflow cache keyed by Case ID.
- [x] Implement active case loading and application switching.
- [x] Implement create-another-application without overwriting the current one.
- [x] Implement archive-delete with confirmation and safe fallback selection.
- [x] Add the conversation-style application manager UI.
- [x] Verify frontend build, BFF cases tests, and browser flows.

## 10. Application material pack export

- [x] Inspect the local-only upload, JSON export, application store, and BFF
  cases boundary.
- [x] Record requirements, API contract, security boundary, and verification
  gates.
- [x] Add durable BFF material metadata and local storage adapter.
- [x] Add file type, signature, size, ownership, filename, and hash validation.
- [x] Add optional ClamAV scanning with explicit development fallback.
- [x] Add material upload, list, download, and delete endpoints.
- [x] Add version-bound PDF guide generation.
- [x] Add ZIP preparation-pack generation with originals and manifest.
- [x] Add expiring download tokens and export records.
- [x] Replace frontend local-only uploader with BFF upload/list/download/delete.
- [x] Replace JSON-only dialog with PDF and ZIP export choices.
- [x] Add BFF unit/controller tests.
- [x] Run frontend build, BFF build/tests, and browser acceptance.

## 11. Agent Core Runtime refactor substage

- [x] Inspect the current Agent V2 graph, retrieval pipeline, reranker, and
  heading-aware chunker.
- [x] Define the Route Agent, Handler Registry, bounded ReAct loop, and
  `knowledge_base_search` architecture requirements.
- [x] Record the independent dense/sparse, RRF, neural rerank, degradation, and
  evaluation requirements under `agent-architecture-refactor/`.
- [x] Define centralized Tool Catalog and Agent Harness requirements for
  constraints, authorization, validation, correction, retry, and resume.
- [x] Analyze the pasted `agentic-rag/` ReAct loop and map its operation flow to
  the production Basic QA Handler design.
- [x] Expand the substage from Agent-loop replacement to cohesive Agent Core
  Runtime refactoring, based on current module granularity and dependency data.
- [x] Fix target ownership: model providers together, Agent design together,
  and retrieval methods under one retrieval methods directory.
- [ ] Freeze the current Agent V2 and retrieval evaluation baselines.
- [ ] Implement the AgentCoreService façade plus typed Router, Handler, ReAct,
  Tool Catalog, Harness, and search-tool contracts.
- [ ] Implement and verify the staged architecture migration.

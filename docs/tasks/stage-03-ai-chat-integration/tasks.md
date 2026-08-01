# Stage 03 任务

## 总任务

- [ ] 完成普通用户的 Assistant -> AI Proposal -> Diff Review -> Application Workflow -> Materials/Export 前端产品闭环，并通过桌面、移动和可访问性验收。

## 当前接入优先级（2026-07-19）

- [x] 建立固定开发用户身份，并在 BFF 业务数据和 Python 请求上下文中传递固定用户 ID。
- [x] 将前端单一当前申请接入 BFF `/cases`，覆盖创建、启动恢复和字段更新。
- [x] 让新建 conversation 绑定当前 BFF `caseId`，让 chat payload 始终携带该 `caseId`。
- [ ] 完成一次真实端到端 smoke：申请事实 -> BFF 合并 -> Python 回答 -> 提取事实 -> 前端待确认 proposal。
- [ ] 端到端链路稳定后，将 BFF 的结果后切片 SSE 替换为 Python 原生 streaming relay。
- [ ] streaming 验证后，将 BFF 内存 Case/Conversation 数据迁移到数据库持久化。

### 下一实施切片：Case Context Integration

- [x] 定义前端 BFF-facing `VisaCase`、create/update DTO 和 list response types。
- [x] 新增 `cases.api.ts` 并导出 create/list/get/update 方法。
- [x] 创建申请时先创建 BFF Case，并保存返回的服务端 `caseId`。
- [x] 启动时恢复/校验 BFF Case，处理不存在、服务重启和重复创建。
- [x] 只同步 title、route、location、stage、dependants 和已确认 `knownFacts`；不上传完整 workflow snapshot。
- [x] 新建 conversation 时传入当前 `caseId`。
- [x] 非流式与 SSE chat 请求统一携带当前 `caseId`。
- [x] 打开历史 conversation 时防止跨 Case 静默复用上下文。
- [x] 为 Case 创建、恢复、保存失败提供 loading、error 和 retry 状态。
- [x] 增加 BFF 聚焦测试，覆盖 Case 绑定、所有权错误和 facts replacement；前端以 build/lint 覆盖当前无测试框架的代码。
- [ ] 完成真实浏览器 smoke，并确认新事实只形成待确认 proposal，不直接覆盖正式 workflow。

## 统一 PRD

- [x] 从普通用户角度审查现有路由、页面、组件、状态和 API 数据。
- [x] 明确 Stage 03 从集成优先调整为前端用户流程优先。
- [x] 创建 `prd.md` 作为 Stage 03 产品单一事实源。
- [x] 定义目标用户、完整旅程、信息架构、页面职责和非目标。
- [x] 定义用户级 Case、Conversation、Message、Answer、Citation、Reliability、Clarification、Next Action 和 Material view model。
- [x] 定义不属于普通前端契约的 diagnostics 和传输字段。
- [x] 定义五个核心验收场景和发布判定。
- [x] 将最新核心需求细化为 `frontend-ui-design.md`。
- [x] 明确申请流程是申请信息、步骤和材料的唯一正式数据源。
- [x] 定义 AI proposal、逐项 diff、用户决策、版本和导出交互。
- [x] 将政策父子关系浏览设计为普通用户一级入口。
- [x] 完成四个核心入口的实现级布局、元素、输入操作和跨页面流程规格。

## 前端 Workstream 1：信息架构和正式流程状态

- [x] 将普通用户一级导航收敛为 Overview、Assistant、我的申请（Application Workflow）和 Policy Navigator。
- [x] 新增 `/workspace/application` 和五个流程页签，由当前 Workspace Case 提供上下文。
- [ ] 按 260px 左侧栏、页面头部、正文独立滚动的 Workspace shell 实现四入口布局。
- [ ] 移动端使用 64px 顶栏和可关闭导航抽屉，并正确恢复焦点。
- [x] 将 Policy Library 重构为基于 GOV.UK 父子链接关系的政策导航。
- [x] 将 Reliability Review 合并到每条 Assistant 回答。
- [x] 从普通用户 Workspace 移除 Operations 页面及导航。
- [x] 移除 Recent Conversations fallback 假记录。
- [x] 移除或实现 Add context、进阶、Profile、Settings、Appearance、Sign out 等无行为控件。
- [x] 清理建议问题标题、描述与实际 prompt 不一致问题。

## 前端 Workstream 2：Assistant 回答闭环

- [ ] 定义并实现用户级 `ChatMessageView` 和 `AssistantAnswerView`。
- [x] 在实际 Assistant 主路由中呈现 citations。
- [x] 在回答中呈现用户级 reliability summary 和 warnings。
- [x] 实现结构化 clarification card 和答案提交。
- [x] 实现最多 3 个可执行 next actions。
- [ ] 实现 proposed case facts 的确认、修改、不确定和删除。
- [ ] 实现 retry、edit/resend 和 helpful feedback。
- [ ] 统一 sending、streaming、completed、failed、cancelled、timeout 和 offline 状态。
- [x] 确认 Markdown sanitize 和外部 GOV.UK 链接安全行为。
- [x] 在回答中显示 workflow proposal 摘要和准确变化计数。
- [ ] 支持在 AI 消息中“展开并审核”“暂不处理”“为什么有这些变化”。
- [ ] 一般政策问答仅在用户触发“与我的申请比较”后生成 proposal。
- [x] 实现 composer 自动增高、Enter 发送、Shift+Enter 换行和输入法 composition 防误发。
- [ ] 实现历史对话区折叠、搜索、未发送输入保护和移动端 sheet。
- [ ] 仅当用户停留底部时自动跟随 streaming，否则显示“回到底部”。

## 前端 Workstream 3：Application Workflow、Diff 与 Overview

- [x] 定义并实现 `CaseWorkflowView`、`WorkflowProposalView` 和 `WorkflowChangeView`。
- [x] 实现申请信息、步骤、材料、待确认变更和版本历史页签。
- [x] 定义签证流程模板与申请字段映射的前端 view model。
- [x] 实现字段视图、申请内容草稿预览、缺失字段和模板版本展示。
- [x] 支持从 AI 回答进入“生成/更新申请内容”，并先形成待确认 proposal。
- [ ] 实现 add/update/remove/reorder/conflict 差异卡。
- [x] 实现可复用 `WorkflowProposalReview` 的对话 compact 与流程 full 两种承载方式。
- [x] 使用 `?tab=proposals&proposal=:id` 在申请流程内展开建议，不新增独立审核路由。
- [x] 对话与申请流程共享同一份 proposal 审核草稿和逐项决策。
- [x] 实现逐项接受、拒绝、编辑后接受和审核进度保存。
- [ ] 实现 `baseWorkflowVersion` 检查和 stale proposal 重新比较。
- [x] 用户确认合并后生成新正式版本，AI 不得直接覆盖。
- [x] 实现最小渐进式 Case 创建流程。
- [ ] 展示 confirmed、proposed、uncertain facts 和 missing information。
- [ ] 处理模型事实与用户已确认事实冲突。
- [x] 将 Overview 从 latest response 派生改为真实 `VisaCaseView`。
- [x] 用 Case stage、缺失信息、材料摘要和真实 next actions 替换固定状态。
- [x] 从 Overview 移除 BFF errors 和内部指标。
- [x] 按主栏首要任务/下一步、侧栏进度/待确认建议、底部最近活动实现 Overview。
- [x] Overview 所有任务和数字支持深链到准确字段、步骤、材料或 proposal。
- [ ] 实现申请信息章节导航、字段校验、保存反馈和派生影响预览。
- [ ] 实现步骤筛选、行内状态、受阻原因、键盘重排序和编辑 drawer。
- [ ] 实现版本只读查看、与当前比较和以新版本恢复。

## 前端 Workstream 4：Materials 与导出

- [x] 将 Materials 收敛为申请流程页签，并保留旧路由兼容跳转。
- [x] 用 workflow materials 驱动页面，移除固定 APPLICATION_STEPS 和 MATERIAL_GROUPS 进度。
- [x] 支持 not_started、in_progress、ready、needs_review 和 not_applicable。
- [ ] 支持材料原因、备注、citation 和分类/状态筛选。
- [ ] 支持从 Assistant next action 添加或打开材料项。
- [x] 未实现文件上传前隐藏无效上传和 OCR 能力。
- [x] 实现按当前正式版本导出申请内容数据、步骤、材料和缺失信息（当前为 JSON）。
- [x] 原始对话和待确认 AI 建议默认不进入导出正文。

## 前端 Workstream 5：政策导航

- [x] 首层展示约 12 个政策大类及直接子类数量。
- [x] 支持 breadcrumb、父节点、子节点、相关节点和 URL 状态。
- [x] 支持层级树/卡片主视图及可访问的关系辅助视图。
- [x] 支持“在 AI 中询问”“与我的申请比较”“打开 GOV.UK”。
- [x] 普通用户界面不显示 knowledge base、embedding、index 或 ingestion 术语。
- [ ] 桌面实现层级树/政策正文/上下文三栏，中屏降级双栏，移动端目录 sheet。
- [ ] 实现搜索 debounce、键盘结果导航、无结果和返回搜索结果状态。
- [ ] 关系视图实现缩放、平移、重置以及键盘可访问的树/列表等价视图。

## 前端 Workstream 6：账户、内容与质量

- [x] 实现“我的申请（申请流程）”的创建入口和单一当前申请上下文。
- [x] 确保 Overview、Assistant、我的申请和 Policy Navigator 共享同一个当前 Case。
- [x] 不建设独立“我的申请列表”或无行为申请切换器；多申请能力延期。
- [ ] 实现桌面对话历史抽屉和移动端历史页面。
- [ ] 实现隐私与数据页面及精确的数据删除确认。
- [ ] 实现帮助与安全页面。
- [ ] 实现 404、无权限、会话过期、离线、服务不可用和数据不存在状态。
- [x] 通知、Profile 和 Preferences 只有真实行为存在时才显示。
- [ ] 登录/注册采用真实行为或明确 demo/dev 状态。
- [ ] 隐藏未实现的第三方登录、忘记密码和账户操作。
- [x] 完成四入口导航文案和空状态的中英文一致性。
- [x] 移除未挂载的 `VisaAssistantRoute` 和重复 feature/view 组件。
- [ ] 完成 keyboard、focus、aria-live 和外部链接可访问性。
- [ ] 完成桌面和移动端核心流程 visual QA。

## 前端数据契约

- [ ] 将普通用户 view model 与 Agent/BFF/Python diagnostics 类型分离。
- [ ] 普通消息 intent 只包含 message、conversation、case、clarification answers 和 confirmed case changes。
- [ ] 从普通 UI 移除 top-k、Agentic/RAG mode、selectedTool、matchedRuleId、tokenUsage、retrievalCount 和 raw verdict。
- [ ] 明确 fixture 只用于开发 adapter，不允许作为正式空状态数据。

## 前端 PRD 验收门槛

- [ ] 不确定路线用户流程通过。
- [ ] Skilled Worker 澄清、引用与可靠性流程通过。
- [ ] Materials 状态、备注和来源流程通过。
- [ ] timeout/cancel/retry 恢复流程通过。
- [ ] 历史 Case 和 Conversation 恢复流程通过。
- [x] `pnpm --filter ./apps/frontend build`。
- [x] frontend lint。
- [ ] 桌面、移动和 keyboard-only 浏览器验收。

> 以下内容是原 Stage 03 跨服务集成清单，保留用于追踪已经完成或延期的技术工作。它不是当前前端产品实施顺序；如果其中的旧产品描述与 `prd.md` 冲突，以 `prd.md` 和上方前端 Workstreams 为准。

## Kickoff

- [x] 检查当前任务索引和前序阶段记录。
- [x] 检查前端 assistant state、API clients 和 chat UI 入口。
- [x] 检查 BFF chat controller、DTO、Python client 和 traffic metrics。
- [x] 检查 Python chat API 和 response schema。
- [x] 创建 Stage 03 requirements、analysis、plan 和 tasks 文档。
- [x] 确认旧 `stage-03-ai-chat-integration` 与当前分支无独立 commit，并将 `stage/03-ai-chat-integration` 设为后续标准工作分支。

## 契约

- [ ] 定义 BFF 产品 chat request 和 response contract。
- [ ] 记录 `RAGQueryResponse` 的 Python-to-BFF 字段映射。
- [ ] 决定并记录 Stage 03 是否交付 SSE streaming，或只做非流式。
- [ ] 定义前端安全的 reliability summary 字段。
- [ ] 定义 traces、token usage 和 retrieval details 的 developer diagnostics 暴露策略。
- [ ] 定义 `progress` SSE event 和 Agentic RAG 公开阶段枚举。
- [ ] 定义 Python 内部 agent lifecycle events 到 BFF progress stages 的映射。

## BFF

- [ ] 为产品 agentic path 添加 chat application service，替代 controller raw proxy。
- [ ] 添加 agentic chat request 和 normalized response 的 DTO/interfaces。
- [ ] 从 Python 保留 citations、conversation ID、clarification state 和 reliability summary。
- [ ] 将 Python timeout 和 failure responses 映射为稳定前端错误。
- [ ] 添加 success、validation、timeout、downstream failure 和 normalization 测试。
- [ ] 保持 chat endpoints 的 traffic metrics 生效。
- [ ] 仅在 streaming 决策要求时添加 `/chat/agentic/stream`。
- [ ] 在 BFF streaming relay 中处理前端连接关闭，并 abort upstream Python 请求。
- [ ] 在 metrics 中区分 completed、cancelled、timeout、client_disconnect 和 upstream_error。
- [ ] 在 BFF streaming relay 中把 Python 内部事件映射为稳定 `progress` event。
- [ ] 确保普通 chat stream 不透出 chain-of-thought、prompt、raw trace 或 provider token log。

## 前端

- [x] 将前端 API types 更新为 BFF chat contract。
- [x] 根据 streaming 决策更新 `queryVisaAssistant` 和 `streamVisaAssistant`。
- [x] 更新 chat store 的 context handling，覆盖 `conversation_id`、extracted facts、missing facts、selected route/category 和 prior intent。
- [x] 在 assistant messages 中清晰展示 citations。
- [x] 将 clarification-needed responses 渲染为正常 assistant 下一步。
- [x] 展示 reliability/evidence status，但不暴露 raw internal traces。
- [ ] 改进 failed、timeout、cancellation 和 retry states。
- [x] 用户点击停止时 abort 当前请求，保留 partial answer，并标记为 cancelled。
- [x] 确认取消后不会继续追加旧请求返回的 token 或 final response。
- [x] 在 assistant message 等待区展示当前公开进度阶段。
- [x] 确认进度 UI 只展示阶段 label，不展示模型私有思维链。
- [ ] 检查 assistant UI 文案，并修复发现的 mojibake 或编码问题。
- [ ] 验证桌面和移动端 assistant 布局。

## 前端非 Chat BFF 接入

- [x] 在 `types/api.ts` 增加 conversations、policy、monitoring、health 的 BFF-facing types。
- [x] 新增 `api/endpoints/conversations.api.ts`。
- [x] 新增 `api/endpoints/policy.api.ts`。
- [x] 新增 `api/endpoints/monitoring.api.ts`，并将旧 `metrics.api.ts` 迁移为兼容入口或删除。
- [x] 新增 `api/endpoints/health.api.ts`。
- [x] 更新 `api/index.ts` 导出新 endpoints。
- [x] 将 `OperationsView` 接入 `/bff/monitoring`、`/bff/health`、`/python/health` 和 `/policy/source-status`。
- [x] 在 `OperationsView` 增加 health cards、chat lifecycle、upstream table、recent requests、手动刷新和自动刷新状态。
- [x] 移除独立 `ConversationsView` 页面，保留 AI 问答右侧最近对话列表。
- [x] 右侧最近对话列表接入 BFF active conversation summaries。
- [x] 进入 `/workspace/assistant/:conversationId` 时加载 BFF conversation detail 和 messages。
- [x] 新建 conversation 时优先调用 BFF `POST /conversations`，并导航到 `/workspace/assistant/:conversationId`。
- [x] 明确 Zustand 只保留当前 UI/streaming optimistic state，BFF 作为历史来源。
- [x] 将 `PolicyLibraryView` 接入 policy pages、page detail、relations、graph 和 source status。
- [x] 将 `PolicyLibraryView` 从“知识库管理”文案改为“政策查看/政策结构”文案。
- [x] 为 `PolicyLibraryView` 增加 `pageId`、`category`、`view=list|graph` URL state。
- [x] 实现 citation 点击联动：有 `policyPageId` 时进入 policy page detail，否则打开 GOV.UK URL。
- [x] 确认普通用户 UI 不出现知识库创建、删除、重建索引或同步操作。

## Python

- [ ] 确认 `/api/chat/agentic` 仍兼容 BFF contract。
- [ ] 仅在 response mapping 依赖新字段时，添加或更新 API notes。
- [ ] 为 `/api/chat/agentic/stream` 设计 client disconnect、task cancellation 和 generator cleanup。
- [ ] 确认取消时释放 DB session、retrieval resources 和 provider stream；无法硬取消时记录 cost risk。
- [ ] Python streaming endpoint 输出 agent lifecycle events，供 BFF 映射为公开进度阶段。
- [ ] 确认 Python 不输出 chain-of-thought、prompt 原文或 raw provider logs。
- [ ] 运行聚焦 Python tests，或记录不可用依赖。

## 验证门槛

- [x] `pnpm --filter ./apps/frontend build`
- [x] `pnpm --filter ./apps/backend-bff build`
- [x] `pnpm --filter ./apps/frontend lint`
- [x] 相关 BFF Jest tests（2026-07-19：14 suites / 37 tests passed）
- [ ] `apps/backend-python` 下的聚焦 Python backend tests
- [ ] 通过 BFF 手动或浏览器 smoke test 一个真实 assistant question
- [ ] Metrics snapshot 确认 chat request count 和 latency 被记录
- [ ] Operations smoke：BFF/Python health、monitoring、policy source status 可显示。
- [ ] Assistant conversations smoke：右侧列表、新建、打开历史消息。
- [ ] Policy smoke：列表、详情、relations、source status、citation 跳转。

## O1 Objective Factual Accuracy Improvement

- [x] 固定 35/72 Agentic baseline，并按 output validity、source coverage 和
  false refusal 完成失败分类。
- [x] 创建 `agent-workflow-evaluation/objective-accuracy-improvement/` 阶段文档。
- [ ] 实现 evidence-bounded typed final output contract。
- [ ] 修复 gold source 已召回但 answer selection 失败的通用路径。
- [ ] 通过正常 GOV.UK ingestion 补齐缺失 source pages。
- [ ] O1 v2 达到至少 54/72 accuracy、61/72 valid output。
- [ ] 使用未参与调试的新 held-out objective set 完成最终论文复评。

## Project Identity Rename

- [x] Audit legacy `Memora` / `UKVisaCompass` identifiers across product code, configuration, packages, documentation, and local paths.
- [x] Replace product and technical identifiers with `UKImmigrationCompass` / `ukimmigrationcompass`.
- [x] Rename product asset and documentation filenames, then verify frontend, BFF, and Python configuration.
- [x] Retain `UKVisaCompass` / `ukvisacompass` for user-facing frontend branding, visual asset names, and browser-local UI state keys.
- [ ] Rename the local repository directory and update the local Git remote after the GitHub repository has been renamed.

## Application Guided Workflow

- [x] 分析现有字段、步骤、材料模型以及相互关联能力。
- [x] 建立 `application-guided-workflow/` 需求、分析、计划和任务记录。
- [x] 新增版本化 JSON 流程协议和学生签证试点模板。
- [x] 将主申请页改为按步骤填写信息并准备材料的顺序式界面。
- [x] 提供明确标注为本地试点的材料文件选择入口。
- [x] 通过 frontend lint、build 和 patch format 检查。

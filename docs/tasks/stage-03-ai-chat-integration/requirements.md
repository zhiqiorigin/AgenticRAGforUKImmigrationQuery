# Stage 03 需求

> 产品需求的单一事实源是 `prd.md`。本文档保留跨前端、BFF 和 Python 的技术集成约束；当产品范围、页面行为或用户级数据描述与 `prd.md` 冲突时，以 `prd.md` 为准。

## 产品结果

用户应能把 workspace assistant 当作核心 UK visa 政策对话入口来使用。对话体验需要足够完整，能支持真实测试：提问、收到有依据的回答、查看引用和可靠性状态、带上下文继续追问、从错误中恢复，并在信息不足时看到 assistant 的澄清问题。

Stage 03 的完整产品结果不止是回答问题。系统必须以“申请流程”作为用户正式数据源，统一管理申请信息、步骤和材料。AI 对话只能生成待确认的 workflow proposal；用户能够查看当前版本与建议版本的逐项差异，并在接受、拒绝或编辑后生成新的正式版本。

前端产品界面和交互细节以 `prd.md` 与 `frontend-ui-design.md` 为准。

四个核心入口的组件位置、输入行为、键盘操作、响应式和异常状态必须满足 `core-interface-spec.md`。

## 申请流程与界面需求

- 普通用户一级导航为 Overview、Assistant、我的申请（Application Workflow）和 Policy Navigator。
- Application Workflow 必须包含申请信息、步骤与进度、材料清单、待确认变更和版本历史。
- 系统存在对应签证路线模板时，必须能把对话中已确认的信息映射为结构化申请字段和申请内容草稿。
- 模板化草稿必须显示模板版本、已确认字段、缺失字段、字段来源和用户确认状态；未知或冲突内容不得由 AI 猜测填充。
- 申请内容草稿可以形成可导出的申请报告，但不能被表述为已经提交的 GOV.UK 正式申请表。
- AI 不得直接写入正式流程；proposal 必须记录基础流程版本。
- 差异审核必须支持新增、修改、删除、排序和冲突，并支持逐项接受、拒绝和编辑后接受。
- 差异审核不得设计成独立产品页面；必须支持在 AI 消息中快速展开，以及在 Application Workflow 的待确认变更页签中完整展开。
- 对话和申请流程中的审核必须共享同一个 proposal 决策草稿和保存状态。
- 基础版本变化后，旧 proposal 必须标记 stale 并重新比较。
- 用户手动编辑和接受 AI 建议都必须产生可追踪的新版本。
- 导出默认只使用当前正式版本，可包含模板化申请内容报告，但不默认包含原始对话或待确认建议。
- Policy Navigator 应按 GOV.UK 页面父子链接关系呈现约 12 个大类及下级政策，并支持“在 AI 中询问”和“与我的申请比较”。

## Workspace 完整性需求

- 核心四个界面之外必须提供创建申请、对话历史、隐私与数据、帮助与安全和系统异常恢复界面。
- 通知中心、个人资料和偏好设置属于 P1，但如果入口可见就必须有真实行为。
- Stage 03 默认一个 Workspace 只有一个当前申请；“我的申请”和 Application Workflow 是同一界面，不建设独立申请列表或申请切换器。
- Overview、Assistant 和 Policy Navigator 必须共享同一个当前申请上下文。
- 归档对话作为对话历史的筛选状态，不新增一级导航。
- AI 审核、材料、版本、导出和 citation 详情不得重复建设为额外一级页面。
- 文件中心、支付、专业审核、团队权限和正式提交只有真实能力存在后才显示。
- Workspace 必须区分 404、无权限、会话过期、离线、服务不可用、维护和数据不存在，不得暴露内部服务信息。

## 架构需求

1. 前端必须通过 NestJS BFF 调用 assistant chat。
2. NestJS BFF 必须调用 Python 执行 Agentic RAG。
3. Python 继续负责 RAG、route understanding、政策回答行为、citations、reflection 和 Agentic RAG diagnostics。
4. BFF 负责产品 API 稳定性、校验、响应归一化、流量指标、操作性错误映射，以及后续 user/workspace 集成。
5. 前端不应直接依赖 Python 内部字段；除非 BFF 明确把这些字段暴露为文档化的产品契约。

## Chat 契约需求

- 请求应包含 `question`，并可选包含 `conversation_id`、`top_k`、`category`、`known_facts` 和 `prior_intent`。
- 响应应包含 `question`、`answer`、`citations`、`retrieval_count`、`conversation_id` 和前端安全的 agent state summary。
- Agent state summary 应支持：
  - 是否需要澄清；
  - 检测到的 intent 和所选 route/category；
  - 已抽取事实和缺失事实；
  - 下一步澄清问题；
  - verification 或 reflection 状态；
  - evidence sufficiency；
  - 安全可暴露的 termination 或 failure reason。
- BFF 应保留更深层 diagnostics，用于内部监控或开发者模式，但不能要求每个前端组件理解 Python 内部结构。
- Streaming 必须明确决策：
  - 要么实现 BFF `/api/chat/agentic/stream` Server-Sent Events；
  - 要么本阶段移除前端 streaming-first 假设，使用非流式请求和清晰 loading 状态。

## Agent 进度展示需求

- 流式对话期间，前端应展示 Agentic RAG 的公开执行阶段，降低等待不确定性。
- 进度展示只能包含阶段状态，不展示模型私有思维链。
- BFF 应定义稳定的 `progress` SSE event，并把 Python 内部 agent events 映射为前端可理解的阶段。
- 推荐阶段包括：`queued`、`understanding_question`、`retrieving_evidence`、`reviewing_evidence`、`generating_answer`、`checking_answer`、`preparing_citations`、`completed`。
- Python 可以输出更细的内部运行事件，但 BFF 必须过滤和归一化，避免前端依赖 Python 内部节点名。
- 普通用户 UI 不展示 prompt、chain-of-thought、raw retrieval trace、reflection 内部推理或 provider 原始 token log。

## 中断与取消需求

- 前端必须支持用户主动取消正在生成的回答。
- 前端取消时应 abort 当前 HTTP/SSE 请求，并把当前 assistant message 标记为 `cancelled`，不能误标为普通失败。
- BFF 必须感知客户端断开或 abort，并停止继续向前端写入 SSE events。
- BFF 调用 Python 时必须传递可取消的请求信号；客户端断开后应尽快中断 upstream Python 请求。
- Python streaming endpoint 必须能处理连接断开、任务取消和 generator cleanup，避免 Agent 继续消耗 LLM tokens、数据库连接或检索资源。
- 非流式 fallback 也应支持 request timeout 和 abort；如果无法真正停止 Python 任务，必须在文档和 metrics 中记录这一限制。
- 取消、超时、用户主动停止和 upstream failure 必须映射为不同的前端状态，避免 UI 和 metrics 混淆。

## 前端需求

- Assistant UI 必须接入真实 BFF chat。
- 对话上下文必须从响应更新，并在后续追问时继续发送。
- Citations 必须可读，并在有 URL 时链接到 GOV.UK 来源。
- Reliability state 必须可见，但主体验中不应直接暴露 raw internal traces。
- Clarification response 应作为自然的 assistant 下一步展示，而不是泛化为错误。
- Error、timeout、cancellation 和 retry 状态必须一致、可理解。
- 用户主动停止生成时，UI 应保留已生成内容，并清楚标记该回答未完成。
- Assistant message 在等待期间应显示当前公开阶段，例如正在理解问题、正在检索证据、正在审查证据、正在生成回答、正在核查回答。
- Markdown 渲染必须继续受控且安全。
- 移动端和桌面端布局不能出现重叠或文字溢出。

## BFF 需求

- 在 `/api/chat` 下提供稳定 chat API。
- 校验请求体字段，并对非法 payload 给出可预测错误。
- 将 Python backend timeout 和 failure 映射为前端安全错误。
- 将 Python `RAGQueryResponse` 归一化为文档化 BFF 契约。
- 保留 citations 和关键 `agent_state` 字段。
- 记录 chat endpoints 的流量指标，包括请求量、错误率和延迟。
- 区分 completed、cancelled、timeout、upstream_error 和 client_disconnect 等结果，用于 metrics 和前端状态。
- 为 streaming response 输出稳定 `progress` event，映射 Python 内部 agent lifecycle。
- 保留未来 authenticated user/workspace ownership 的扩展点，即使本阶段暂不实现完整 auth。

## Python 需求

- 保持 `/api/chat/agentic` 与 BFF 集成兼容。
- 不在 Python 中加入用户管理、产品流量 dashboard 或前端专用 UI shaping。
- 保留 BFF 需要的 citation 和 `agent_state` 语义。
- Streaming 执行必须有取消清理路径；如果 Agent/LLM provider 暂不支持硬取消，至少要停止继续写出、释放数据库 session，并记录 remaining cost risk。
- Python streaming endpoint 应输出可映射的 agent lifecycle events，但不得把 chain-of-thought 作为事件数据输出。
- 继续用 Agentic RAG evaluation 和 tests 作为政策回答质量信心来源。

## 验证需求

- 前端：`pnpm --filter ./apps/frontend build`。
- BFF：`pnpm --filter ./apps/backend-bff build` 和相关 Jest tests。
- Python：聚焦的 `python -m pytest`，或记录 Stage 02 dirty work 导致无法 clean run 的 blocker。
- 集成：在服务和依赖可用时，做本地 smoke flow：frontend -> BFF -> Python Agentic RAG。

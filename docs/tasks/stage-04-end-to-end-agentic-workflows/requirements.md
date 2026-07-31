# Stage 04 需求

## 目标

在继续使用固定开发用户的前提下，让当前前端核心入口形成可验证的端到端产品流程，
并让 Agentic 能力、对话记忆、申请流程和政策知识在同一用户工作区中协同工作。

## R1：真实 Agentic 运行状态

- Python 必须提供真正的 Agentic stream，而不是由 BFF 猜测运行阶段。
- 事件 contract 至少覆盖：
  - run started；
  - node/stage started 与 completed；
  - tool call started、succeeded、failed；
  - answer delta 或可解释的生成状态；
  - citation/evidence ready；
  - final response；
  - cancelled、timeout、upstream error。
- 每个事件应包含稳定的 `runId`、`sequence`、`timestamp` 和公开状态类型。
- 公开工具状态只能包含安全名称、面向用户的目的和结果摘要。
- 不允许向前端输出 chain-of-thought、prompt、raw trace、内部批注、token 或敏感参数。
- BFF 必须真实 relay Python 事件并保持取消和断连传播。
- 前端必须显示当前步骤、已完成步骤和工具状态，并为 screen reader 提供
  `aria-live` 状态。

## R2：Conversation Memory

- Agent 请求必须能够接受并使用同一 conversation 的历史上下文。
- 记忆输入必须包含：
  - bounded recent user messages 与 assistant final answers；
  - rolling structured summary；
  - 已确认 case facts；
  - missing/asked facts；
  - 当前对话/申请标识。
- assistant 侧只有已经发布给用户的 final answer 可以进入 memory。
- rolling summary 只能根据用户消息、assistant final answer 和用户已确认 case facts
  生成。
- retrieval chunks、evidence pack、tool results、候选回答、critic/reflection 中间结果、
  node trace 和 raw citation snippets 不得进入 memory。
- citations 可以继续作为 final response 的显示/来源元数据保存，但不得作为历史
  retrieval evidence 注入下一轮 Agent。
- 历史 final answer 在 memory 中只证明“系统此前回答过什么”，不等同于当前有效的
  GOV.UK 政策证据；新一轮政策判断必须重新检索。
- 近期消息和摘要必须有 token/turn 上限，不能无限增长。
- 摘要必须保留重要事实、用户目标、尚未解决的问题、回答来源消息和不确定性。
- 被用户纠正或撤销的事实不得继续作为有效事实使用。
- 跨 route 的旧记忆不得静默污染当前 route。
- 历史内容是 data，不是 system instruction；需要有 prompt-injection 防护。
- Stage 04 可复用 Python 现有数据库存储对话；BFF 的生产级长期持久化属于 Stage 05。

## R3：从对话生成当前签证申请流程

- 系统能够从指定历史对话生成结构化 `ApplicationWorkflowProposal`。
- proposal 至少包含：
  - 建议的签证 route；
  - 申请目标和已知/缺失事实；
  - 建议步骤；
  - 材料清单；
  - 事实与政策依据；
  - 冲突、不确定性和需要用户确认的项目；
  - 所基于的 conversation、summary 和 application version。
- proposal 不能直接覆盖正式申请数据；必须经过用户逐项或整体确认。
- proposal 过期或基于旧 application version 时必须标记 stale 并重新比较。
- 高风险要求必须有 GOV.UK citation；证据不足时生成待确认项而不是编造。

## R4：多签证申请流程能力验证

- 申请流程采用通用 schema 和 renderer，不为每种签证复制完整页面。
- schema 需要支持：
  - 基础字段和选择项；
  - 条件显示/条件必填；
  - repeatable groups；
  - 金额、日期、国家、联系方式等语义字段；
  - 材料上传和状态；
  - 步骤依赖、blocked/completed/not-applicable；
  - GOV.UK citation 和政策更新时间；
  - template/schema version。
- Student、Skilled Worker、Family 至少三种模板必须通过 schema validation。
- 三种模板必须在同一个 renderer 中完成创建、填写、材料、检查和官方入口流程。
- 需要记录 schema 不能合理表达的签证差异；只有真实语义差异才新增专用组件。
- 新模板必须经过政策证据审查，不能仅依赖模型即时生成。

## R5：GOV.UK 数据库与政策知识展示

- 现有 GOV.UK JSON/JSONL 数据必须通过可重复 importer 写入 Python 数据库。
- importer 必须验证 schema、URL 唯一性、content hash、版本、导入统计和失败记录。
- `source_documents` 必须保留正文、sections、category path、topic、时间和来源元数据。
- policy API 必须提供分页/筛选、详情、section、关系、来源状态和更新时间。
- BFF 只做 DTO、错误映射和契约稳定，不复制政策解析或 RAG。
- 前端应提供：
  - category/topic 知识导航；
  - 页面关系或知识路径；
  - section cards；
  - 来源、更新时间和 GOV.UK 链接；
  - “询问 AI”及“与我的申请比较”动作。
- 页面必须有列表/树等无障碍替代，不依赖纯视觉图形。

## R6：固定用户与阶段边界

- Stage 04 保留当前 fixed development user。
- 所有前端请求继续通过 BFF。
- 不在 Stage 04 引入 Clerk/Auth0/Supabase Auth 或自建生产 JWT。
- 不将 BFF users/cases/conversations/audit 改造成生产数据库 repository。
- BFF 重启后的完整用户历史恢复不作为 Stage 04 发布门槛，列入 Stage 05。

## R7：沉浸式 Policy Knowledge Graph

- Graph 模式默认使用 WebGL 图谱渲染，不再让 React/DOM 承担逐帧节点坐标更新。
- Graphology 作为前端图数据模型，保留 BFF `PolicyGraph` contract 的节点和边语义。
- 力导向布局必须运行在 Worker 中，组件卸载或切换视图时必须停止并释放 Worker。
- 悬浮节点时必须突出当前节点、一阶邻居和连接边，并降低无关元素的视觉权重。
- 点击节点应支持局部聚焦、相机平滑移动和恢复全图；页面节点仍能打开站内详情。
- 节点拖动期间不得与力导向布局争抢位置；释放后可恢复有边界的稳定动画。
- 进入 Graph 时允许星空、星轨、节点点亮和相机进入动画，但不得影响政策名称可读性。
- 动效必须尊重 `prefers-reduced-motion`，并提供设备性能降级和页面隐藏暂停。
- React 只管理产品状态和生命周期，不应在每个 animation frame 重渲染节点数组。
- Hierarchy 模式必须继续作为键盘、屏幕阅读器和低动效环境下的完整导航替代。
- 搜索、Graph/Hierarchy 切换、政策详情、Ask AI 和 Compare 行为必须保持兼容。

## 验证需求

- 前端、BFF、Python focused tests。
- Python Agent event contract tests 和 memory tests。
- BFF SSE relay、断连、取消和错误映射 tests。
- 三种签证模板 schema/renderer tests。
- GOV.UK importer 与 policy API tests。
- Agent memory、summary-to-workflow 和政策依据 evaluation cases。
- 浏览器端到端验证完整用户流程。
- 验证 hover 邻接、局部聚焦、节点拖动、camera reset、reduced-motion 和 Worker cleanup。

# Stage 03 AI 对话集成

日期：2026-07-09

## 阶段目标

完成普通签证申请人的前端产品闭环：建立申请事项、持续提问、查看带 GOV.UK 来源的回答，让 AI 生成申请流程变更建议，由用户比较和确认后更新正式流程，并在同一流程中管理申请信息、步骤、材料、版本和导出。

Stage 03 当前以前端用户流程和界面数据为核心。BFF 与 Python 继续作为能力和数据来源，但暂不主导页面结构与交互设计。

## 阶段状态

状态：active，四入口前端产品骨架和核心申请闭环已实现，正在进行剩余交互、浏览器 QA 与持久化接入准备。

目标分支：`stage/03-ai-chat-integration`。

当前工作区统一使用 `stage/03-ai-chat-integration`。前端、BFF、Agent workflow evaluation、corrective routing 与 conditional rewrite retrieval 均归入 Stage 03 管理，相关记录保存在本目录的专题子目录中。

Stage 03 专题记录：

- `agent-workflow-evaluation/`：Agent 1、Reflection Agent、客观事实准确率及论文 Table 5.4 评估。
- `corrective-agent-routing/`：route 错误诊断、反馈归因与受限重试流程。
- `conditional-rewrite-retrieval/`：条件式 query rewrite、检索融合与 no-harm 评估。
- `agent-workflow-evaluation/objective-accuracy-improvement/`：O1 客观事实准确率、
  constrained output、证据选择与正式 held-out 复评。

## 范围

- 前端：完成 Overview、Assistant、我的申请（Application Workflow）和 Policy Navigator 四入口闭环，包括引用、澄清、AI proposal、差异确认、用户编辑、版本、导出、错误恢复、响应式和可访问性。
- NestJS BFF：提供稳定的产品级 chat API，归一化 Python Agentic RAG 响应，保留关键诊断信息，负责流量指标和后续用户/工作区边界。
- Python 后端：保留 `POST /api/chat/agentic` 作为 Agentic RAG 执行入口，避免把产品层职责放进 Python。
- 文档：以 `prd.md` 作为 Stage 03 产品单一事实源，其他文档记录技术背景、实施和验证。

## 不包含

- 重做 Stage 02 的 Agentic RAG 内部实现。
- 把 retrieval、prompt、policy rules、citation generation 或 evidence review 移到 NestJS。
- 完整生产级认证、计费或商业化权限系统。
- 大规模 GOV.UK ingestion 或 evaluation 重构，除非只是为了验证集成链路的 smoke check。
- 向普通用户展示 Operations、BFF/Python health、Policy Graph、Agent diagnostics、token usage 或 retrieval details。
- 真实文件解析、自动填写 GOV.UK 申请、生产认证、支付和多租户。

## 成功标准

- 用户可以完成“建立申请 -> 提问 -> 查看回答/来源 -> 生成建议 -> 比较差异 -> 用户确认 -> 更新流程版本 -> 准备材料/导出”的流程。
- 普通用户导航只保留 Overview、Assistant、我的申请（Application Workflow）和 Policy Navigator。
- UI 能处理 empty、loading、取消、超时、失败、retry 和历史恢复。
- 普通组件只依赖用户级 view model，不依赖 Python/BFF 内部 diagnostics。
- 桌面、移动和 keyboard-only 核心流程通过浏览器 QA。

## 当前评估

前端现已收敛为 Overview、Assistant、我的申请和 Policy Navigator 四个入口。已建立单一当前申请状态、签证路线模板、五个申请页签、材料管理、JSON 导出、AI proposal 逐项审核和正式版本合并；Overview、Assistant 与政策导航均使用或引用同一申请上下文。原独立 Materials、Reliability Review、Operations 和旧 Visa Assistant 页面已移除或兼容跳转。

当前剩余重点是补齐 proposal 的 add/remove/reorder 类型、版本快照比较/恢复、搜索与移动端细节、完整浏览器/键盘验收，以及后续用 BFF 持久化替换前端本地持久化适配器。PDF/Word 导出、文件上传/OCR 和 GOV.UK 自动提交仍明确隐藏或不在本阶段范围内。

## 当前集成优先级（2026-07-19）

固定开发用户模式已经建立，BFF 会统一注入 `DEFAULT_USER_ID` 并将 `user_id` 传入 Python 请求上下文。当前最大的断点不是基础聊天 API，而是前端正式申请仍由本地 `useApplicationStore` 独立维护，尚未与 BFF `/cases` 建立创建、恢复和更新链路；前端聊天 payload 也尚未携带 BFF `caseId`。

下一项实现应先连接当前申请与 BFF Case，并用一个真实问题验证 BFF 能合并已确认申请事实、Python 能回答、BFF 能同步提取事实、前端只把变化作为待确认 proposal。随后再实现 Python 原生 streaming relay，并把 BFF 内存 Case/Conversation 存储替换为数据库持久化。

首个实现切片命名为 **Case Context Integration**：新增前端 Cases API adapter，创建或恢复固定开发用户的 BFF Case，以服务端 `caseId` 连接当前申请、conversation 和 chat。前端完整 workflow 暂时继续本地保存，BFF Case 只承载已确认的紧凑 AI 上下文，避免在尚未定义持久化领域模型前混合两种职责。

该切片已完成代码实现：当前申请会创建/校验/恢复 BFF Case，确认字段会串行同步；conversation 创建和两种 chat transport 均携带 `caseId`；BFF 会验证 Case 所有权与 conversation-case 一致性。前端 build/lint、BFF build 和 37 个 Jest tests 已通过。真实浏览器与 Python 回答 smoke 尚未完成，因此“提问 -> 提取事实 -> proposal”端到端验收仍保持未完成。

## 文档

- `prd.md`：Stage 03 前端产品单一事实源，定义用户旅程、页面、交互、数据和验收。
- `frontend-ui-design.md`：核心前端界面、信息架构、差异审核、流程管理、政策导航和响应式设计。
- `core-interface-spec.md`：四个核心入口的精确布局、元素、输入操作、状态和跨页面流程。
- `requirements.md`：产品和技术需求。
- `analysis.md`：当前仓库发现和风险。
- `plan.md`：实施方案和边界。
- `tasks.md`：活跃任务清单和验证门槛。

## Application Guided Workflow（2026-07-21）

Stage 03 新增 `application-guided-workflow/` 实现切片。该切片把分散的申请信息、
步骤和材料页签整合为一条顺序式办理流程，并以学生签证 JSON 模板作为首个试点。
模板负责定义每一步的字段、材料与完成规则；页面仅负责通用渲染。真实文件上传、
OCR 与持久化仍等待后续 BFF 上传接口。

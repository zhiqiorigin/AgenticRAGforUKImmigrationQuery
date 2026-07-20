# Stage 03 前端产品体验统一 PRD

版本：1.1  
日期：2026-07-19  
状态：Active / implementation baseline  
产品：UKVisaCompass（仓库技术标识：UKImmigrationCompass）

## 1. 文档目的

本文档是 Stage 03 前端产品范围、用户流程、页面职责、交互行为、界面数据和验收标准的单一事实源（Single Source of Truth）。

Stage 03 的产品决策、前端任务拆分和验收应优先依据本文档。现有 `requirements.md`、`analysis.md`、`plan.md` 和各模块 implementation 文档继续保留，用于记录技术背景、历史实现和集成边界；当其产品描述与本文档冲突时，以本文档为准。

本 PRD 先定义用户真正需要的前端体验。BFF、Python streaming、数据库、认证供应商和部署方案暂不决定页面结构，只作为未来的数据来源和集成约束。

`frontend-ui-design.md` 是本 PRD 的界面与交互细化设计。它定义申请流程、AI 变更建议、差异确认、版本、导出和政策层级导航；如旧版 My Case / Materials 描述与该设计冲突，以 `frontend-ui-design.md` 为准。

`core-interface-spec.md` 进一步定义概览、AI 助手、我的申请和政策导航四个核心入口的区域摆放、用户输入、键盘操作、状态反馈和跨页流程，作为前端实现及浏览器验收依据。

## 2. 产品背景

UKVisaCompass 是面向英国签证和移民政策理解、申请准备与证据检查的 AI 助手。它帮助用户：

- 理解 GOV.UK 政策和签证要求；
- 判断还需要补充哪些个人信息；
- 获取带来源的政策回答；
- 形成与个人情况相关的下一步；
- 管理申请事实、准备事项和材料清单；
- 在后续访问中继续同一申请事项。

产品不替代持牌移民顾问或律师，不应把 AI 回答呈现为官方决定或法律意见。

## 3. Stage 03 核心目标

Stage 03 必须让普通申请人完成以下闭环：

1. 理解产品能做什么以及不能做什么；
2. 建立一个最小签证申请事项，或先匿名提问；
3. 在 Assistant 中提出政策或申请问题；
4. 回答系统提出的澄清问题；
5. 获得清晰、带 GOV.UK 来源和可靠性说明的回答；
6. 查看 AI 基于对话提出的申请流程变更；
7. 比较当前正式流程与 AI 建议，逐项接受、拒绝或修改；
8. 在统一申请流程中管理申请信息、步骤和材料；
9. 查看版本历史并导出当前正式申请准备包；
10. 稍后返回并继续同一申请事项或对话；
11. 在失败、超时、取消或数据为空时知道如何继续。

核心产品链路：

```text
进入产品
  -> 直接提问或建立申请事项
  -> Assistant 提问
  -> 必要时补充澄清信息
  -> 查看回答、来源与可靠性
  -> 生成申请流程变更建议
  -> 比较差异并由用户确认
  -> 更新正式申请流程版本
  -> 管理步骤、材料并导出
```

## 4. 成功定义

### 4.1 用户成功

用户完成一次核心流程后，应能够回答：

- 系统对我的问题给出了什么结论？
- 这个结论依据哪些 GOV.UK 来源？
- 哪些部分可靠，哪些部分仍不确定？
- 系统理解了我的哪些个人情况？
- 我还缺少哪些信息？
- 我下一步应该做什么？
- 我需要准备哪些材料？

### 4.2 Stage 03 产品成功

- 普通用户一级导航不出现 BFF、Python、RAG、Agent、token、route traffic 等内部术语；
- Assistant 主界面直接呈现回答、引用、可靠性、澄清和下一步；
- 申请流程是申请信息、步骤和材料的唯一正式数据源；
- 对话内容能够按签证路线模板抽取为结构化申请字段和申请内容草稿，且必须经过用户确认；
- AI 只能创建待确认 proposal，不能直接修改正式流程；
- 用户能够逐项比较、接受、拒绝或编辑 AI 建议；
- 每次确认或手动变更形成可追踪的新版本；
- Materials 是申请流程中的可操作清单，不是独立事实源或固定演示数据；
- 用户可以按正式版本导出申请准备包；
- 不可用功能不以可点击按钮或虚假数据假装已经可用；
- 桌面和移动端均可完成核心流程；
- 所有关键操作具备 loading、empty、success、error 和 retry 状态；
- 前端只依赖面向用户的 view model，不要求组件理解后端内部 AgentState。

## 5. 非目标

以下不属于本阶段前端核心交付：

- 生产级认证、支付、订阅和权限系统；
- 团队工作区、多租户和组织管理；
- 完整文件解析、病毒扫描和材料 OCR；
- 自动填写或提交 GOV.UK 正式申请；
- 向普通用户开放实体知识图谱、Knowledge Base 管理或数据导入；
- 向普通用户展示 Operations、BFF health、Python health、trace 或 token usage；
- 让用户选择 Agentic、RAG、模型、top-k 或知识库；
- 以固定百分比分数暗示法律结论的确定性；
- 重新设计 Python Agentic RAG 内部工作流。

## 6. 目标用户

### 6.1 探索型用户

尚不确定应该申请哪条签证路线，希望描述目标和背景后获得方向。

核心需求：路线探索、缺失信息、适用条件、下一步。

### 6.2 明确路线用户

已经知道目标路线，例如 Student、Skilled Worker 或 Family Visa，希望核对资格、费用、材料或流程。

核心需求：准确回答、适用条件、GOV.UK 来源、个性化清单。

### 6.3 申请准备用户

已经进入材料准备阶段，需要持续跟踪信息、证据、费用、截止时间和下一步。

核心需求：申请事项、材料状态、历史对话、进度恢复。

### 6.4 风险敏感用户

担心 AI 提供错误、过期或不适用的信息，需要知道回答依据和限制。

核心需求：可检查引用、更新时间、可靠性摘要、明确不确定项和专业帮助提示。

## 7. 产品原则

1. **任务优先**：界面围绕“回答、澄清、事实、来源、下一步、材料”组织。
2. **渐进收集**：只在当前判断需要时询问个人信息，不使用一次性超长表单。
3. **证据可见**：重要政策结论应能关联到可检查的 GOV.UK 来源。
4. **不确定性可理解**：使用普通语言解释信息不足和证据限制，不展示内部评分或 trace。
5. **事实由用户确认**：模型抽取的事实先进入 proposed 状态。
6. **不伪造完成度**：模拟数据、固定进度和无效按钮不能出现在正式用户路径。
7. **上下文有边界**：用户可以查看、修改和清除系统保存的申请信息。
8. **安全表述**：回答不能看起来像官方决定或法律意见。
9. **响应式与可访问**：键盘、屏幕阅读器和移动端不是后置补丁。
10. **流程是正式数据源**：Overview、Assistant 和导出都读取同一个已确认流程版本。
11. **AI 只提议**：AI 生成的字段、步骤、材料和删除建议在用户确认前不生效。
12. **变更可追溯**：每次合并记录基础版本、来源、用户决策和新版本。

## 8. 信息架构

### 8.1 Public 区域

- 首页 `/`
- 服务说明 `/services`
- 产品能力与限制 `/evaluation`
- 示例场景 `/cases`
- 关于 `/about`
- 登录 `/login`
- 注册 `/register`

### 8.2 普通用户 Workspace 一级导航

| 导航 | 推荐路由 | 用户目标 |
| --- | --- | --- |
| 首页 | `/workspace/overview` | 查看当前申请摘要、缺失信息和下一步 |
| 咨询助手 | `/workspace/assistant` | 提问、澄清、查看回答和来源 |
| 我的申请（申请流程） | `/workspace/application` | 管理用户当前正式申请的信息、模板化内容、步骤、材料、变更、版本和导出 |
| 政策导航 | `/workspace/policies` | 按 GOV.UK 父子链接关系浏览政策并与当前申请比较 |

### 8.3 从普通用户导航移除

- 旧 `Policy Library`：重构为面向普通用户的“政策导航”，不展示知识库或 ingestion 术语；
- `Reliability Review`：合并到每条 Assistant 答案；
- `Operations`：仅允许开发/运维模式访问；
- Agentic/RAG mode：普通用户不可见；
- 未实现的 Profile、Settings、Appearance、Sign out：实现前隐藏或明确 disabled reason。

### 8.4 开发诊断区域

现有 `/workspace/operations` 和详细 policy source 页面可以保留为开发工具，但必须满足至少一种隔离方式：

- 仅开发环境注册路由；
- feature flag；
- 明确的内部角色权限。

这些页面不计入普通用户 Stage 03 验收。

### 8.5 Workspace 完整性界面

核心四个一级界面之外，Workspace 还需要以下支撑界面，但不增加一级导航：

- 创建申请流程；
- 桌面抽屉/移动页面形式的对话历史；
- 通知中心；
- 个人资料、偏好设置、隐私与数据；
- 帮助与安全；
- 归档筛选；
- 404、无权限、会话过期、离线、服务不可用、维护和数据不存在状态。

详细路由、入口、优先级和界面职责见 `frontend-ui-design.md` 第 3.3 节及第 11A–11E 节。

Stage 03 中“我的申请”与“申请流程”是同一个核心界面。默认一个 Workspace 只有一个当前申请，不建设独立申请列表或申请切换器。

## 9. 完整用户旅程

### 9.1 首次访问与开始

#### 目标

让用户在不了解系统结构的情况下快速开始，同时理解产品边界。

#### 页面元素

- 一句话价值说明；
- “直接咨询问题”主按钮；
- “建立我的申请计划”次按钮；
- GOV.UK 来源与可靠性说明；
- 非法律意见提示；
- 隐私和数据使用的准确说明；
- 登录/注册入口，但不阻止匿名首次体验。

#### 用户操作

- 直接进入 Assistant；
- 开始创建 Case；
- 登录后恢复已有 Case；
- 查看产品限制。

#### 验收

- 主 CTA 必须有真实目标路由；
- 不显示无法兑现的上传、自动申请或专家咨询承诺；
- 匿名与登录用户的能力差异清晰。

### 9.2 创建申请事项

#### 最小首次信息

- 申请目标：工作、学习、家庭、访问、定居、其他、不确定；
- 当前所在国家；
- 国籍；
- 是否已经在英国；
- 当前英国身份（仅在适用时显示）；
- 目标时间；
- 是否有同行家属。

#### 交互规则

- 每一步只询问一组相关信息；
- 所有非必要字段允许“暂时不知道”或跳过；
- 用户可返回修改；
- 保存前展示摘要；
- 创建完成后进入 Overview 或 Assistant；
- 不根据一次选择直接宣称用户“符合资格”。

### 9.3 Overview

#### 页面目的

回答“我现在在哪里、缺什么、下一步做什么”。

#### 必须元素

- 当前 Case 名称和目标路线；
- 当前阶段：探索、准备、待检查、可提交、已提交；
- 已确认事实摘要；
- 缺失信息数量及入口；
- 材料准备摘要；
- 最近一次 Assistant 对话；
- 3 个以内的优先下一步；
- “继续咨询”主按钮；
- “更新申请信息”和“查看材料清单”次操作。

#### 不应出现

- BFF errors；
- retrieval count；
- Python/BFF health；
- 固定 passport decoration 代替真实状态；
- 与 Case 无关的固定 Next Actions。

### 9.4 Assistant 空状态

#### 必须元素

- 当前 Case 简短上下文，例如“Skilled Worker · 当前在中国”；
- 一个清晰的问题输入框；
- 4 个以内、与 Case 状态匹配的建议问题；
- “新建对话”和“最近对话”；
- 对回答来源和限制的简短说明。

#### 建议问题示例

- 我适合哪种英国签证？
- 我是否满足 Skilled Worker Visa 的主要条件？
- 我还缺少哪些关键信息？
- 我需要准备哪些材料？
- 我的费用和 IHS 大约是多少？

建议标题、可见问题和实际提交文本必须一致。

### 9.5 Assistant 提问与生成

#### 用户操作

- 输入并发送；
- Enter 发送、Shift+Enter 换行；
- 停止生成；
- 复制回答；
- 重试失败问题；
- 编辑上一问题并重新发送；
- 标记有帮助/没有帮助；
- 打开来源；
- 执行下一步；
- 新建、打开、重命名和归档对话。

#### 生成状态

前端最多展示以下公开状态：

- 正在理解问题；
- 正在查找 GOV.UK 信息；
- 正在核对适用条件；
- 正在整理回答；
- 正在准备来源。

不得展示：内部节点名、tool 名称、prompt、reflection 原文、chain-of-thought、token 或 raw trace。

### 9.6 澄清流程

#### 触发

当缺失信息会显著改变资格、费用、材料或流程回答时，Assistant 应先澄清。

#### 展示形式

- 普通对话问题；或
- 结构化澄清卡片。

支持字段：

- boolean；
- single select；
- date；
- amount；
- country；
- short text；
- unknown。

#### 交互规则

- 解释为什么需要该信息；
- 用户可以选择“不知道”；
- 提交前可修改；
- 提交后明确显示“已用于本次回答”；
- 重要事实作为 proposed case update 等待确认。

### 9.7 最终回答结构

每条完成的 Assistant 回答按以下顺序展示：

1. **直接回答**：先给用户可理解的结论；
2. **适用条件**：说明结论依赖哪些个人情况；
3. **仍需确认**：列出会改变结论的信息；
4. **GOV.UK 来源**：提供标题、章节、摘要和链接；
5. **可靠性说明**：supported、partially supported 或 insufficient；
6. **下一步**：最多 3 个明确行动；
7. **流程变更建议**：仅当本轮产生会影响正式申请流程的 proposal 时出现；
8. **非法律意见提示**：风险较高问题时增强显示。

### 9.8 Citation 交互

#### Citation 卡片必须展示

- GOV.UK 页面标题；
- 相关章节或主题；
- 与答案相关的短摘要；
- 打开 GOV.UK 操作。

#### 行为

- 点击 citation 可打开来源详情抽屉；
- 抽屉提供“打开 GOV.UK 原文”；
- 外部链接在新标签打开；
- 链接为空时禁用并解释原因；
- 不向用户显示 embedding score 或内部 source ID。

来源详情可以复用政策导航的数据和组件，但不能要求普通用户理解 page graph、knowledge base version 或 source ingestion 状态。

### 9.9 Reliability 交互

#### 用户级状态

| 状态 | 用户文案含义 |
| --- | --- |
| `supported` | 主要结论有相关 GOV.UK 来源支持 |
| `partially_supported` | 部分结论有来源，但仍缺个人信息或证据 |
| `insufficient` | 当前信息不足，不能给出可靠结论 |

#### 展示要求

- 使用文字而不是只使用颜色；
- 说明导致状态的主要原因；
- 提供“补充信息”或“查看来源”操作；
- 不展示固定 92/100 等伪精确评分；
- 不展示 critic verdict、reflection verdict 或 unsupported claim 的内部原始字符串。

### 9.10 申请信息与流程变更确认

#### 状态

- `proposed`：系统从对话中推断，属于待审核 proposal，尚未进入正式流程；
- `confirmed`：用户确认；
- `uncertain`：用户不确定；
- `removed`：用户明确删除，不再用于后续回答。

#### 用户操作

- 接受或拒绝单条建议；
- 编辑后接受；
- 保存审核进度；
- 修改值；
- 标记不确定；
- 删除；
- 查看事实来自哪次对话；
- 清除当前 Case 上下文。

#### 规则

- 模型抽取不得直接覆盖正式流程中的 confirmed fact；
- 冲突值必须提示用户选择；
- proposal 必须记录 `baseWorkflowVersion`；基础版本变化后不得直接合并；
- 接受建议后生成新的正式流程版本；
- 敏感事实不得在无上下文的 Overview 中完整暴露；
- JSON 不得直接展示给普通用户。

### 9.11 申请流程中的 Materials

#### 页面目的

把政策回答转化为可执行的材料准备清单。Materials 是申请流程的一个页签，与申请信息、步骤、版本和 AI proposal 共用同一正式数据源，不再独立维护另一套申请状态。

#### 材料状态

- `not_started`；
- `in_progress`；
- `ready`；
- `needs_review`；
- `not_applicable`。

#### 每个材料项

- 名称；
- 分类；
- required / conditional；
- 为什么需要；
- 当前状态；
- 用户备注；
- 相关 GOV.UK citation；
- 最近更新时间。

#### 用户操作

- 修改状态；
- 查看要求和来源；
- 添加或修改备注；
- 标记不适用；
- 从 Assistant 下一步添加；
- 按状态和分类筛选。

Stage 03 可以暂不上传真实文件。如果上传未实现，页面必须命名为“材料准备清单”，不能显示不可用的上传和导出按钮。

### 9.12 历史对话

#### 列表字段

- title；
- updatedAt；
- messageCount；
- 关联 Case；
- status：active / archived。

#### 用户操作

- 新建；
- 打开；
- 重命名；
- 归档；
- 空状态下开始首次对话。

禁止使用 fallback 假对话填充空状态。服务不可用时应展示真实错误和重试入口。

### 9.13 登录、注册和账户

#### Stage 03 允许方案

如果生产认证尚未实现，可以使用明确标注的 demo/dev session，但不能让登录、注册、Google、Apple、忘记密码或 Sign out 看起来已经可用。

#### 表单要求

- 客户端字段校验；
- 显示/隐藏密码可用；
- loading、success、error；
- 服务条款和隐私政策指向真实页面；
- 登录成功后返回原目标路由；
- 未实现的第三方登录隐藏。

## 10. 前端交互状态标准

每个异步功能都必须显式处理：

| 状态 | 界面要求 |
| --- | --- |
| idle | 显示可执行的主操作 |
| loading | 保留布局稳定，说明正在进行什么 |
| empty | 解释为什么为空并提供开始操作 |
| success | 显示结果或轻量确认，不打断流程 |
| error | 使用用户语言说明失败，保留已输入内容 |
| retry | 提供明确重试，避免重复提交 |
| cancelled | 区分用户停止和系统失败，保留 partial answer |
| timeout | 说明等待超时，可重试或稍后继续 |
| offline | 提示网络问题，不伪装为无数据 |

### 10.1 错误文案原则

- 不显示 stack、HTTP status、Python 或 BFF 内部错误；
- 告诉用户哪些内容已经保存；
- 告诉用户可以采取什么行动；
- 同一错误只在一个主要位置展示，避免 banner 和 message 重复。

## 11. 普通用户前端数据模型

以下是组件应依赖的 view model。字段命名表达用户语义，不表达具体后端实现。

### 11.1 VisaCaseView

```ts
type VisaCaseStage =
  | 'exploring'
  | 'preparing'
  | 'needs_review'
  | 'ready'
  | 'submitted'

type VisaCaseView = {
  id: string
  title: string
  targetRoute?: {
    slug: string
    label: string
    status: 'exploring' | 'selected' | 'confirmed'
  }
  stage: VisaCaseStage
  facts: CaseFactView[]
  missingInformation: MissingInformationView[]
  nextActions: NextActionView[]
  materialSummary: {
    total: number
    ready: number
    needsReview: number
  }
  createdAt: string
  updatedAt: string
}
```

### 11.2 CaseFactView

```ts
type CaseFactView = {
  key: string
  label: string
  value: string | number | boolean | string[]
  displayValue: string
  status: 'proposed' | 'confirmed' | 'uncertain'
  source: 'user' | 'conversation'
  sourceMessageId?: string
  updatedAt: string
}
```

### 11.3 ConversationView

```ts
type ConversationView = {
  id: string
  caseId?: string
  title: string
  status: 'active' | 'archived'
  messageCount: number
  createdAt: string
  updatedAt: string
}
```

### 11.4 ChatMessageView

```ts
type ChatMessageView = {
  id: string
  role: 'user' | 'assistant'
  content: string
  status: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  progress?: PublicProgressView
  answer?: AssistantAnswerView
  error?: UserFacingErrorView
  createdAt: string
}
```

### 11.5 AssistantAnswerView

```ts
type AssistantAnswerView = {
  content: string
  citations: CitationView[]
  clarification?: ClarificationView
  reliability: ReliabilityView
  nextActions: NextActionView[]
  proposedCaseUpdates: CaseFactView[]
}
```

### 11.6 CitationView

```ts
type CitationView = {
  id: string
  title: string
  url: string
  source: 'GOV.UK'
  section?: string
  snippet?: string
  lastUpdatedAt?: string
}
```

### 11.7 ReliabilityView

```ts
type ReliabilityView = {
  level: 'supported' | 'partially_supported' | 'insufficient'
  summary: string
  warnings: string[]
  checkedAt?: string
}
```

### 11.8 ClarificationView

```ts
type ClarificationView = {
  message: string
  fields: Array<{
    key: string
    label: string
    reason?: string
    type: 'text' | 'number' | 'date' | 'boolean' | 'select' | 'country'
    options?: Array<{ value: string; label: string }>
    allowUnknown: boolean
  }>
}
```

### 11.9 NextActionView

```ts
type NextActionView = {
  id: string
  label: string
  description?: string
  actionType:
    | 'ask_follow_up'
    | 'update_case'
    | 'open_source'
    | 'open_materials'
    | 'seek_professional_help'
  target?: string
}
```

### 11.10 MaterialItemView

```ts
type MaterialItemView = {
  id: string
  caseId: string
  title: string
  category: string
  requirement: 'required' | 'conditional'
  reason: string
  status:
    | 'not_started'
    | 'in_progress'
    | 'ready'
    | 'needs_review'
    | 'not_applicable'
  note?: string
  citations: CitationView[]
  updatedAt: string
}
```

## 12. 最小交互数据契约

本节定义前端需要表达的用户动作，不规定 BFF 或 Python 的最终实现。

### 12.1 发送消息

```ts
type SendMessageIntent = {
  clientMessageId: string
  conversationId: string
  caseId?: string
  message: string
  clarificationAnswers?: Record<string, unknown>
  confirmedCaseChanges?: Array<{
    key: string
    value: unknown
  }>
}
```

### 12.2 Case 操作

```ts
type CaseInteractionIntent =
  | { type: 'create_case'; input: Record<string, unknown> }
  | { type: 'confirm_fact'; caseId: string; key: string }
  | { type: 'update_fact'; caseId: string; key: string; value: unknown }
  | { type: 'mark_fact_uncertain'; caseId: string; key: string }
  | { type: 'remove_fact'; caseId: string; key: string }
```

### 12.3 Materials 操作

```ts
type MaterialInteractionIntent =
  | { type: 'change_status'; itemId: string; status: MaterialItemView['status'] }
  | { type: 'update_note'; itemId: string; note: string }
  | { type: 'mark_not_applicable'; itemId: string }
  | { type: 'open_source'; itemId: string; citationId: string }
```

## 13. 不属于普通前端契约的数据

以下字段可以存在于后端或开发诊断模型，但普通用户组件不得依赖：

- `top_k`；
- `knowledgeBaseId`；
- `pythonConversationId`；
- raw `userId` ownership fields；
- `selectedTool`；
- `matchedRuleId`；
- `retrievalCount`；
- embedding/citation score；
- `tokenUsage`；
- `retryCount` 和 `revisionCount`；
- critic/reflection/evidence gate raw verdict；
- termination/failure internal stage；
- prompt、system prompt、chain-of-thought、tool calls、raw trace；
- BFF/Python health、route traffic 和 upstream latency。

前端可以在开发构建中保留独立 diagnostics 类型，但必须与普通用户 view model 分离。

### 13.1 不应由普通消息表单决定的数据

普通用户发送问题时不应选择或传入：

- Agentic/RAG 模式；
- top-k；
- category routing hint；
- prior intent；
- 完整 known facts；
- knowledge base；
- model/provider。

前端只提交用户新输入、显式澄清答案和用户确认的 Case 变更。上下文的存储与组合方式留给后续集成契约决定。

## 14. 内容与语言规范

- 同一页面默认使用一种主语言；
- 中英文切换必须覆盖导航、按钮、状态、空状态和错误，不只翻译部分标题；
- 技术字段必须转成用户文案；
- 费用、资格和政策规则避免使用“保证”“一定”“官方确认”；
- 高风险结论应包含“请核对 GOV.UK 原文或寻求专业意见”；
- 隐私文案必须与真实存储和日志行为一致，不能只写装饰性承诺；
- 建议问题的标题、描述和实际发送内容必须一致。

## 15. 可访问性要求

- 所有操作可由键盘完成；
- icon-only button 必须有准确 accessible name；
- 抽屉、菜单和移动导航支持 Escape、焦点进入和焦点返回；
- loading/progress 使用适当 `aria-live`，但避免重复播报每个 token；
- reliability 不仅依赖颜色；
- 表单错误与字段建立关联；
- 外部链接明确说明会打开新标签；
- 触控目标至少满足常见移动端尺寸；
- 长回答、URL、材料名和 citation snippet 不得造成横向溢出。

## 16. 响应式要求

### 桌面端

- Assistant 主区域优先保证回答宽度；
- 最近对话可折叠；
- citations/reliability 使用消息内区域或可打开抽屉；
- 不同时常驻两个竞争阅读焦点的侧栏。

### 移动端

- Workspace 导航使用可关闭抽屉；
- 最近对话作为独立抽屉或页面；
- Composer 始终可访问且不遮挡最后一条消息；
- citation、clarification 和 fact confirmation 使用单列布局；
- 键盘弹出后输入框和发送/停止按钮仍可用。

## 17. 当前实现差距

### P0：阻断核心价值

- 当前 Assistant 主路由未挂载现有 citations/reliability InsightPanel；
- 消息本身没有回答级 citations、reliability、clarification 和 next actions；
- Materials 为静态常量，无法操作；
- Overview 使用 latest response 模拟 Case，而不是真实 Case view model；
- 普通导航包含 Operations 和内部 Policy/Review 页面；
- 登录、注册和账户菜单含有无行为控件；
- 空对话使用 fallback 假历史记录。

### P1：核心流程不完整

- 没有结构化澄清卡片；
- 没有 proposed fact 确认；
- 没有 answer retry、edit/resend 和 feedback；
- 失败、超时和取消后的恢复路径不完整；
- Case 缺少用户可编辑页面；
- Assistant 下一步不能联动 Materials。

### P2：一致性和质量

- 中英文混用；
- 当前存在未挂载的旧 VisaAssistantRoute 和重复组件；
- 移动端和焦点行为尚未系统验收；
- 无前端用户流程自动化测试基线。

## 18. 实施优先级

详细界面和实施顺序见 `frontend-ui-design.md` 第 15 节。

### Workstream 1：产品骨架与正式流程状态

- 一级导航收敛为 Overview、Assistant、我的申请（Application Workflow）和 Policy Navigator；
- 定义 `CaseWorkflowView`，让申请信息、步骤和材料共用一个正式版本；
- 新增申请流程页面和五个页签；
- 移除固定流程、固定材料进度、fallback 假数据和无效按钮；
- 隔离 Operations 和内部 Review。

### Workstream 2：Assistant 与 AI proposal

- 完成 citation、reliability、clarification、next actions 和错误恢复；
- 定义 `WorkflowProposalView` 和 `WorkflowChangeView`；
- 在回答中显示建议摘要，不直接应用；
- 实现 add、update、remove、reorder 和 conflict 差异审核；
- 用户确认后生成新版本，并阻止 stale proposal 合并。

### Workstream 3：流程编辑、版本与导出

- 支持申请信息、模板化申请内容草稿、步骤和材料的用户编辑；
- 对话抽取必须映射到受版本控制的签证模板字段，未知字段不得猜测填充；
- 用户手动修改派生内容前显示影响预览；
- 实现版本历史、版本比较和以新版本方式恢复；
- 默认导出当前正式版本，不混入原始对话和待确认建议。

### Workstream 4：政策导航

- 首层展示约 12 个 GOV.UK 政策大类；
- 支持 breadcrumb、父子节点、相关节点和政策内容；
- 提供“在 AI 中询问”和“与我的申请比较”；
- 关系图是辅助视图，必须提供可访问的层级等价视图。

### Workstream 5：产品质量

- 完成 i18n、accessibility、responsive 和浏览器 QA；
- 登录/注册采用真实行为或明确 demo 状态；
- 删除或归档未挂载重复实现；
- 补充核心用户流程测试。

## 19. 验收场景

### 场景 A：从对话创建并更新流程

1. 用户描述学生签证目标并回答必要澄清；
2. AI 给出带 GOV.UK 来源的回答并生成流程初稿；
3. 用户审核后确认版本 1；
4. 后续对话说明已收到 CAS 并携带配偶；
5. AI 显示申请信息、步骤和材料的差异建议；
6. 用户逐项接受、拒绝或编辑；
7. 系统生成新正式版本，Overview 和 Materials 只反映已确认内容。

### 场景 B：手动编辑与过期建议

1. 用户在申请流程中手动改变申请地点；
2. 系统展示对步骤和材料的影响预览；
3. 用户确认并生成新版本；
4. 基于旧版本的 AI proposal 标记为 stale；
5. 用户只能查看旧建议或基于最新版本重新比较。

### 场景 C：政策导航与申请比较

1. 用户从约 12 个大类进入 Student visa 子政策；
2. 通过 breadcrumb 继续浏览子页面和具体政策内容；
3. 点击“与我的申请比较”；
4. 系统生成带来源的 proposal，但不直接修改正式流程；
5. 用户在当前政策/对话上下文中快速审核，或在申请流程“待确认变更”页签内展开完成确认，不跳转独立审核页。

### 场景 D：错误恢复

1. 回答生成中发生超时或用户停止；
2. partial answer 被保留并标记未完成；
3. 用户可以重试；
4. 重试不会重复显示旧 token 或重复用户消息；
5. 用户输入和 Case context 不丢失。

### 场景 E：恢复历史并导出

1. 用户重新进入 Workspace；
2. 打开同一 Case；
3. 查看真实最近对话，不显示模拟记录；
4. 继续追问；
5. 之前确认的申请信息、步骤和材料状态保持一致；
6. 用户导出当前正式版本，原始对话和待确认建议默认不进入正文。

## 20. 验证门槛

### 静态验证

- `pnpm --filter ./apps/frontend build`；
- frontend lint；
- TypeScript view model 不依赖普通组件不需要的 diagnostics；
- React Markdown 保持 sanitize。

### 浏览器验证

- 桌面：Overview、Assistant、Application Workflow、Diff Review、Policy Navigator；
- 移动：导航、对话、composer、citation、clarification、嵌入式 proposal review 和流程页签；
- keyboard-only 主流程；
- empty、loading、error、timeout、cancelled、retry；
- 长回答、长 URL 和中文/英文切换。

### 用户流程验收

- 五个验收场景全部可执行；
- 页面中不存在无行为主按钮；
- 页面中不存在假历史、假进度或固定可靠性分数；
- 普通用户看不到 Operations 和内部 Agent diagnostics；
- 每条政策型最终回答能够显示来源或明确说明没有足够来源。

## 21. 产品指标建议

Stage 03 可以先记录匿名、非敏感的交互事件，不记录用户问题正文或回答正文：

- `case_created`；
- `question_submitted`；
- `clarification_completed`；
- `answer_completed`；
- `answer_cancelled`；
- `answer_retry_clicked`；
- `citation_opened`；
- `fact_confirmed`；
- `next_action_clicked`；
- `material_status_changed`；
- `conversation_resumed`。

建议指标：

- 首次进入到首次提问完成率；
- 澄清完成率；
- 带 citation 回答比例；
- citation 打开率；
- proposed fact 确认/修改率；
- next action 点击率；
- 材料状态更新率；
- 失败后重试成功率；
- 7 日内恢复同一 Case 的比例。

## 22. 延期决策

以下决策不阻塞前端 PRD 和 view model 实施：

- BFF 最终 endpoint 和 DTO 命名；
- Python 是否真实 token streaming；
- Case 和 Materials 使用内存、localStorage 或数据库；
- 认证供应商；
- 是否引入 server-state query library；
- 文件上传和解析服务；
- Operations 的生产观测方案。

前端开发可使用可替换 adapter 和受控 fixture 完成用户流程，但 fixture 必须明确为开发数据，不能作为正式空状态展示。

## 23. 发布判定

只有在以下条件同时满足时，Stage 03 前端产品体验才能标记完成：

- Assistant、Case 和 Materials 形成闭环；
- citations、reliability、clarification 和 next actions 在主回答中可见；
- 用户能够查看和确认保存的 Case facts；
- 普通用户导航不包含内部运维功能；
- 所有关键状态和五个验收场景通过；
- 桌面、移动和键盘路径完成浏览器 QA；
- 已知延期项在文档中明确，不通过假按钮或静态数据伪装完成。

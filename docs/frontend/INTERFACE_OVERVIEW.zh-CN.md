# UKVisaCompass 前端界面介绍

本文用于说明 UKVisaCompass 当前规划中的前端界面结构。它偏产品和页面导航总览，帮助后续实现时明确“门户网站”和“工作台”分别承担什么职责。

相关文档：

- 技术架构：[TECHNICAL_ARCHITECTURE.zh-CN.md](./TECHNICAL_ARCHITECTURE.zh-CN.md)
- 页面结构细节：[PAGE_SPECIFICATION.zh-CN.md](./PAGE_SPECIFICATION.zh-CN.md)
- 视觉规范与设计资产：[design/frontend-style-guide.md](./design/frontend-style-guide.md)

## 1. 总体结构

UKVisaCompass 前端分为两部分：

```text
1. 门户网站 Public Website
   面向未登录用户，负责介绍服务、建立信任、解释流程、展示案例、说明价格，并引导进入工作台。

2. 工作台 Workspace
   面向已登录用户，负责签证咨询、申请管理、评估、材料清单、预约顾问、文件管理和消息通知。
```

两部分的关系：

```text
门户网站
  -> 用户了解服务
  -> 用户评估是否适合
  -> 用户点击“进入工作台”
  -> 工作台开始真实办理流程
```

## 2. 门户网站

门户网站使用顶部导航，不使用 Sidebar。

推荐导航：

```text
Logo
服务
流程
案例
定价
登录
进入工作台
```

### 2.1 首页

路径：`/`

首页承担第一印象和转化入口。它参考 `landing-page-reference.png`。

页面目标：

- 让用户快速理解 UKVisaCompass 是英国签证与移民服务助手。
- 传达“AI 智能评估 + 专业顾问 + 全程跟踪”的服务定位。
- 展示可信指标，例如满意度、成功率、成功案例、行业经验、合规资质。
- 提供清晰 CTA：进入工作台。

主要结构：

```text
Hero
|-- 品牌导航
|-- 主标题
|-- 服务说明
|-- 卖点标签
|-- 进入工作台 CTA
`-- 英国地标 / 飞机 / 盾牌插画

Trust Metrics
|-- 客户满意度
|-- 签证成功率
|-- 成功案例
|-- 行业经验
`-- 合规资质
```

### 2.2 服务

路径建议：`/services`

服务页不是一个单一页面，也可以作为下拉菜单入口。当前优先规划“申请材料清单 / Document Preparation”，参考 `service-page-reference.png`。

服务导航建议：

```text
服务
|-- 签证评估
|-- 申请材料清单
|-- 材料审核
|-- 顾问预约
|-- 文件管理
```

申请材料清单页目标：

- 说明系统如何生成个性化材料清单。
- 展示材料准备步骤。
- 提供材料审核预约入口。
- 回答常见问题。

主要结构：

```text
Page Hero
|-- 申请材料清单 / Document Preparation
|-- 定制化材料清单与准备指导
`-- 服务标签

Main Content
|-- 材料准备步骤
|-- 预约材料审核
`-- 常见问题

Trust Bar
|-- 准确无遗漏
|-- 专业审核
|-- 高效省心
`-- 隐私安全
```

### 2.3 流程

路径建议：`/process`

参考图：`process-page-reference.png`

流程页解释用户从了解服务到完成申请准备的完整路径。

页面目标：

- 降低用户对签证办理的未知感。
- 说明 AI 和顾问分别在流程中做什么。
- 把门户页面和工作台功能串起来。

推荐流程：

```text
1. 免费初步评估
2. 建立申请档案
3. AI 对话咨询
4. 生成材料清单
5. 预约顾问审核
6. 上传和管理文件
7. 跟踪申请进度
```

页面结构：

```text
Process Hero
Step Timeline
|-- 每一步目标
|-- 用户需要提供什么
|-- 系统会生成什么
|-- 何时进入工作台
FAQ / CTA
```

### 2.4 案例

路径建议：`/cases`

参考图：`cases-page-reference.png`

案例页用于展示不同签证路线下的服务场景，而不是承诺结果。

页面目标：

- 让用户看到自己类似的签证路径。
- 展示问题、处理方式、材料重点和风险提醒。
- 强调合规和个性化方案，不写“保证获签”。

案例分类：

```text
Student Visa
Skilled Worker
Family / Partner
Visitor
Graduate / Other Routes
```

单个案例结构：

```text
Case Card
|-- 签证类型
|-- 用户背景摘要
|-- 主要挑战
|-- 处理方案
|-- 材料重点
`-- 风险提醒
```

### 2.5 定价

路径建议：`/pricing`

定价页参考 `pricing-page-reference.png`，并延续 `evaluation-page-reference.png` 中的方案卡片结构。

页面目标：

- 说明基础评估、标准评估、深度评估的差异。
- 引导用户选择合适的服务层级。
- 把标准评估作为推荐方案突出展示。

推荐方案：

```text
基础评估
|-- AI 初步评估报告
|-- 基本资格判断
|-- 风险提示

标准评估
|-- AI + 专家复核
|-- 全面资格评估
|-- 成功率评分
|-- 专家引导建议
|-- 组合材料咨询

深度评估
|-- 一对一顾问评估
|-- 深度背景分析
|-- 个性化策略规划
|-- 后续跟进建议
```

### 2.6 登录与进入工作台

路径建议：

```text
/login
/signup
/workspace
```

说明：

- “登录”用于已有用户。
- “进入工作台”可以根据状态跳转：已登录进入 `/workspace`，未登录进入 `/login` 或注册流程。
- 门户网站的主要 CTA 都应最终导向工作台。

## 3. 工作台

工作台使用 Sidebar，不使用门户网站的顶部导航。主内容区可以有页面级 header。

参考图：`workspace-chat-reference.png`

工作台导航：

```text
工作台
对话咨询
我的申请
签证评估
材料清单
预约顾问
文件管理
消息中心
设置
```

### 3.1 工作台首页

路径建议：`/workspace`

当前阶段可以和“对话咨询”合并，以 Chat 作为主入口。

页面目标：

- 用户进入后马上可以提问。
- 右侧展示当前签证准备状态。
- 显示最近对话，便于恢复上下文。

页面结构：

```text
Local Header
|-- 工作台标题
|-- 通知
|-- 帮助
`-- 用户入口

Chat Area
|-- AI 欢迎语
|-- 对话消息
|-- 评估结果卡片
|-- 推荐问题
`-- 输入框

Right Rail
|-- 签证状态检查清单
|-- 最近对话
`-- 新建对话
```

### 3.2 对话咨询

路径建议：`/workspace/chat`

如果后续和工作台首页拆开，对话咨询专注 AI 问答。

功能：

- 签证路线咨询。
- 成功率初步评估。
- 材料要求问答。
- 费用和时间线解释。
- 根据用户背景追问缺失信息。

核心交互：

```text
用户输入问题
-> AI 识别签证路线和缺失信息
-> 给出初步回答或澄清问题
-> 生成评估摘要 / 材料建议 / 下一步
-> 可同步到我的申请、签证评估、材料清单
```

### 3.3 我的申请

路径建议：`/workspace/application`

参考图：`workspace-application-reference.png`

页面目标：

- 管理当前用户的申请档案。
- 承载后续所有页面共享的申请事实。

页面结构：

```text
Application Summary
|-- 当前签证路线
|-- 申请人位置
|-- 当前阶段
|-- 关键截止日期

Applicant Facts
|-- 基本信息
|-- 教育 / 工作背景
|-- 家庭成员
|-- 资金情况
|-- 过往签证历史

Progress Timeline
Pending Tasks
Linked Documents
```

### 3.4 签证评估

路径建议：`/workspace/evaluation`

参考图：`workspace-evaluation-reference.png`

工作台内评估页对应门户 `Evaluation` 的真实用户版本。

页面目标：

- 展示当前申请的评估结果。
- 记录评估问题和用户答案。
- 生成成功率、风险项和建议方案。

页面结构：

```text
Current Assessment
|-- 签证类型
|-- 评估状态
|-- 成功率 / 风险等级

Eligibility Questions
Risk Factors
Recommended Actions
Assessment History
```

### 3.5 材料清单

路径建议：`/workspace/materials`

参考图：`workspace-materials-reference.png`

工作台内材料清单对应门户 `Service` 的真实功能版本。

页面目标：

- 将申请要求转成可执行 checklist。
- 支持上传、审核、状态跟踪。
- 连接预约顾问和文件管理。

页面结构：

```text
Material Progress
|-- 完成数量
|-- 缺失数量
|-- 待审核数量

Checklist Groups
|-- 身份与旅行文件
|-- 签证路线材料
|-- 资金证明
|-- 雇主 / 学校材料
|-- 翻译件

Document Items
Upload Status
Review Notes
Appointment CTA
```

### 3.6 预约顾问

路径建议：`/workspace/appointments`

参考图：`workspace-appointments-reference.png`

页面目标：

- 选择顾问服务类型。
- 选择日期和时间。
- 确认预约并生成提醒。

页面结构：

```text
Service Type
Consultant Availability
Calendar
Time Slots
Booking Summary
Confirmation
```

### 3.7 文件管理

路径建议：`/workspace/files`

参考图：`workspace-files-reference.png`

页面目标：

- 集中管理用户上传的文件。
- 展示解析状态、审核状态和关联材料项。

页面结构：

```text
Folder / Category List
Uploaded Documents
Parsing Status
Review Status
Linked Checklist Item
Actions
|-- preview
|-- replace
|-- delete
|-- download
```

### 3.8 消息中心

路径建议：`/workspace/messages`

参考图：`workspace-messages-reference.png`

页面目标：

- 展示系统提醒、顾问消息、材料审核反馈、预约通知。

页面结构：

```text
Notification List
|-- 系统提醒
|-- 顾问消息
|-- 材料反馈
|-- 预约提醒

Message Detail
Action Links
```

### 3.9 设置

路径建议：`/workspace/settings`

参考图：`workspace-settings-reference.png`

页面结构：

```text
Account Profile
Language Preference
Notification Settings
Privacy / Data
Billing / Plan
```

## 4. 门户与工作台的功能映射

```text
门户首页
  -> 工作台首页 / 对话咨询

服务页：申请材料清单
  -> 工作台：材料清单
  -> 工作台：预约顾问
  -> 工作台：文件管理

评估页
  -> 工作台：签证评估
  -> 工作台：对话咨询

流程页
  -> 工作台：我的申请
  -> 工作台：材料清单

定价页
  -> 工作台：升级专业版 / 预约顾问
```

## 5. 首期实现建议

首期优先实现：

```text
门户：
1. 首页
2. 服务页
3. 签证评估页

工作台：
1. Sidebar 框架
2. 工作台 / 对话咨询
3. 我的申请
4. 签证评估
5. 材料清单
```

第二期补充：

```text
门户：
- 流程页
- 案例页
- 定价页

工作台：
- 预约顾问
- 文件管理
- 消息中心
- 设置
```

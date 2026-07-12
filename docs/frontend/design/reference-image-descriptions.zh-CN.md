# UKImmigrationCompass 当前设计参考图描述

本文档记录 `docs/frontend/design/` 目录中当前已存在的设计参考图画面描述，用于后续前端还原、视觉统一和补图生成。

## 已存在参考图

> Public 官网页面说明：部分参考图中出现了面包屑，但实际项目实现不需要照搬面包屑形式。Public 页面优先依靠顶部导航、页面标题、分区标题和 CTA 建立层级；除非后续产品明确要求，官网页面默认不实现面包屑。

### 1. `public-landing-page-reference.png`

公共官网首页。整体是深蓝色品牌 Hero，顶部为白底导航栏，左侧是蓝色罗盘星形 Logo 与 `UKImmigrationCompass` 品牌名，中间导航包含服务、流程、案例、定价，右侧有登录和蓝色主按钮“进入工作台”。

首屏左侧使用大标题“专业护航 · 成就您的 英国签证与移民之路”，下方是 AI 智能评估、专业顾问团队、个性化方案、全流程支持等说明和信任点。主 CTA 为醒目的蓝色按钮“进入工作台”，旁边带右箭头。

右侧主视觉以英国签证与伦敦地标为主题，包含伦敦眼、大本钟、纸飞机飞行轨迹、蓝色流线背景和绿色盾牌勾选图标，强调安全、合规、可信。Hero 下方是白底信任指标区，展示客户满意度、签证成功率、成功案例、行业经验、ICCRC 合规顾问等数据。

### 2. `public-service-page-reference.png`

公共官网服务页，主题是“申请材料清单 / Document Preparation”。页面顶部延续官网白底导航，参考图中有面包屑，但实际实现时可省略；页面直接以主标题和说明建立层级。主标题下方说明“定制化材料清单与准备指导，确保材料完整合规”。

标题区右侧是浅蓝插画，包含文件、文件夹、勾选徽标等元素，表达材料整理与审核。标题下有四个圆角服务标签：个性化清单、近期政策用词、模板与示例、材料审核服务。

主体区域为三栏布局。左栏是“材料准备步骤”时间线，包含获取个性化清单、准备材料、材料审核、递交申请四步，前三步以青绿或蓝色状态强调已完成/进行中。中栏是“预约材料审核”模块，提供日期卡片、时间段按钮和蓝色“确认预约”按钮，并标注时区。右栏是 FAQ 折叠面板，底部带“需要帮助？”联系顾问入口。页面底部还有横向信任条，展示准确无遗漏、专业审核、高效省心、隐私安全等卖点。

### 3. `public-evaluation-page-reference.png`

公共官网签证评估页，主题是“签证评估”。顶部仍是官网导航，参考图中出现的面包屑不作为实现要求；页面直接从主标题进入内容。页面主标题下方写有“全面评估您的资格与成功率，制定最优申请策略”，并配有 AI 智能评估、专家人工复核、个性化建议报告、快速出结果等标签。

主视觉位于标题区右侧，使用剪贴板、勾选列表和圆形进度图，突出 `85%` 成功率示例。页面中部是横向评估流程，从信息收集、资格匹配、评分评估、专家复核到报告交付，使用圆形图标和箭头串联。

左下方展示“评估的核心价值”四张卡片，强调明确签证类型、提前发现风险、节省时间成本、个性化策略建议。右侧是固定感较强的评估方案价格栏，三张纵向价格卡分别为基础评估 `£49`、标准评估 `£129`、深度评估 `£199`，其中标准评估用蓝色描边和实心按钮突出为推荐方案。底部有一条浅色 CTA 区，文案为“不确定自己适合哪种签证？”并提供“立即评估”按钮。

### 4. `public-case-page-reference.png`

公共官网案例页，截图放在浏览器外框中展示。顶部浏览器地址栏显示 `ukimmigrationcompass.com`，下方为官网导航，当前“案例”导航项高亮并有蓝色下划线。

页面 Hero 左侧以标题“案例精选 / Cases”为核心，说明“基于过往咨询的真实案例参考，为您的海外计划提供思路与借鉴”。参考图中有面包屑，但实际实现可不保留。右侧有文件夹、文档、盾牌和纸飞机插画。标题区下方是签证类型筛选标签，包括全部、Skilled Worker、学生签证、配偶签证、Global Talent、创新者签证；右侧有关键词搜索框和“最新案例”排序下拉。

案例列表上方有提示条，说明案例仅供参考且最终结果取决于个人情况及官方审核要求，右侧显示“共 56 个案例”。主体为两列案例卡片网格，共展示四个案例。每张卡片有编号圆点、案例标题、签证类型标签、结构化字段：签证类型、用户背景摘要、主要挑战、处理方式、材料重点、风险提醒；底部展示提交时间、处理周期、案例编号和“查看详情”入口。页面最底部还有合规免责声明，强调提供方案规划与材料指导服务，不提供法律建议或官方保证。

### 5. `public-login-reference.png`

公共登录页，截图带浏览器外框。顶部是品牌栏，左侧为 `UKImmigrationCompass` Logo，右侧提供语言切换“简体中文”。页面采用左右分栏布局，背景以浅蓝白色为主。

左侧是欢迎区，大标题“欢迎回来 / Sign in”，说明“登录您的账户，继续您的英国签证与移民之旅”。下方横向排列四个信任卖点：安全可靠、专业高效、全程陪伴、隐私保护。底部插画包含纸飞机、伦敦眼、大本钟、文件夹、文件和绿色盾牌勾选图标，整体低饱和浅蓝，作为品牌视觉延续。

右侧是白色登录表单卡片，标题“欢迎回来 / Sign in”，包含邮箱输入框、密码输入框、记住我复选框、忘记密码链接和蓝色“登录”按钮。下方有注册链接“还没有账户？立即注册”，再往下通过分割线展示第三方登录入口：继续使用 Google 登录、继续使用 Apple 登录。页面底部以锁图标提示“您的信息将受到严格保护”，并说明不会向第三方分享个人信息。

### 6. `public-register-reference.png`

公共注册页，截图同样放在浏览器外框中。左侧是品牌与说明区，顶部为 `UKImmigrationCompass` Logo，中部大标题“开启您的英国签证与移民之旅”，说明注册后可体验签证咨询与申请管理服务。

左侧主视觉为浅蓝插画，包含大本钟、伦敦眼、资料卡、蓝色文件夹、蓝色盾牌勾选图标和纸飞机。插画下方列出三个注册后的能力点：保存申请进度、管理材料、获取咨询记录，每项配圆形图标与简短说明。

右侧是大型白色注册表单卡片，标题“创建账户 / Create account”。表单字段依次包含姓名、邮箱、密码、确认密码、国家/地区下拉、主要咨询方向下拉；密码字段右侧有可见性图标。底部有服务条款和隐私政策同意复选框、蓝色“注册”按钮，以及“已有账户？立即登录”链接。整体留白充足，偏向可信赖的 SaaS 注册体验。

### 7. `workspace-chat-reference.png`

工作台首页/对话咨询页。左侧是深蓝固定 Sidebar，顶部为 `UKImmigrationCompass`，导航项包含工作台、对话咨询、我的申请、签证评估、材料清单、预约顾问、文件管理、消息中心、设置；当前“工作台”以亮蓝背景高亮。侧边栏底部有“升级为专业版”推广卡。

主区域顶部标题为“工作台”，右上角有通知、帮助、用户头像等图标。中间是聊天咨询界面，包含 AI 欢迎消息、用户蓝色气泡消息，以及 AI 返回的评估结果卡片。评估结果用项目符号列出关键条件，并以青绿色突出“综合评估成功率：85%（高）”。

聊天区下方提供推荐问题按钮，例如是否想申请英国签证、Skilled Worker 签证要求有哪些、学生签证资金证明需要多少、配偶签证需要准备哪些材料。底部是输入框，带附件图标和蓝色发送按钮。右侧栏包含“签证状态检查清单”，显示 4/7 已完成的进度条和步骤列表；下方是“最近对话”列表，以及“新建对话”按钮。

### 8. `workspace-application-reference.png`

工作台“我的申请”页，截图带浏览器外框。左侧沿用深蓝 Sidebar，当前“我的申请”高亮。主区域顶部标题为“我的申请”，右上角有通知、帮助、用户头像和下拉图标。

页面上方为申请摘要卡片，展示申请人 `Jin Zhiqi`、状态“材料准备中”、申请 ID，以及一行当前进展说明。摘要卡下方横向排列四个关键信息小卡：当前签证路线 `Skilled Worker`、申请人位置、中国上海到英国伦敦、当前阶段“材料准备中”、预计递交时间 `2025-06-18` 并提示距离递交还有 31 天。

中部是三张主要信息卡。左侧“关键日期”以竖向时间线展示资格评估完成、英语成绩上传、雇主材料截止、预计递交申请、生物信息预约等节点；中间“申请信息”以字段表展示姓名、国籍、当前职业、工作经验、年薪、英语水平、是否有担保雇主、家属同行、目标城市，并提供“编辑信息”按钮；右侧“进度时间线”展示从初步咨询到等待结果的阶段状态，当前“材料准备”高亮为进行中。

底部为两个并排模块。左侧“待办任务”用复选框列出上传护照扫描件、补充雇主担保函、确认工资证明、预约材料审核、填写个人信息表等任务，其中逾期或临近任务用红色日期提示。右侧“关联文件”列出护照扫描件、雇主担保函、英语成绩单、个人简历、工资证明等文件，带 PDF/Word 图标、上传或审核状态、时间和预览/更多操作入口，底部有“上传新文件”按钮。

### 9. `workspace-setting-reference.png`

工作台设置页。左侧为深蓝 Sidebar，当前“设置”高亮，底部仍有“升级为专业版”卡片。主区域顶部标题为“设置 / Settings”，右上角是通知、帮助、用户头像与下拉入口。

页面使用多卡片栅格布局。左上“账户资料 / Account Profile”显示用户头像缩写 `JZ`、姓名 Jin Zhiqi、已验证徽标，以及邮箱、手机号、国家/地区、密码等账户字段，右上有“编辑资料”按钮。右上“语言偏好 / Language Preferences”包含界面语言、时区、日期格式三个下拉项，并展示日期预览。

中部左侧“通知设置 / Notification Settings”列出邮件通知、申请进度提醒、材料提醒、预约提醒、营销与产品更新等开关，其中多数为蓝色开启状态，营销更新为灰色关闭状态。中部右侧“隐私 / 数据管理 / Privacy & Data Management”提供会话历史、数据导出、下载个人数据、删除账户申请、隐私设置与同意等操作按钮，并在底部用绿色锁图标提示数据安全和 GDPR 标准。

底部“账单 / 方案设置 / Billing & Plan”横跨整行，展示当前方案“专业版 / Professional Plan”、下次续费日期、支付方式、账单周期、发票历史，以及“管理订阅”和“升级方案”按钮。整体是偏工具型的密集信息布局，蓝白配色清晰，适合工作台后台界面。

## 已生成可复用前端图片元素

以下 SVG 已放入 `apps/frontend/src/assets/`，并在 `apps/frontend/src/assets/index.ts` 中统一导出。页面开发时优先通过 `import { xxxIllustration } from '@/assets'` 或相对路径从 `assets` 入口导入，再作为 `<img src={xxxIllustration} alt="" />` 使用。

### 品牌与通用图标

- `apps/frontend/src/assets/brand/ukimmigrationcompass-logo-mark.svg`
  - 用途：顶部导航、工作台 Sidebar、登录/注册页品牌标识。
  - 对应截图：所有带 `UKImmigrationCompass` 品牌的页面。
- `apps/frontend/src/assets/brand/ukimmigrationcompass-logo-horizontal.svg`
  - 用途：需要完整横向品牌露出的页头、空状态、邮件模板或导出页面。
- `apps/frontend/src/assets/icons/compass-star.svg`
  - 用途：小尺寸罗盘/品牌符号，可用于导航高亮、服务标签或列表图标。
- `apps/frontend/src/assets/icons/check-badge.svg`
  - 用途：成功、已完成、已验证、材料通过等状态。
  - 对应截图：服务页步骤、申请页文件状态、设置页认证状态。
- `apps/frontend/src/assets/icons/paper-plane-path.svg`
  - 用途：轻量装饰图标，用于英国旅程、流程推进、提交成功、预约确认等场景。
  - 对应截图：首页 Hero、案例页 Hero、登录/注册页插画中的纸飞机元素。

### 官网页面插画

- `apps/frontend/src/assets/illustrations/uk-landmark-shield.svg`
  - 用途：首页首屏 Hero 主视觉，强调英国地标、签证旅程、合规与安全。
  - 对应截图：`public-landing-page-reference.png`。
- `apps/frontend/src/assets/illustrations/document-preparation.svg`
  - 用途：服务页“申请材料清单 / Document Preparation”顶部插画、材料空状态。
  - 对应截图：`public-service-page-reference.png`。
- `apps/frontend/src/assets/illustrations/evaluation-report.svg`
  - 用途：签证评估页顶部插画、评估结果卡、成功率报告模块。
  - 对应截图：`public-evaluation-page-reference.png`。
- `apps/frontend/src/assets/illustrations/cases-folder.svg`
  - 用途：案例页 Hero 右侧插画，表现案例库、文件夹、材料与安全背书。
  - 对应截图：`public-case-page-reference.png`。
- `apps/frontend/src/assets/illustrations/auth-journey.svg`
  - 用途：登录页和注册页左侧品牌插画，也可用于账号创建成功页。
  - 对应截图：`public-login-reference.png`、`public-register-reference.png`。
- `apps/frontend/src/assets/illustrations/appointment-calendar.svg`
  - 用途：预约材料审核、预约顾问、选择时间段、预约成功等模块插画。
  - 对应截图：`public-service-page-reference.png` 中的预约材料审核区域。

### 工作台插画

- `apps/frontend/src/assets/illustrations/chat-workspace.svg`
  - 用途：工作台对话咨询首页、空会话状态、AI 助手入口卡片。
  - 对应截图：`workspace-chat-reference.png`。
- `apps/frontend/src/assets/illustrations/application-overview.svg`
  - 用途：“我的申请”页概览插画、无申请空状态、申请创建完成提示。
  - 对应截图：`workspace-application-reference.png`。
- `apps/frontend/src/assets/illustrations/settings-dashboard.svg`
  - 用途：设置页空状态、隐私/通知/账单说明页、账户安全提示。
  - 对应截图：`workspace-setting-reference.png`。

### 导入示例

```tsx
import {
  authJourneyIllustration,
  casesFolderIllustration,
  paperPlanePathIcon,
} from '@/assets'

export function ExampleVisual() {
  return (
    <>
      <img src={authJourneyIllustration} alt="" aria-hidden="true" />
      <img src={casesFolderIllustration} alt="" aria-hidden="true" />
      <img src={paperPlanePathIcon} alt="" aria-hidden="true" />
    </>
  )
}
```

## Brief 中列出但当前目录未找到的参考图

以下图片在 `reference-image-generation-brief.zh-CN.md` 的命名清单中出现，但当前 `docs/frontend/design/` 目录尚未存在对应 PNG：

- `process-page-reference.png`
- `pricing-page-reference.png`
- `workspace-evaluation-reference.png`
- `workspace-materials-reference.png`
- `workspace-appointments-reference.png`
- `workspace-files-reference.png`
- `workspace-messages-reference.png`

另外，当前目录中存在 `public-login-reference.png`、`public-register-reference.png`、`workspace-setting-reference.png`，但它们未完全对应 brief 命名清单中的原始文件名；其中设置页在 brief 中写作 `workspace-settings-reference.png`。

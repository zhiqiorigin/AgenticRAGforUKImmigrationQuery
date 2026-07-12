# UKImmigrationCompass 前端设计结构与样式规范

本文定义前端的初步视觉结构。当前设计以以下页面参考图为准：

| 文件 | 页面类型 | 用途 |
| --- | --- | --- |
| `landing-page-reference.png` | 外部官网 | 首页 Hero、品牌主视觉、进入工作台入口 |
| `service-page-reference.png` | 外部官网 | 服务页 / 材料准备服务介绍 |
| `evaluation-page-reference.png` | 外部官网 | 签证评估页 / 方案定价与评估流程 |
| `process-page-reference.png` | 外部官网 | 流程页 / 申请路径说明 |
| `cases-page-reference.png` | 外部官网 | 案例页 / 签证路线场景 |
| `pricing-page-reference.png` | 外部官网 | 定价页 / 服务方案对比 |
| `workspace-chat-reference.png` | 工作台 | 登录后工作台与对话咨询布局 |
| `workspace-application-reference.png` | 工作台 | 我的申请 / 申请档案管理 |
| `workspace-evaluation-reference.png` | 工作台 | 签证评估 / 评估结果与风险 |
| `workspace-materials-reference.png` | 工作台 | 材料清单 / checklist 与上传状态 |
| `workspace-appointments-reference.png` | 工作台 | 预约顾问 / 日期和时段选择 |
| `workspace-files-reference.png` | 工作台 | 文件管理 / 文件状态和操作 |
| `workspace-messages-reference.png` | 工作台 | 消息中心 / 通知和反馈 |
| `workspace-settings-reference.png` | 工作台 | 设置 / 账户、语言、通知和账单 |

旧的 dashboard、policy browser、review audit、operations monitor 等 mockup 已删除。当前阶段先统一成“外部官网 + 工作台对话核心”的产品结构。

## 1. 整体产品结构

```text
外部官网
|-- Landing 首页
|-- Service 服务页 / 申请材料清单
|-- Evaluation 签证评估页
|-- Pricing / Cases 后续补充
`-- CTA: 进入工作台

登录后工作台
|-- Sidebar navigation
|-- 工作台 / 对话咨询
|-- 我的申请
|-- 签证评估
|-- 材料清单
|-- 预约顾问
|-- 文件管理
|-- 消息中心
`-- 设置
```

外部官网负责建立信任、解释服务、承接转化；工作台负责实际办理、咨询、材料和进度管理。两套页面共享品牌色、字体、圆角和按钮风格，但布局密度不同。

## 2. 视觉基调

关键词：

- 专业签证服务
- 天蓝色科技感
- 深蓝可信背书
- 白底卡片式信息结构
- 清晰流程和进度
- 中文用户友好

避免：

- 紫色 AI 渐变
- 玻璃拟态
- 泛科技光球和无意义装饰
- 过重的数据大屏感
- 与签证办理无关的 PDF / research assistant 风格

## 3. 色彩系统

```css
:root {
  --color-navy-950: #031b3f;
  --color-navy-900: #06235b;
  --color-primary: #0b5cff;
  --color-primary-hover: #0047d9;
  --color-sky: #38bdf8;
  --color-cyan: #14b8a6;
  --color-success: #14b8a6;
  --color-warning: #f59e0b;
  --color-danger: #dc2626;
  --color-ink: #0f172a;
  --color-muted: #64748b;
  --color-line: #dbe4f0;
  --color-canvas: #f8fbff;
  --color-panel: #ffffff;
}
```

使用规则：

| 颜色 | 用途 |
| --- | --- |
| 深蓝 `navy` | 官网 Hero、工作台 Sidebar、重要品牌背景 |
| 主蓝 `primary` | CTA、选中菜单、发送按钮、方案选择 |
| 天蓝 `sky` | 光效、图标底色、轻量强调 |
| 青绿 `cyan/success` | 成功率、完成状态、检查通过、盾牌 |
| 金色 `warning` | 升级卡、待处理、提醒 |
| 红色 `danger` | 风险、缺失、错误，不做大面积铺色 |
| 白色面板 | 表单、卡片、价格方案、聊天消息 |

## 4. 字体与排版

建议：

```css
--font-ui: "Inter", "Noto Sans SC", "Microsoft YaHei", sans-serif;
--font-display: "Inter", "Noto Sans SC", sans-serif;
```

排版规则：

- 官网 Hero 可以使用 40-52px 的大标题。
- 服务页和评估页主标题控制在 30-40px。
- 工作台标题控制在 20-24px。
- 工作台正文和控件以 12-15px 为主，保证信息密度。
- 中文文案要短句化，避免卡片内长段落。

## 5. 外部官网布局

外部官网统一使用顶部导航：

```text
Top Nav
|-- Logo
|-- 服务
|-- 流程
|-- 案例
|-- 定价
|-- 登录
`-- 进入工作台
```

### 5.1 Landing 首页

参考：`landing-page-reference.png`

结构：

```text
Top Nav
Hero
|-- 大标题：英国签证与移民之路
|-- 服务说明
|-- 服务卖点标签
|-- 主 CTA：进入工作台
|-- 英国地标 + 盾牌 + 飞机视觉
Trust Metrics
|-- 评分
|-- 成功率
|-- 成功案例
|-- 行业经验
|-- 合规资质
```

### 5.2 Service 服务页

参考：`service-page-reference.png`

定位：说明申请材料清单、材料准备、预约顾问和常见问题。

结构：

```text
Top Nav
Breadcrumb
Page Hero
|-- 申请材料清单 / Document Preparation
|-- 服务标签：个性化清单、进度跟踪、模板与示例、材料审核服务
Main Content
|-- 材料准备步骤
|-- 预约材料审核
|-- 常见问题
Bottom Trust Bar
```

### 5.3 Evaluation 签证评估页

参考：`evaluation-page-reference.png`

定位：展示签证评估能力、评估流程、核心价值和方案选择。

结构：

```text
Top Nav
Breadcrumb
Page Hero
|-- 签证评估
|-- AI 智能评估、专家人工复核、个性化建议报告、快速出结果
Evaluation Flow
|-- 信息收集
|-- 资格匹配
|-- 评分评估
|-- 专家复核
|-- 报告交付
Value Cards
Pricing Panel
|-- 基础评估
|-- 标准评估
|-- 深度评估
CTA Strip
```

## 6. 工作台布局

参考：`workspace-chat-reference.png`

工作台只使用 Sidebar 作为主导航。主内容区可以有局部 header，但它不是全局 Topbar。

```text
Workspace
|-- Sidebar
|   |-- 工作台
|   |-- 对话咨询
|   |-- 我的申请
|   |-- 签证评估
|   |-- 材料清单
|   |-- 预约顾问
|   |-- 文件管理
|   |-- 消息中心
|   `-- 设置
`-- Main
    |-- Local Header
    |-- Chat Area
    `-- Right Rail
```

工作台样式：

- Sidebar 使用深蓝渐变背景。
- 当前选中项使用亮蓝色块。
- 中央聊天区为主要操作区域。
- 用户消息使用主蓝气泡。
- AI 消息使用白底卡片。
- 右侧栏展示签证状态检查清单、最近对话和新建对话入口。
- 技术监控不放在普通用户工作台主界面。

## 7. 组件样式

| 组件 | 样式规则 |
| --- | --- |
| Button | 主按钮亮蓝底白字；次按钮白底蓝字蓝边 |
| Card | 白底、浅边框、轻阴影、8-10px 圆角 |
| Sidebar Item | 选中亮蓝背景，未选中浅蓝文字 |
| Progress | 轨道浅灰，完成段青绿色 |
| Checklist | 完成用青绿色圆点，未完成用灰色描边 |
| Price Card | 白底卡片，推荐方案蓝色边框 |
| Chat Bubble | 用户主蓝，AI 白底 |
| Tag / Pill | 白底浅边框，图标用天蓝或青绿 |

## 8. 当前保留资产

`docs/frontend/design` 只保留以下图片资产：

```text
landing-page-reference.png
service-page-reference.png
evaluation-page-reference.png
process-page-reference.png
cases-page-reference.png
pricing-page-reference.png
workspace-chat-reference.png
workspace-application-reference.png
workspace-evaluation-reference.png
workspace-materials-reference.png
workspace-appointments-reference.png
workspace-files-reference.png
workspace-messages-reference.png
workspace-settings-reference.png
```

## 9. 前端项目资产结构

项目内可直接引用的品牌和插画资产放在 `apps/frontend/src/assets`：

```text
apps/frontend/src/assets/
|-- index.ts
|-- brand/
|   |-- ukimmigrationcompass-logo-mark.svg
|   `-- ukimmigrationcompass-logo-horizontal.svg
|-- illustrations/
|   |-- uk-landmark-shield.svg
|   |-- document-preparation.svg
|   |-- evaluation-report.svg
|   `-- chat-workspace.svg
`-- icons/
    |-- compass-star.svg
    `-- check-badge.svg
```

使用约定：

- `brand/`：只放项目级 logo 和品牌标识，Landing、官网导航、工作台 Sidebar 都应复用这里的文件。
- `illustrations/`：放页面主视觉和可复用插画，例如首页 Hero、服务页材料插画、评估页报告插画、工作台预览。
- `icons/`：放少量品牌化 SVG 图标；通用 UI 图标后续优先使用图标库。
- 业务代码从 `apps/frontend/src/assets/index.ts` 导入，避免在组件里直接写深层文件路径。

示例：

```ts
import { ukimmigrationcompassLogoMark, ukLandmarkShieldIllustration } from '../assets'
```

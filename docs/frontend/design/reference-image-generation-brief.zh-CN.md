# UKImmigrationCompass 参考图生成清单

本文用于说明需要生成哪些前端页面参考图，以及每张图大概需要包含哪些元素。生成后的图片统一放在 `docs/frontend/design/`，文件名使用小写 kebab-case。

## 整体风格

- 产品气质：专业签证服务、清爽科技感、可信赖、中文用户友好。
- 主色建议：深蓝、亮蓝、白色。
- 辅色建议：青绿色用于完成/成功状态，少量金色用于推荐/提醒。
- 门户网站：更开阔、有品牌感，强调信任和转化。
- 工作台：更密集、偏工具型，强调任务、状态、文件和对话效率。
- 避免：紫色 AI 渐变、玻璃拟态、无意义光球、过度数据大屏感、与签证办理无关的研究工具风格。

## 门户网站 Public Website

### 1. `landing-page-reference.png`

首页。

需要元素：

- 顶部导航
- 品牌 Logo
- 主标题
- 服务说明
- 进入工作台 CTA
- 英国地标 / 签证 / 护照 / 飞机相关主视觉
- 信任指标区，例如满意度、成功案例、行业经验、合规资质

### 2. `service-page-reference.png`

服务页 / 申请材料清单。

需要元素：

- 页面 Hero
- `Document Preparation` 标题
- 服务标签
- 材料准备步骤
- 预约材料审核入口
- FAQ
- 底部信任条

### 3. `evaluation-page-reference.png`

签证评估页。

需要元素：

- 页面 Hero
- AI 智能评估说明
- 评估流程
- 价值卡片
- 评估结果示例
- 基础 / 标准 / 深度评估方案卡片

### 4. `process-page-reference.png`

流程页。

需要元素：

- 横向或纵向流程时间线
- 7 个关键步骤：
  - 免费初步评估
  - 建立申请档案
  - AI 对话咨询
  - 生成材料清单
  - 预约顾问审核
  - 上传和管理文件
  - 跟踪申请进度
- 每一步说明用户需要做什么、系统会生成什么、何时进入工作台
- 页面底部 FAQ 或 CTA

### 5. `cases-page-reference.png`

案例页。

需要元素：

- 签证类型筛选
- 案例卡片列表
- 每张案例卡片包含：
  - 签证类型
  - 用户背景摘要
  - 主要挑战
  - 处理方式
  - 材料重点
  - 风险提醒
- 注意不要表达“保证获签”

### 6. `pricing-page-reference.png`

定价页。

需要元素：

- 三档价格卡片：
  - 基础评估
  - 标准评估
  - 深度评估
- 标准评估作为推荐方案突出展示
- 服务差异对比
- CTA
- 常见问题

## 工作台 Workspace

### 7. `workspace-chat-reference.png`

工作台首页 / 对话咨询。

需要元素：

- 左侧 Sidebar
- 中间聊天区
- AI 欢迎消息
- 用户消息
- 评估结果卡片
- 推荐问题
- 底部输入框
- 右侧签证状态清单
- 最近对话
- 新建对话入口

### 8. `workspace-application-reference.png`

我的申请。

需要元素：

- 申请摘要
- 当前签证路线
- 申请人位置
- 当前阶段
- 关键日期
- 申请事实表单或信息组
- 进度时间线
- 待办任务
- 关联文件

### 9. `workspace-evaluation-reference.png`

工作台签证评估。

需要元素：

- 当前评估结果
- 签证类型
- 评估状态
- 成功率 / 风险等级
- 资格问题列表
- 风险因素
- 推荐行动
- 评估历史

### 10. `workspace-materials-reference.png`

材料清单。

需要元素：

- 材料完成进度
- 已完成 / 缺失 / 待审核数量
- 分组 checklist
- 文件上传状态
- 审核备注
- 缺失材料提醒
- 预约顾问 CTA

### 11. `workspace-appointments-reference.png`

预约顾问。

需要元素：

- 服务类型选择
- 顾问可用状态
- 日历
- 时间段
- 预约摘要
- 确认按钮
- 提醒设置

### 12. `workspace-files-reference.png`

文件管理。

需要元素：

- 文件夹 / 分类列表
- 上传文件表格
- 解析状态
- 审核状态
- 关联材料项
- 文件操作：
  - 预览
  - 替换
  - 删除
  - 下载

### 13. `workspace-messages-reference.png`

消息中心。

需要元素：

- 通知列表
- 消息类型筛选
- 消息详情
- 系统提醒
- 顾问反馈
- 材料审核提醒
- 预约通知
- 行动链接

### 14. `workspace-settings-reference.png`

设置。

需要元素：

- 账户资料
- 语言偏好
- 通知设置
- 隐私 / 数据管理
- 账单 / 方案设置

## 命名汇总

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

# ApplicationFlowTemplate v2 设计

日期：2026-07-24

## 目标

用一套可校验的 JSON 模板和一个通用 renderer 承载 Student、Skilled Worker、
Family 三种签证申请准备流程。模板描述页面结构、字段语义、条件、材料和政策来源；
正式申请数据仍保存在 `CaseWorkflow`，模板不能直接覆盖用户已确认的数据。

## 产品体验

- 左侧或移动端顶部展示步骤和整体完成度。
- 每一步只展示当前适用的字段、材料和行动。
- 条件不满足的内容不计入完成度，也不会错误阻塞后续步骤。
- 必填、选填、视情况提供和需要确认使用明确文案，不只依赖颜色。
- 每个政策敏感步骤或材料可展示 GOV.UK 来源和政策更新时间。
- 用户保存字段、更新材料状态后，继续使用现有版本记录和 proposal 审核机制。

## v2 契约

### 模板元数据

- `schemaVersion: 2`
- `id`、`route`、`locale`、`version`
- `title`、`description`
- `policySources[]`：模板级 GOV.UK 来源注册表
- `steps[]`

### 条件表达式

v2 使用声明式条件，不执行模板内脚本：

```json
{
  "fieldId": "has_dependants",
  "operator": "equals",
  "value": "Yes"
}
```

首版支持 `equals`、`notEquals`、`in`、`notEmpty`。字段、材料和步骤可声明
`visibleWhen`；字段和材料可声明 `requiredWhen`。同一数组内的条件默认全部满足。

### 字段

首版组件注册表支持：

- `input`
- `textarea`
- `select`
- `radio`

语义类型通过 `dataType` 表达，包括 `text`、`date`、`number`、`money`、
`country`、`email`、`tel`。`validation` 可限制长度、数值范围或正则表达式。
repeatable group 保留在 v2 契约中，但在三模板出现真实重复数据需求时再接入 UI，
不把未使用能力提前散布到 renderer。

### 步骤与材料

- `dependsOn[]` 表达步骤依赖。
- `visibleWhen[]` 决定是否适用。
- 材料继续引用 `CaseWorkflow.materials` 中稳定的 `materialId`。
- `sourceIds[]` 引用模板级 `policySources`，避免在每个节点复制 URL 和更新时间。
- `not_applicable` 只用于确实不适用的步骤或材料，不能代替“尚未确认”。

## 三种模板范围

### Student

身份与申请地点、CAS、课程、资金与英语情况、护照、CAS 及条件性资金材料。
政策来源：
`https://www.gov.uk/student-visa/documents-you-must-provide`。

### Skilled Worker

身份与申请地点、工作邀请、雇主与 sponsor licence、CoS、职位薪资和 occupation
code、英语情况，以及护照、CoS 和视情况提供的支持材料。
政策来源：
`https://www.gov.uk/skilled-worker-visa/documents-you-must-provide`。

### Family

身份与申请地点、与英国境内人员的关系、对方身份、关系证明、英语与财务准备情况，
以及护照、关系和视情况提供的财务材料。
政策来源：
`https://www.gov.uk/uk-family-visa/provide-information`。

Family visa 是多种关系路线的集合。首版模板是“申请准备工作区”，不会在缺少具体关系、
申请地点和个人事实时声称用户满足某条路线。

## 数据边界

- JSON 模板只定义稳定的呈现和准备结构，不进行资格结论或即时政策推理。
- `CaseWorkflow` 是用户当前申请数据的事实源。
- 模板条件只读取当前 workflow 字段值。
- AI 产生的字段、步骤和材料变化仍必须进入 proposal 审核，不能直接写入正式版本。
- GOV.UK 页面是政策事实来源；模板中的中文文案是产品解释，不替代官方要求。

## 首批验收

- 三个 JSON 模板都通过 v2 runtime validation。
- 三种 route 都由 `ApplicationFlowRenderer` 呈现，不回退 legacy renderer。
- 条件字段和材料正确显示、隐藏并参与完成度计算。
- 缺失字段或材料引用显示配置错误，不静默丢失。
- 桌面和移动端均可完成步骤导航、字段保存和材料状态更新。
- `pnpm --filter ./apps/frontend build` 通过。

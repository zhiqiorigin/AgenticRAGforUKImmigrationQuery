# Application Flow component

`ApplicationFlowRenderer` 是一个通用展示组件。它接收已经解析好的流程模板、当前申请数据和页面级回调，不负责加载具体签证 JSON，也不直接访问 store 或 API。

实际使用的 Student、Skilled Worker 和 Family 模板位于：

```text
views/application/workflows/
```

## 使用案例

```tsx
import { ApplicationFlowRenderer } from '../../components/application-flow'
import { getApplicationFlowTemplate } from './applicationFlowTemplates'

const template = getApplicationFlowTemplate(application.route)

if (!template) return null

return (
  <ApplicationFlowRenderer
    application={application}
    template={template}
    materialStatusLabels={materialStatusLabels}
    resolveText={resolveText}
    onSaveField={saveField}
    onMaterialFileSelect={selectMaterialFile}
    onStepStatusChange={updateStepStatus}
    onOpenProposals={openProposals}
    onOpenOfficialGuidance={openOfficialGuidance}
  />
)
```

通用模板类型、运行时校验和 JSON Schema 保留在 `features/application/`。具体模板选择由 `views/application/applicationFlowTemplates.ts` 负责。

# Application 流程与存储审计

审计日期：2026-07-24

## 结论

Application 的 schema-driven 界面与三种签证模板已经具备可用基础，但当前还不是完整的端到端申请系统。

- 前端可以把完整 `CaseWorkflow` 保存到当前浏览器的 localStorage。
- BFF 只接收 Case 摘要和已确认字段，不接收完整步骤、材料、提案与版本记录。
- BFF 的 Case 与 Conversation 当前使用内存 `Map`，服务重启后数据会丢失。
- 材料选择器只记录文件名，没有上传文件内容，也没有 BFF 文件接口或对象存储。

## 当前数据边界

| 数据 | 浏览器 localStorage | BFF | 重启/换设备 |
| --- | --- | --- | --- |
| Application 基础信息 | 是 | 是，内存 | BFF 重启后仅本地仍可恢复 |
| 已确认字段 | 是 | 是，写入 `knownFacts` | 同上 |
| 步骤状态 | 是 | 否 | 换浏览器丢失 |
| 材料状态和备注 | 是 | 否 | 换浏览器丢失 |
| 文件名 | 是 | 否 | 只保留名称，不代表文件已保存 |
| 文件内容 | 否 | 否 | 未实现上传 |
| Assistant proposal / 版本历史 | 是 | 否 | 换浏览器丢失 |
| Conversation | 否 | 是，内存 | BFF 重启丢失 |

## 已验证

- `pnpm --filter ./apps/frontend build`
- `pnpm --filter ./apps/frontend lint`
- `pnpm --filter ./apps/backend-bff build`
- `pnpm --filter ./apps/backend-bff test -- --runInBand`
  - 15 个测试套件通过
  - 44 个测试通过

## 下一步建议

Stage 04 先补齐 Application 的服务端契约和端到端行为，但暂不引入生产数据库或真实文件存储：

1. 定义 `ApplicationWorkflowDocument` DTO，覆盖模板版本、字段、步骤、材料元数据、提案状态和 application version。
2. 让前端所有 Application mutation 统一 autosave 到 BFF，而不是只同步 confirmed fields。
3. 为 Student、Skilled Worker、Family 增加加载、条件逻辑、缺失引用和完整流程 smoke 测试。
4. 在稳定的 application version 之上实现 conversation summary → workflow proposal。

生产数据库、真实认证、文件二进制上传、病毒扫描与对象存储属于 Stage 05 的持久化和安全范围。

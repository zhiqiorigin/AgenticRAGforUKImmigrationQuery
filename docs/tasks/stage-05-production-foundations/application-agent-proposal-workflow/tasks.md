# Tasks

总任务：交付 application-aware Agent 的只读上下文、结构化提案、用户审阅和服务端原子
应用闭环。

状态：Stage 05 Round 1 已完成（2026-08-01）。真实用户、认证和多租户属于 Round 2。

## Gate A：Schema、Form Data 与版本权威

- [x] 完成 `round-1-architecture-audit.md`，冻结 value-only 安全边界。
- [x] 建立 `packages/application-domain`，集中维护 canonical template identity、legacy
  aliases、value contract、validator 和 reducer。
- [x] Frontend 与 BFF 使用共享 identity、validator 和 reducer；旧 template 只允许 exact
  version 解析，未知版本降级为只读。
- [x] 建立 `ApplicationFormDataV1` 与 value-only manual update API。
- [x] 将 `applicationRevision`、`applicationVersion` 和 template version 分离。
- [x] 为字段维护 BFF-owned `fieldRevision`，支持 target-field/ABA conflict 检测。
- [x] 手工编辑采用 500ms dirty-field batching、导航前 flush、CAS 和冲突恢复。
- [x] 普通 autosave 不创建完整 application version snapshot。
- [x] 停止 assistant `extractedFacts` 自动写入正式 case。
- [x] 增加 Stage 04 workflow version/snapshot 到 revision/version/fieldRevision 的迁移与回填。

## Gate B：BFF Proposal Domain

- [x] 增加 proposal、change、idempotency result、action receipt 和 audit outbox entities /
  migration。
- [x] 增加 owner-scoped proposal list/get/decision/reject/apply API。
- [x] proposal 只接受 schema field value replacement/clear，拒绝重复或未知 field。
- [x] BFF 从可信 snapshot 注入 caseId、base value、base application revision 和
  baseFieldRevision；模型不能提交数据库 case id 或并发 metadata。
- [x] persist 时重新检查 template、revision 和目标字段 revision。
- [x] apply 使用单一 TypeORM transaction，包含 case、field revisions、一个 immutable
  application version、proposal 状态、幂等结果、conversation receipt 和 audit outbox。
- [x] 无关字段变化允许重新校验后 apply；目标字段变化返回 `proposal_conflict`。
- [x] 模板失配返回 `proposal_stale`；conflict/stale 都不产生成功 receipt 或部分写入。
- [x] 同一 idempotency key 重放返回同一结果，不重复增加 revision/version。
- [x] 全部 change rejected 时不增加 revision/version。
- [x] 增加 conversation bind-once 规则，已绑定申请不能被 active-page hint 静默替换。

## Gate C：Python Application Agent

- [x] 增加模型驱动的 domain router：顶层只区分通用政策与 Application，不使用固定短语
  匹配决定工具。
- [x] `application_assistant` 作为单一 workflow，在进入后通过 typed planner 决定
  `inspect | propose_change | clarify`，并为 inspect 选择 identity/fields/progress/
  materials/summary。
- [x] 修改分支先读取真实动态字段，再由模型把用户要求映射为 exact field id 的 typed
  changes；Harness 和 BFF 继续负责字段、权限和写入安全校验。
- [x] 注册 runtime-scoped `application_case_search`、`application_context_read` 和
  `application_change_propose`。
- [x] 通用问答 handler 仍只能使用 `knowledge_base_search`。
- [x] BFF 构造最多 20 个申请的 portfolio、opaque `caseRef`、5 分钟有效期及
  `snapshotsByCaseRef`。
- [x] field snapshot 限制为最多 80 个字段和约 32,000 字符；steps/materials 同样有数量
  上限。
- [x] case resolution 遵循 bound case、active hint、唯一匹配、唯一申请和候选选择顺序。
- [x] 强制 search-before-read、read-before-propose、同 run/case receipt 和过期检查。
- [x] inspect 路线不产生 proposal；propose 路线先读取真实动态字段再产生 value-only draft。
- [x] inspect 完成 search/read 后由模型基于真实 observation 生成针对性回答，不再使用
  固定 progress/缺失字段句式作为正常终止答案。
- [x] 收紧 inspect focus：明确步骤问题走 progress；完整性、风险和建议问题走 summary，
  综合 fields/progress/materials，且不使用自然语言特例匹配。
- [x] Python 不连接产品数据库，不接受或返回可信数据库 case id。

## Gate D：Chat 与 Frontend

- [x] Chat 的 stream/non-stream final 使用同一 proposal contract。
- [x] BFF 持久化 Python draft 后才把 authoritative proposal reference 返回前端。
- [x] proposal 持久化冲突安全降级为明确的 unavailable 状态，不伪装成功。
- [x] Frontend 加载服务端 proposal，不再从 `extractedFacts` 本地推导。
- [x] 逐项 accept/reject/edit 和 apply 都改为 BFF API command。
- [x] apply 成功后用 authoritative form data/revision/version 刷新 store。
- [x] Chat 按 user、tools、assistant proposal、system result 展示。
- [x] 增加 structured `ApplicationActionReceiptCard`；成功显示字段 diff，详细 proposal
  不可用时降级为数量、字段和版本摘要。
- [x] 将 Application action receipt 收敛为聊天内的紧凑中性回执：移除大面积绿色成功边框，
  使用小型品牌色状态图标、结构化前后值对比和低层级版本元数据。
- [x] conflict/stale/failed 明确说明正式表单未修改。
- [x] conversation 恢复时还原 proposal 最终状态和持久化 receipt。
- [x] Application workflow 回答不显示政策“未附支持来源”警告；该证据提示只用于政策回答。
- [x] 待确认入口、计数和比较面板只包含 actionable proposals；拒绝、应用、冲突或过期后
  立即移出待处理界面，Chat 历史只保留不可操作的最终状态摘要。
- [x] Public Agent tool event 增加受信任 `displayName`；Frontend 从不展示原始函数名，
  未知工具统一显示 `Assistant tool`。
- [x] Thinking 实时卡片只显示当前运行中的工具，空档期显示最近完成的一项；全部工具调用
  历史只在回答完成后的可展开记录中展示，避免快速串行调用看起来像同时执行。
- [x] Application workflow 与 Policy ReAct 对齐，规划后发布安全的公开 action summary，
  读取完成后发布 analyzing 状态；SSE 为快速工具的 started 事件保留最短绘制窗口，使
  finder/review 能按顺序显示 Running，而不暴露私有思维链。

## Gate E：Verification

- [x] application domain exact-version、alias、validator 和 reducer contract tests。
- [x] Stage 04 migration/backfill/rollback SQL tests。
- [x] manual form update 的 revision/version、autosave 和 ABA 行为测试。
- [x] proposal apply 的单批 version、idempotency、ABA conflict 和 no-success-receipt 测试。
- [x] Chat 不再自动写入 Agent facts、case binding 和 opaque caseRef contract 测试。
- [x] Python search/read/propose 顺序、inspect、modify、case selection、intent isolation 和
  tool displayName 测试。
- [x] BFF 全量 Jest：21 suites / 64 tests。
- [x] Python 回归：518 passed；排除一个已有的流式取消挂起用例，单文件其余 6 项通过。
- [x] `pnpm build` monorepo 全量构建通过。
- [x] 本地浏览器检查 Public、Assistant、Application 和 Proposal Review 页面可渲染；
  未启动 BFF 时 proposal 请求按预期显示可重试 Network Error。
- [x] `git diff --check` 通过。

## 已知非阻塞项

- Vite 仍报告既有的主 bundle 大于 500 kB 警告；不影响本轮功能正确性。
- `test_agentic_stream_cancels_background_run_and_rolls_back` 在当前环境会挂起；该问题与
  Round 1 application proposal 路径无关，已单独记录，未用“测试通过”掩盖。
- migration 已通过 SQL contract test，但本轮没有对未配置的真实 PostgreSQL 实例执行
  `migration:run`。

## Conversation switching reliability

- [x] Keep recent conversation summaries and hydrated messages in the client cache.
- [x] Reuse message data for two minutes without a duplicate request.
- [x] Show stale target-conversation data while silently revalidating it.
- [x] Never render the previous conversation under the newly selected conversation route.
- [x] Replace uncached conversation content with a stable loading skeleton.

## Application form status consistency

- [x] Derive missing/confirmed state from the formal field value instead of trusting stale duplicated status metadata.
- [x] Count only empty required fields as missing; empty optional fields are shown as not filled.
- [x] Normalize inconsistent legacy field status values at the BFF response boundary.
- [x] Keep explicit conflict state separate from missing information.

## Application progress durability

- [x] Treat each enabled Next action as a save gate: flush dirty form values, save the workflow, then navigate.
- [x] Next、步骤、材料和普通 workflow 保存只增加 application revision，不增加业务
  application version，也不写完整 version snapshot；前端本地 activity 不再伪增 version。
- [x] 新申请的业务 version 由 BFF 固定从 1 开始，忽略客户端 workflow 携带的版本号；
  AI proposal 成功 apply 仍创建一个有意义的 version checkpoint。
- [x] Keep the user on the current step and surface the existing sync error when saving fails.
- [x] Recover material readiness from authoritative uploaded-file records and persist the repaired workflow.
- [x] Persist schema-rendered flow progress separately from legacy generic workflow steps.
- [x] Feed the same schema-rendered progress to the application Agent so Chat and Application report the same completion state.
- [x] Workspace synchronization/network errors use a fixed floating toast with Retry and dismiss actions;
  showing an error no longer occupies document flow or shifts the Application page.

## Round 2 dependency（本轮不实施）

- [ ] 用真实 authenticated user 替换 fixed development user。
- [ ] 接入登录、OIDC/JWT 和 user lifecycle。
- [ ] 增加完整跨租户负向集成测试与生产权限迁移。

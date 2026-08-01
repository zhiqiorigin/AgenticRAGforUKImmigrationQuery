# Stage 04 子阶段：Agent Core Runtime 与混合检索重构

日期：2026-07-31

## 阶段目标

在继续保持 Agentic RAG 产品形态的前提下，将当前固定且职责碎片化的 Agent V2 Core
重构为可扩展的“AgentCoreService + Router + Handler”运行内核：

- 基础政策问答交给有界 ReAct Agent；
- ReAct Agent 自主形成适合 GOV.UK 语境的检索词，调用统一的
  `knowledge_base_search` 工具，根据观察到的证据充分性决定回答或继续检索；
- `knowledge_base_search` 使用独立的稠密召回和稀疏召回、RRF 融合、Top-N
  神经重排三层检索；
- Router 能在基础 ReAct 问答与后续固定 workflow 之间稳定分派，并允许通过注册表
  增加 workflow，而不重写主图。
- 引入统一 Agent Harness：集中管理工具 schema/name/使用描述，并在每次调用时执行
  约束、授权、输入输出验证、失败纠正、静默重试和 checkpoint/resume。
- 将过度细粒度的 graph node、policy、wrapper 和 helper 按 routing、ReAct、Harness、
  Evidence、Retrieval、Memory、Response 能力重新内聚。
- 基础模型 Provider 统一进入 `model_providers/`，Agent 设计统一进入 `agent_core/`，
  Dense/Sparse/RRF/Neural Rerank 等方法统一进入 `retrieval/methods/`。

## 当前状态

状态：Implemented and verified。

新 `AgentCoreService` 已成为生产兼容入口的默认运行时；基础问答已迁移到有界 ReAct，
并通过 Harness 调用三层 `knowledge_base_search`。Python、BFF 和前端公共事件链路已经
支持状态、公开 thinking 摘要、检索/证据/验证过程以及 Final Gate 后的答案流。

旧 `agent_v2` graph 实现仍作为迁移期 characterization baseline 保留，但生产
`get_agent_v2_service()` 已返回新 Core。它不再是新架构的设计依赖。实现清单、验证结果
与剩余的部署级风险见 `implementation.md`。

## 分支

`codex/stage-04-agent-architecture-refactor`

该子分支从当前 `stage/04-bff-production-readiness` 的 HEAD 创建，属于
`stage-04-end-to-end-agentic-workflows` 的 Agent 架构重构子阶段。创建时工作树已有
其他未提交改动；这些改动被原样保留，不属于本子阶段文档工作的完成范围。

## 当前基础

- Python 后端已经拥有 LangGraph Agent V2、检索工具、证据审查、回答反思、运行 trace
  和引用输出。
- 当前检索包含向量候选、BM25 打分、RRF 特征和确定性规则重排。
- 当前 Markdown 索引构建会按标题层级递归切分长章节，并保留标题路径和章节元数据。
- 当前基础问答仍是预定义节点/工具队列，不是由单一 ReAct Agent 驱动的通用
  Thought/Action/Observation 循环。
- 参考项目已经提供 provider tool call、ToolMessage Observation、多轮循环和有限历史
  的最小 ReAct 骨架。

## 主要差距

- 缺少独立、可扩展的 Route Agent 与 Handler Registry。
- 缺少由证据缺口驱动下一轮查询的有界 ReAct loop。
- 稀疏召回尚不是完全独立于向量候选的全语料召回通道。
- 当前重排主要是手工规则和线性打分，不等同于神经重排模型。
- 缺少针对循环终止、重复查询、路由错误、混合召回各阶段和降级行为的统一契约与评估。
- 当前工具只有简单名称列表，没有 Tool Catalog、工具级授权策略、结果 schema 校验和
  可恢复执行状态机；API 异常会直接中断当前 ToolNode。
- Core 同时存在大量小 policy/helper 文件和少数超大 node/service，职责与依赖边界
  不均衡。

## 阶段交付物

- 可扩展 Agent Router 与 Handler 协议。
- 统一 `AgentCoreService` façade、清晰依赖方向和渐进兼容迁移。
- 基础问答 ReAct Agent 的显式状态机和运行预算。
- 单一 `knowledge_base_search` 工具及三层检索实现。
- 独立 Tool Catalog 与 Agent Harness，支持无授权只读工具和未来需授权工具。
- 工具约束、类型/结果校验、错误分类、静默重试、checkpoint 和接续生成。
- 独立 Context Engineering：版本化系统提示词、Tool Catalog 投影、bounded conversation、
  结构化本轮工作状态、Evidence Context 与可恢复 Generation Cursor。
- 预留 Skill Catalog/Resolver 与受控动态提示词装配；本子阶段冻结协议，不要求实现具体
  业务 Skill。
- 过程和答案双通道流式输出：状态、公开 thinking 摘要、工具/证据/验证过程实时展示，
  最终 canonical answer 通过可恢复 answer delta 流式交付。
- 参考项目操作流的生产化版本：Question Frame、run-local transcript、Evidence
  Ledger、检索意图和确定性 Final Gate。
- Core node/policy/helper ownership 重整与结构质量门槛。
- 保留现有 Markdown 标题/递归切分，并为稀疏、稠密索引增加一致版本管理。
- API 兼容、trace、测试与离线评估门槛。

## 明确不在本阶段

- 不在需求阶段实现具体固定 workflow。
- 不重做 GOV.UK 抓取、正文清洗或现有标题递归切分算法。
- 不改变前端/BFF 的公共响应契约，除非后续实施发现不可避免并单独评审。
- 不以提示词代替确定性的权限、预算、证据和引用校验。

## 首个建议实施任务

先冻结 `RouteDecision`、`AgentHandler`、`ReactRunState`、
`ToolDefinition/ToolExecutionResult` 和 `KnowledgeBaseSearchInput/Output` 的
Pydantic 契约，再用纯假实现完成 Router、Harness 与 ReAct loop 的状态转换测试。这样
可以在接入真实检索和模型前验证边界、授权、恢复与终止条件。

## 参考设计

- `reference-project-react-analysis.md`：参考项目实际 ReAct 循环、可复用点、风险和目标
  模块映射。
- `core-runtime-refactor.md`：当前 Core 粒度证据、目标模块、依赖方向、归并原则和迁移
  顺序。
- `context-engineering.md`：新 Agent Core 的上下文信任层级、装配顺序、系统提示词、
  Tool Definition、对话历史、Working State、Generation Cursor、压缩与恢复契约。
- `streaming-output-contract.md`：公共 thinking/status/tool/evidence/verification/answer
  事件、脱敏边界、前端状态、断线恢复和流控契约。
- `implementation.md`：实际代码落点、兼容迁移、验证结果和部署级剩余风险。

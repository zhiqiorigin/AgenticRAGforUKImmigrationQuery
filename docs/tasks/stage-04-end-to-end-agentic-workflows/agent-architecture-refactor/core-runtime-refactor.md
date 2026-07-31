# Agent Core Runtime 重构设计

## 1. 范围升级

本子阶段从“替换 Agent 编排”升级为“重构 Agent Core Runtime”。ReAct、Router、Tool
Harness 和混合检索仍然是核心行为，但实施不能继续堆叠在当前碎片化的
`app/core/agent_v2` 结构上。

重构范围主要覆盖：

- `app/core/agent_v2` 的编排、状态、policy、tool wrapper、evidence 和 response 组装；
- Agent 与 `retrieval`、`rag`、`memory`、`rules`、`verification` 的边界；
- Core public entrypoint、依赖方向和兼容 façade；
- 与 Agent 行为相关的测试组织和 trace contract。

以下能力仍保持独立基础设施边界，不因“减少文件”被并入 Agent：

- LLM/embedding provider；
- GOV.UK ingestion；
- vectorization/chunking；
- persistence model/session；
- conversation memory persistence；
- deterministic fee/rule data；
- retrieval storage/index provider。

## 2. 当前结构证据

静态统计结果：

- `app/core`：117 个 Python 文件；
- 46 个文件不超过 40 行；
- 64 个文件不超过 80 行；
- `agent_v2/policies`：22 个 Python 文件，约 3057 行；
- `agent_v2/graph/nodes`：11 个 Python 文件，约 3642 行；
- `agent_v2/contracts`：6 个 Python 文件，约 598 行；
- `agent_v2/tools`：8 个 Python 文件，约 671 行。

同时存在大文件热点：

- `graph/nodes/query_understanding.py`：约 1190 行；
- `core/retrieval/reranker.py`：约 851 行；
- `core/retrieval/service.py`：约 837 行；
- `graph/nodes/critic.py`：约 640 行；
- `agents/safety_reflection.py`：约 624 行。

这不是单纯的“文件太多”，而是边界不均衡：

- 一部分只包装一个函数或一个非常小的规则；
- 另一部分 node 同时承担 orchestration、domain decision、prompt、provider call 和结果
  映射；
- graph builder 需要导入约 14 个内部模块；
- public `AgentV2Service` 直接构造多个 graph node；
- `AgenticRetrievalService` 反向依赖 graph node `QueryUnderstandingNode`；
- 同一 answer flow 横跨 node、agent、policy、contract、prompt、tool、runtime 多个目录。

## 3. 重构目标

### 3.1 Core 是可理解的运行内核

从 API 入口到最终回答，开发者应能通过少量能力模块追踪：

```text
AgentCoreService
  -> Router
  -> Handler
  -> Harness / Tool
  -> Evidence
  -> Response
```

不应为了理解一个 basic QA run 必须遍历几十个 policy 和 graph node 文件。

### 3.2 按能力内聚，不按方法拆文件

同一业务能力中共享状态、只被该能力使用、总是一起修改的函数应放在同一个模块。一个
private helper 不应仅因为“看起来可复用”就成为独立 policy 文件。

### 3.3 保留真正的边界

以下情况才值得独立模块/package：

- public/versioned contract；
- provider 或 infrastructure adapter；
- 权限/安全边界；
- 持久化生命周期；
- 被多个 handler 实际复用；
- 可以独立替换、独立失败或独立评估；
- 文件内部已经出现多个彼此独立的变化原因。

### 3.4 不以文件数或行数为唯一目标

目标是降低认知跳转、循环依赖和重复职责。不能为了压缩文件数制造 2000 行
`agent.py`，也不能为了满足行数限制继续拆出一函数文件。

## 4. 强制目录分组

### 4.1 基础模型 Provider 放在一起

LLM、embedding 和可复用的 model-backed rerank client 都属于模型访问层，统一放入
`model_providers/`。该目录负责 capability protocol、注册、配置解析、client 创建和
厂商 adapter，不负责 Agent 编排或检索策略。

同一厂商支持多个能力时，可以由一个 vendor module 提供多个 typed capability，避免
OpenAI/Ollama 的 client、鉴权和错误映射分别散落在 `llm/`、`embedding/` 和 retrieval
内部。

### 4.2 Agent 设计放在一起

Router、Handler、ReAct、Harness、Tool Catalog、Skill Catalog、Context Builder、Evidence Ledger、
Final Gate、prompt、state 和 response projection 统一归属 `agent_core/`。不再通过通用 `policies/`、
`agents/`、`graph/nodes/` 三套分类拆散同一个 Agent 用例。

新 Agent Core 不以旧 `agent_v2` GraphState 或 node 划分为设计输入。旧 graph 只承担迁移
对照和兼容验证；上下文、ReAct 与恢复契约先独立成立，再决定是否使用 LangGraph 承载
durable orchestration。

### 4.3 检索方法放在一个文件夹

Dense、Sparse、RRF、Neural Rerank 和 final evidence selection 统一放在
`retrieval/methods/`。`retrieval/pipeline.py` 只负责组合这些方法、预算、降级和 trace；
Agent、RAG service、tool wrapper 不得再实现自己的检索方法。

methods 目录按真正算法/失败域拆分，不按每个 helper 拆分。一个方法内部的
normalization、score conversion、dedup helper 应与该方法同文件。

## 5. 建议目标结构

最终名称可以在实施 spike 后微调，但逻辑边界建议收敛为：

```text
app/core/
  model_providers/
    contracts.py        Chat/Embedding/Rerank capability protocols
    registry.py         provider resolution、配置与创建
    openai.py           OpenAI-compatible capabilities
    ollama.py           Ollama capabilities
    deepseek.py         DeepSeek capabilities

  agent_core/
    service.py          public façade、依赖装配、API response 兼容
    contracts.py        run/route/handler/react/tool/evidence 公共 typed contract
    context.py          ContextEnvelope、装配、压缩、checkpoint 与生成游标
    skills.py           SkillDefinition、catalog、resolver 与受控 prompt 投影
    routing.py          Route Agent、Handler Registry、route validation
    react.py            Basic QA ReAct loop、QuestionFrame、iteration control
    harness.py          constraints、authorization、validation、retry/recovery
    tool_catalog.py     tool name/description/schema/policy 单一事实源
    evidence.py         EvidenceLedger、sufficiency、Final Gate、citation support
    response.py         terminal mapping、public state/event projection
    prompts.py          版本化 Router/ReAct/answer prompt contract

  retrieval/
    models.py           retrieval input/output/trace contract
    pipeline.py         只组合 methods、预算、降级与 trace
    methods/
      dense.py          dense candidate retrieval
      sparse.py         sparse/BM25/FTS candidate retrieval
      fusion.py         RRF、去重与稳定 tie-break
      neural_rerank.py  Top-N neural rerank method
      selection.py      threshold、source diversity、evidence budget
    indexing.py         active generation/version contract（如确有需要）

  memory/
  rules/
  vectorization/
  verification/
```

这不是要求每个名称必须成为单独文件，而是最大能力边界。若 `response.py` 很小且只被
service 使用，应合并进 `service.py`；若 `harness.py` 因 authorization/recovery 明显具有
独立生命周期，再拆成小 package。拆分决定必须有实际变化原因。

`model_providers/` 和 `retrieval/methods/` 中的具体文件可以依据实现规模合并，例如很小
的 `fusion.py` 与 `selection.py` 可以合并；但 `model_providers/`、`agent_core/`、
`retrieval/` 三类顶层所有权不得重新混放。

`context.py` 如果增长为多个独立变化域，可以拆为 `context/models.py`、`builder.py`、
`compaction.py` 和 `checkpoint.py`。具体契约见 `context-engineering.md`。

## 6. Core 依赖方向

允许的主要方向：

```text
api
  -> agent_core.service
      -> routing
      -> handlers/react
          -> harness
              -> tool_catalog
              -> domain tool implementations
          -> evidence
          -> memory projection

knowledge_base_search implementation
  -> retrieval.pipeline
      -> retrieval.methods
      -> model provider capability protocols
      -> storage

agent_core
  -> model provider capability protocols

model_providers
  -> external model SDK/API

domain tools
  -> rules / domain immigration services
```

禁止：

- service 导入 graph node；
- retrieval 导入 agent/handler；
- tool implementation 导入 API/BFF schema；
- policy/helper 通过反向 import 修改 orchestration；
- prompt 模块承载 deterministic domain rule；
- Standard RAG 与 Agent basic QA 各自实现不同的底层检索融合。
- Agent 直接 import OpenAI/Ollama/DeepSeek 具体实现；
- model provider 内实现 ReAct、RRF 或 evidence policy；
- retrieval method 重新放入 Agent tool/policy 文件。

## 7. Graph/LangGraph 使用原则

LangGraph 只用于真正需要可持久化、可等待、可恢复或跨 Handler 分支的边界，例如：

- route；
- handler dispatch；
- authorization wait/resume；
- workflow durable step；
- terminal publish。

Basic QA 内部每一个 query rewrite、tool dispatch、evidence check 和 response formatting
不必分别成为 graph node。ReAct Handler 可以作为一个拥有 typed local state 的可恢复
子运行，内部由明确循环驱动。

判断是否成为 graph node：

- 是否需要独立 checkpoint/resume？
- 是否存在外部等待或人工输入？
- 是否需要跨进程持久化？
- 是否是可观测的业务阶段，而非普通函数调用？

如果答案都是否，则优先作为能力模块内部方法。

## 8. Policy 重新归属

当前 `policies/` 不再作为默认放置目录。迁移时按所有权归并：

- query planning、answer points、query rewrite → `react.py` / question framing；
- tool policy、retry policy → `harness.py`；
- evidence adequacy/review/support → `evidence.py`；
- constrained output、markdown、final self-check → `evidence.py` 或 `service.py` 的 final
  publish pipeline；
- scope decision/dynamic route planning → `routing.py`；
- memory context → memory projector；
- retrieval profile/PRF → `retrieval` pipeline/profile。

只有被多个能力模块共同依赖且具有稳定公共语义的纯规则，才保留独立 policy module。

## 9. Contract 组织

避免“一种 dataclass 一个文件”，也避免所有 contract 塞进一个无边界文件。

建议按生命周期分组：

- request/routing；
- handler/react run；
- tool execution；
- evidence/final gate；
- public response/event。

内部临时类型放在拥有它的模块附近；只有跨模块或跨进程的类型进入公共
`contracts.py`。所有公共 contract 需要 schema version 和兼容策略。

## 10. 兼容迁移

### 10.1 保留 façade

`get_agent_v2_service()` 和现有 API 可以暂时代理到新的 `AgentCoreService`，保证 BFF、
frontend、脚本和 evaluation 不被一次性破坏。

### 10.2 垂直切片迁移

推荐顺序：

1. 冻结当前 API、event、citation 和 Agent V2 行为基线；
2. 创建最小 `agent_core` contracts/service façade；
3. 将基础模型 adapter 归并到 `model_providers/` 并保持旧 service adapter；
4. 迁移 Tool Catalog + Harness；
5. 迁移 basic QA ReAct 纵向切片；
6. 将算法归并到 `retrieval/methods/` 并接入统一 hybrid pipeline；
7. 迁移 evidence/final publish；
8. 接入 workflow handler；
9. 对照评估通过后删除旧 node/policy/provider 路径。

每一步保持一个可运行入口。禁止先移动全部文件、再集中修复 import 的大爆炸迁移。

### 10.3 删除标准

旧文件只有在以下条件全部满足后才能删除：

- 无生产 import；
- 无测试/evaluation 依赖；
- 新路径行为覆盖；
- API/public event 兼容；
- focused test 和回归评估通过；
- 未引用用户当前工作树中的未完成能力。

## 11. 结构质量门槛

- 不新增仅包含一个 trivial wrapper/private helper 的模块，除非它是明确 adapter/contract。
- public service 不得直接构造或导入 graph node。
- handler 不得直接访问 provider credential/session。
- graph state 只保留跨 durable boundary 的字段；iteration 局部状态留在 Handler。
- 同一 deterministic rule 只有一个 owner。
- Core package 不出现循环依赖。
- Tool Catalog、retrieval pipeline 和 evidence gate 均可用 fake provider 独立测试。
- 基础模型具体实现只存在于 `model_providers/`；
- Agent 设计只存在于 `agent_core/` 或明确的 compatibility adapter；
- Dense/Sparse/RRF/Neural Rerank/Selection 方法只存在于 `retrieval/methods/`；
- 一次 basic QA 行为的主要控制流应能在 `service.py`、`routing.py`、`react.py`、
  `harness.py`、`evidence.py` 五个能力入口内追踪。

## 12. 风险

- 当前工作树已有大量 Agent V2 改动，文件迁移容易覆盖并行开发。
- 结构重构与行为重构同时进行时，失败难以归因。
- 为减少文件数而合并可能制造新 God object。
- 旧 Standard RAG、Agent V2 和 evaluation 可能依赖内部实现而非 public service。
- LangGraph checkpoint/event 行为可能被无意改变。

缓解方式：

- 先增加 characterization tests；
- 结构和行为分阶段提交；
- 使用 façade 与 feature flag；
- 记录 dependency map；
- 每个垂直切片分别比较行为、trace、latency 和 citation。

# Stage 04 Agent Core Runtime 重构子阶段现状分析

## 检查范围

- `apps/backend-python/README.md`
- `app/core/agent_v2/service.py`
- `app/core/agent_v2/graph/`
- `app/core/agent_v2/tools/`
- `app/core/agent_v2/retrieval_service.py`
- `app/core/retrieval/`
- `app/core/vectorization/markdown_chunker.py`
- Agent V2、BM25、检索和 chunker 相关测试
- `agentic-rag/` 参考项目的 agent、tool、config、retriever、README 和测试

## 参考项目 ReAct 分析

Stage 目录中的 `agentic-rag/agent.py` 使用一个紧凑的消息驱动 ReAct：

1. system prompt + bounded history + current user query；
2. LLM 使用 provider-native Function Calling；
3. 有 tool calls 时逐个执行，并把关联 `tool_call_id` 的 ToolMessage 追加回 messages；
4. 继续调用 LLM，让模型根据 Observation 改写查询、调用 `get_document` 或结束；
5. 没有 tool call 时直接把 assistant content 当作 final answer；
6. 达到 `max_iterations` 时返回固定 fallback。

该控制流适合作为 Basic QA Handler 的骨架，尤其是 provider-native tool calls、
run-local tool transcript、多轮 query rewrite 和 persistent history 分离。

生产目标不会照搬以下行为：

- JSON 参数失败后用 `{}` 继续调用；
- backend 异常统一吞成空结果；
- 无 tool call 即无条件发布；
- 把完整检索结果写入 verbose log；
- 允许 `get_document` 无界注入全文；
- 只用 max iteration 控制所有预算。

目标映射和具体循环见 `reference-project-react-analysis.md`。

## 当前请求链路

当前 `AgentV2Service` 直接构建一个固定 `AgentV2Graph`。图包含 scope decision、
query understanding、tool dispatch/execution、evidence review、retrieval reflection、
answer 和 critic。证据不足时可以进行有限的 diagnostic/corrective retrieval，回答也可
进行一次 revision。

这说明项目已经具备 Agentic 状态、工具调用、证据控制和有界重试的基础，但主控制流仍
由预定义节点与 route function 固定。当前没有“先选 Handler，再由基础 QA Handler
运行通用 ReAct loop”的抽象。

## Core 模块粒度分析

`app/core` 当前有 117 个 Python 文件，其中 64 个不超过 80 行、46 个不超过 40 行。
Agent V2 内部有 22 个 policy 文件和 11 个 graph node 文件。大量小文件本身不是错误，
但当前许多文件只是一次转换、一个 wrapper 或一个很窄的 helper，而调用方仍需同时依赖
多个 policy，说明拆分没有真正降低耦合。

结构同时存在相反热点：`query_understanding.py` 约 1190 行，retrieval service/reranker
各约 800 行以上，critic 约 640 行。这说明当前不是整体“过细”，而是职责分配失衡：

- orchestration 被拆成很多 node；
- deterministic rule 被散落到通用 policies；
- 少数 node 又吸收大量 domain/prompt/provider/formatting 行为；
- public service 直接构造内部 node；
- retrieval service 反向依赖 query-understanding graph node。

目标不是简单合并文件，而是按 routing、ReAct、Harness、Evidence、Retrieval、Memory
和 Response 等能力重新确定 owner。详细方案见 `core-runtime-refactor.md`。

## 当前工具执行与 Harness 差距

当前 `tools/registry.py` 只维护 `AGENT_V2_TOOLS` 和按 name 查找的字典；工具的 schema
由各 `@tool` 装饰器分散定义，公共 label 又在 runtime event 模块单独维护。工具 name、
使用描述、input/output schema、权限、幂等、timeout 和 retry policy 尚未形成一个
版本化单一事实源。

当前 LangGraph `ToolNode` 使用 `handle_tool_errors=False`。这保留了错误因果，但 API
异常会直接冒泡，尚没有统一错误分类、结果 schema 验证、幂等静默重试、等待授权、
checkpoint 或中断后接续机制。

现有 `tool_policy.py` 已体现工具队列和部分 allowlist 思路，可作为 constraint policy
输入，但不能继续同时承担 Catalog、授权、执行器和恢复职责。

## 当前检索链路

`RetrievalService.search_with_trace` 当前会：

1. 对原始查询生成 embedding 并取得向量候选；
2. 取得词法/route/constraint 候选；
3. 在合并候选上计算 BM25；
4. 通过 `RetrievalReranker` 将 vector、BM25、RRF、metadata 和大量规则 boost
   合成一个分数；
5. 从有界窗口选择最终结果并输出 trace。

已有能力值得复用：

- vector/BM25 candidate limits；
- RRF 公式与多查询 rank fusion；
- route/namespace filtering；
- evidence diversity 和 final candidate gate；
- citation builder 与详细 trace。

与目标架构的主要差距：

- dense 与 sparse 当前不是清晰的并行独立 Retriever 接口；
- BM25 仍在候选池内计算，不能保证稀疏通道完全独立于向量候选；
- `RetrievalReranker` 是确定性规则/线性打分，不是真正的神经 reranker；
- 多阶段结果类型没有统一暴露 dense/sparse/RRF/neural 的完整分数和降级状态；
- 同步 SQLAlchemy Session 不能直接安全地在两个 async task 中并发共享。

## 当前索引构建

`MarkdownChunker` 已按 heading 层级切分 section，并在长 section 回退到递归/长度
切分，同时重复 heading prefix。chunk 元数据保留 section title/path 和 split index。
这符合本阶段“递归 + 标题切分先保留”的要求。

后续需要补齐的是：同一 chunk 的稠密/稀疏索引代次、analyzer/embedding/chunker 版本
和发布一致性，而不是先改切分算法。

## 测试现状

现有测试覆盖：

- Agent V2 不依赖 legacy agent；
- 当前图没有 LLM tool planning node；
- answer/critic 不直接导入 retrieval tools；
- Agentic retrieval 的一次重试；
- BM25 与大量 route/intent reranker 规则；
- Markdown heading path 与长 section 切分。

其中“没有 LLM tool planning node”与新 ReAct 架构目标直接冲突，实施时必须有意识地
替换为新的架构不变量，而不是简单让旧测试失效。

## 风险

- 神经重排增加延迟、成本、模型运维和 provider failure 风险。
- 独立 sparse 全语料检索可能需要 PostgreSQL FTS/index 迁移，不能只复用内存 BM25。
- Router 误分派可能让固定流程跳过确认或持久状态保护。
- ReAct 自主查询可能重复、漂移到错误 visa route 或扩大 namespace。
- 工具授权如果只写在 prompt 中，未来写操作可能绕过用户确认。
- 不区分幂等与非幂等重试可能造成重复副作用；checkpoint 恢复也可能重复执行已成功
  工具。
- “静默重试”如果不进入内部 trace，会隐藏 provider 稳定性和延迟放大。
- 当前工作树存在大量未提交改动，实施必须逐文件检查并避免覆盖并行工作。
- 结构重构与 ReAct/检索行为重构同时发生会增加回归归因难度，必须通过兼容 façade 和
  垂直切片拆开验证。

## Context Engineering 评估

现有 memory、accepted evidence、运行消息和回答校验已经形成了正确的安全方向，但它们
分别由不同模块投影，尚未形成新 Core 可复用的统一上下文契约。旧 GraphState 中的
`messages`、`system_prompt`、`previous_draft` 等字段只能说明当前实现，不应决定重构后的
Context Engineering。

新架构需要补齐：

- 版本化 `ContextEnvelope` 与唯一 `ContextBuilder`；
- 稳定 Core system prompt 和按 Handler 投影的 Tool Catalog；
- bounded conversation、confirmed facts 与 current request 的明确边界；
- 不包含私有思维链的结构化 `WorkingState`；
- 区分内部草稿进度与公开发送进度的 `GenerationCursor`；
- 确定性的 token budget、compaction、checkpoint 和 resume 规则。

完整设计与当前合理性结论见 `context-engineering.md`。

## 基线

本次只完成架构需求，没有运行 Python 测试或 Agent evaluation。实施前应先在当前数据和
provider 条件下冻结：

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agent_workflow_eval
```

并为 dense-only、sparse-only、当前 hybrid 和 Agent V2 保存可比较结果。

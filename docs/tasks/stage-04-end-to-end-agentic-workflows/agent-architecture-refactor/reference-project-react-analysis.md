# 参考项目 ReAct 操作流程与目标设计映射

参考目录：

`agentic-rag/`

该目录是本子阶段的只读设计参考，不作为生产模块直接导入
`apps/backend-python`。

## 1. 检查范围

- `agentic-rag/agent.py`
- `agentic-rag/tools.py`
- `agentic-rag/config.py`
- `agentic-rag/main.py`
- `agentic-rag/offline_retriever.py`
- `agentic-rag/README.md`
- `agentic-rag/README_LEGAL_INDEXING.md`
- `agentic-rag/test_simple.py`
- `agentic-rag/test_structured_backends.py`
- `agentic-rag/test_history_limit_zero.py`

## 2. 参考项目的实际运行流程

### 2.1 初始化

`AgenticRAG` 初始化时完成：

1. 从配置选择 LLM provider/model 并创建 OpenAI-compatible client；
2. 创建 `KnowledgeBaseTools`；
3. 初始化内存 conversation history；
4. 调用 `get_tool_definitions()` 取得 OpenAI Function Calling schema。

工具面包含：

- `knowledge_base_search(query)`；
- `get_document(doc_id)`。

### 2.2 上下文装配

每次 query 构建：

```text
system prompt
+ bounded conversation history
+ current user query
```

系统 prompt 要求只使用知识库、必要时多轮搜索、引用来源、没有证据就明确说明。持久历史
只在成功产生最终答案后追加当前 user 与 final assistant message；本轮 tool messages
不会写入后续会话历史。

`conversation_history_limit=0` 被明确处理成“不包含历史”，避免 Python `[-0:]` 意外
包含全部历史。

### 2.3 ReAct 主循环

参考项目的核心算法是消息驱动循环：

```text
messages = build(system + bounded history + user)
iterations = 0

while iterations < max_iterations:
    assistant_turn = LLM(messages, tools, tool_choice="auto")
    messages += assistant_turn

    if assistant_turn has tool_calls:
        for tool_call in tool_calls:
            arguments = parse JSON
            result = execute tool
            messages += ToolMessage(tool_call_id, result)
        continue

    persist user + final assistant
    return assistant content

return max-iteration fallback
```

在这个范式里：

- Thought 没有独立 schema，隐含在模型选择的 query/tool/final answer 中；
- Action 是 provider-native Function Calling；
- Observation 是带 `tool_call_id` 的 tool message；
- 模型通过下一轮选择“继续调用工具”或“不调用工具并输出答案”决定循环是否结束；
- 一轮可以返回多个 tool call，参考实现按顺序执行；
- `knowledge_base_search` 返回 Top-3 给模型，同时保留更多结果用于 verbose logging；
- 模型可以在搜索得到 `doc_id` 后调用 `get_document` 获取全文。

### 2.4 检索后端

同一工具根据配置切换 offline BM25、local hybrid API、Dify、RAPTOR 或 GraphRAG。local
模式请求 `mode=hybrid` 和 `rerank=true`，优先消费 reranked results，再回退 dense 或
sparse results。

这种 provider adapter 思路值得保留：Agent 只依赖一个稳定工具契约，不直接感知底层
检索实现。

## 3. 值得复用的设计

- 使用 provider-native tool call，而不是从自由文本解析 Action。
- assistant tool-call message 和对应 ToolMessage 都进入当前 run transcript，使下一轮
  可以观察真实执行结果。
- 模型可以根据上一轮 Observation 改写 query，形成多跳/多切面检索。
- 最大迭代数提供最基本的无限循环保护。
- 持久 conversation history 与本轮 tool transcript 分离。
- 搜索结果进入模型上下文时有数量限制，完整结果不全部塞进 prompt。
- Agent 依赖稳定知识库工具，检索 backend 可以替换。
- 简单问题可一轮结束，复杂问题才支付额外检索与模型调用成本。

## 4. 不能直接照搬的部分

### 4.1 终止过度依赖模型

模型不返回 tool call 就直接发布答案，没有独立 evidence sufficiency、answer-point
coverage 或 citation verification gate。模型可能过早停止或无证据回答。

### 4.2 Thought/Decision 不可审计

参考实现没有结构化记录本轮检索目标、evidence gap 或终止原因。verbose log 会打印完整
查询和全文结果，也不适合包含用户案例信息的生产环境。

### 4.3 参数校验不足

tool arguments JSON 解析失败后会退化成 `{}`，随后可能用空 query/doc_id 调用工具。
工具输入没有类型、领域、scope 或 cross-field validation。

### 4.4 错误语义丢失

多个 backend 捕获异常后返回空列表，Agent 无法区分：

- 真正没有检索结果；
- timeout；
- 429/5xx；
- provider 未配置；
- 返回格式错误。

外层 query 失败则直接返回包含异常文本的字符串，没有 retry、checkpoint 或安全错误
映射。

### 4.5 结果未验证

工具返回普通 dict，进入 prompt 前没有 output schema、scope、citation provenance、
内容大小或敏感字段校验。

### 4.6 上下文与引用风险

- `get_document` 可以把整篇文档塞进上下文，缺少 token/section 边界；
- 引用格式只由 prompt 要求，没有 claim-citation 映射校验；
- tool result 与 retrieved content 没有显式标记为不可信 data channel；
- full result verbose logging 可能泄露敏感上下文并放大日志量。

### 4.7 运行控制不足

只有 `max_iterations`，没有独立 tool-call、token、time、cost、重复查询、无新增证据和
cancellation budget；一轮多个 tool call 也没有并发、数量和去重策略。

## 5. UKVisaCompass 目标 ReAct 设计

目标设计保留参考项目的“assistant tool call → ToolMessage Observation → 下一轮”骨架，
但由 Router、Harness、Evidence Ledger 和 Final Gate 形成生产级控制面。

### 5.1 输入上下文

每个 basic QA run 使用以下分层上下文：

```text
Trusted instruction
  - versioned basic-QA system policy
  - visible tools generated from Tool Catalog
  - run budgets and output contract

Trusted runtime data
  - route decision
  - current user/case confirmed facts
  - knowledge-base and namespace scope

Bounded conversation data
  - recent user turns
  - published final answers
  - bounded summary with provenance

Current request
  - original user question
  - language and response preferences

Run-local data
  - validated tool observations
  - evidence ledger
  - structured evidence-gap feedback
```

历史 assistant answer 只说明系统以前说过什么，不作为当前 GOV.UK 政策证据。检索内容
始终放在 untrusted data channel。

### 5.2 Question Frame

进入循环前生成并验证 `QuestionFrame`：

- `answer_points`；
- 已知事实与缺失事实；
- 可能的 visa route/section；
- 风险级别；
- 初始搜索目标；
- 回答语言；
- 是否必须先澄清。

Question Frame 是结构化任务分解，不保存私有 chain-of-thought。它用于判断多轮检索是否
真的覆盖了问题，而不是强迫模型输出推理过程。

### 5.3 每轮协议

每轮 LLM 只能产生两种 provider turn：

1. 一个或多个 `knowledge_base_search` tool call；
2. 一个 `FinalAnswerCandidate` 或 `ClarificationCandidate`。

如果 provider 同时返回自由文本和 tool calls：

- tool calls 优先进入 Harness；
- accompanying text 不作为最终答案发布；
- 只保留安全的 `action_summary`，不记录或展示完整推理文本。

### 5.4 Action

基础问答 V1 只向模型暴露 `knowledge_base_search`。参考项目的 `get_document` 不作为
第二个基础工具直接开放；需要扩大上下文时，仍通过同一 search 工具表达：

- `retrieval_intent=discover`：首次发现相关 GOV.UK 页面/章节；
- `retrieval_intent=fill_evidence_gap`：针对未覆盖 answer point 收窄查询；
- `retrieval_intent=expand_source`：基于上一轮已返回的 source/document ID 获取相邻或
  更完整的有界 section evidence。

`expand_source` 只能引用当前 run 已验证 Observation 中存在的 source ID，不能请求任意
全文。工具继续返回有界 chunk/section，不直接把整篇页面注入模型。

默认每轮一个 search call。只有 Question Frame 明确存在互不相同的 answer point 时，
允许最多两个无副作用 search call；Harness 去重后可并行执行，并分别返回 ToolMessage。

### 5.5 Observation

每个 ToolMessage 使用版本化 `KnowledgeBaseSearchOutput`，包含：

- status/degraded/error；
- query 与 retrieval intent；
- bounded evidence items；
- citation/source metadata；
- dense/sparse/RRF/neural ranks；
- 新增覆盖的 answer points；
- unresolved gaps；
- conflicts；
- index freshness/version；
- retryability。

LLM 只接收裁剪后的 Observation；完整检索 trace 存在内部 trace store，不直接进入
prompt 或 verbose 用户日志。

### 5.6 Evidence Ledger

Harness 在模型外维护 `EvidenceLedger`：

- 按稳定 source/chunk ID 去重；
- 记录每个 answer point 的 accepted/rejected/contradictory evidence；
- 记录每条搜索 query、结果增量和失败；
- 区分候选 evidence 与 accepted evidence；
- 根据 index freshness 和 source authority 处理冲突；
- 为最终 claim-citation verification 提供输入。

模型不能自行把 rejected evidence 改为 accepted。

### 5.7 下一轮决策

工具执行后，Harness 将 Observation 追加到当前 run transcript，再调用模型。下一轮 query
必须来自：

- 未覆盖 answer point；
- route/section 不匹配；
- 证据冲突；
- source expansion；
- 上一轮工具的 retryable structured failure。

重复或语义近似 query、连续无新 evidence、越过 namespace 的 query 会在模型调用前由
Harness 阻止或转成终止/澄清。

### 5.8 候选答案与确定性 Final Gate

模型不调用工具只表示“提出结束”，不表示 run 已成功。`FinalAnswerCandidate` 必须经过：

1. output schema validation；
2. answer-point coverage；
3. claim-citation mapping；
4. citation 是否属于 accepted evidence；
5. route/user-fact consistency；
6. unsupported claim 与安全检查。

结果：

- `accept`：发布答案并持久化 user + verified final answer；
- `retry`：生成结构化 evidence gap，作为受信 control feedback 进入下一轮；
- `clarify`：缺少只能由用户提供的事实；
- `partial`：预算耗尽但已有明确可支持内容；
- `refuse/fail`：无安全回答路径。

Final Gate 最多触发受预算约束的额外检索轮，不能形成无限“答案—否决”循环。

### 5.9 Transcript 与 Memory

当前 run transcript 包含：

- assistant tool-call envelope；
- validated ToolMessage；
- evidence-gap control feedback；
- final candidate 与 gate decision 引用。

持久 conversation memory 只写入：

- user message；
- verified published final answer；
- 允许保存的 confirmed facts/summary。

tool arguments、retrieved chunks、内部错误、候选答案和失败轨迹不进入长期 conversation
memory。

### 5.10 具体循环伪代码

```text
state = initialize(question_frame, budgets, evidence_ledger)
messages = build_bounded_context(state)

while state.can_continue:
    turn = model.invoke(messages, tools=harness.visible_tools)
    state.record_provider_turn(turn)

    if turn.tool_calls:
        calls = harness.resolve_validate_authorize(turn.tool_calls)
        observations = harness.execute(calls)
        evidence_ledger.ingest(observations)
        messages += normalized_tool_messages(observations)
        state.finish_iteration()
        continue

    candidate = parse_final_or_clarification(turn)
    gate = final_gate.evaluate(candidate, evidence_ledger, question_frame)

    if gate.accept:
        return publish_verified_answer(candidate, gate.citations)

    if gate.retry and state.can_continue:
        messages += trusted_evidence_gap_feedback(gate)
        state.finish_iteration()
        continue

    return safe_terminal_response(gate)

return budget_terminal_response(state, evidence_ledger)
```

## 6. 参考项目到目标模块的映射

| 参考项目 | 目标模块 | 处理方式 |
| --- | --- | --- |
| `AgenticRAG.query()` while loop | `BasicQAReactHandler` | 保留消息驱动循环，改为显式 typed state |
| `_build_messages()` | `HarnessContextBuilder` | 分层可信/不可信上下文并按 token budget 裁剪 |
| `get_tool_definitions()` | `ToolCatalog` | 从单一 typed catalog 生成 provider schema |
| `_execute_tool()` | `ValidatedToolExecutor` | 增加约束、授权、input/output validation、retry |
| `KnowledgeBaseTools` backend switch | `KnowledgeBaseSearchService` provider boundary | 保留稳定接口，接入三层混合检索 |
| search Top-3 to LLM | `ObservationProjector` | 按 token/evidence budget 投影，不固定依赖 3 |
| `get_document()` | search `expand_source` intent | 收敛为单工具、有界 section expansion |
| `conversation_history` | `ConversationMemoryProjector` | 只投影已发布回答和有来源事实 |
| `max_iterations` | `RunBudget` | 扩展为 step/tool/token/time/cost budgets |
| no tool call = final | `FinalAnswerCandidate` | 必须再经过 deterministic Final Gate |
| verbose full trajectory | internal structured trace | 脱敏，不记录 CoT 和不必要全文 |
| empty list on API error | `ToolExecutionError` | 区分 no-result、retryable、terminal、degraded |

## 7. 验证重点

- 一轮 search 后直接通过 Final Gate；
- 多 answer-point 问题产生不同的第二轮 query；
- `expand_source` 只能使用上一轮 source ID；
- provider 返回多个 tool call 时执行数量、去重和并行边界正确；
- JSON/schema 错误不调用真实工具；
- search no-result 与 API failure 不混淆；
- 模型过早给出答案时 Final Gate 能触发 evidence-gap retry；
- accepted evidence 足够但 optional expansion 失败时可降级完成；
- max iteration、tool-call、time 和 token budget 均能独立终止；
- persistent memory 不含 tool transcript、候选答案或 retrieved content；
- 不向用户或日志暴露 chain-of-thought。

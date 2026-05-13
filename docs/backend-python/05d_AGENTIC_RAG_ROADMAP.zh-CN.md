# Agentic RAG 路线图与实现记录

## 当前状态

当前已完成到：

```text
Conversation Memory
+ Missing Facts State Machine
+ Multi-turn Evaluation
```

核心能力：

- Router / fact extraction / tool selection。
- Structured fee rule 已从 family 单条规则扩展为可按 facts 匹配的费用规则层。
- Namespace-aware retrieval。
- Offline evaluation 扩展。
- Citation verifier 第一版。
- 轻量多轮上下文。
- `conversation_id` 级别持久化记忆。
- 避免重复追问已问过的 missing fact。

## 已完成能力

### 1. Router 基础

已完成：

- `AgentRouter`
- `UserFactExtractor`
- `ToolSelector`
- `agent_state.intent`
- `agent_state.selected_tool`
- `agent_state.extracted_facts`

### 2. Structured Fee Rule

已完成：

- `FeeRuleService`
- `fee_rules.json`
- family outside-UK / inside-UK fee rule
- Standard Visitor 6-month fee rule
- Student visa application fee rule
- deterministic fee answer
- fee answer citation

当前覆盖已包含 family、visitor、student 的常见费用问法；后续仍需要扩展 work fee、child/ dependant 细分、优先服务费和 IHS 等复杂费用。

### 3. Namespace-Aware Retrieval

已完成：

- category -> namespace mapping。
- `selected_namespace` 写入 route state 和 `agent_state`。
- RAG / Retrieval 接收 namespace。
- 第一版用 `DocumentChunk.category` metadata filter 实现。

当前 namespace 与 category 等价：

```text
family-visas -> family-visas
work-visas -> work-visas
student-visas -> student-visas
tourist-short-stay-visas -> tourist-short-stay-visas
```

### 4. Offline Evaluation

已完成：

- `results.json`
- `results.csv`
- `summary.json`
- `summary.svg`
- wrong-fee rate
- multi-turn `turns` case
- student / work / visitor multi-turn cases
- turn count / turn sequence accuracy

当前 summary 覆盖：

```text
category_accuracy
intent_accuracy
namespace_accuracy
tool_selection_accuracy
clarification_accuracy
missing_facts_accuracy
asked_missing_facts_accuracy
next_question_accuracy
fact_extraction_accuracy
rule_match_accuracy
verification_status_accuracy
citation_accuracy
answer_contains_accuracy
wrong_fee_rate
turn_count_accuracy
turn_sequence_accuracy
```

### 5. Citation Verifier

已完成轻量规则型 verifier：

```text
approved
needs_citation
unsupported
not_applicable
```

当前规则：

- clarification -> `not_applicable`
- vector answer 无 citation -> `needs_citation`
- vector answer 有 citation -> `approved`
- fee rule 必须匹配 rule id、citation 和 fee amount

它是 Runtime Evaluation Agent 的基础，但还不是完整 entailment verifier。

### 6. Lightweight Multi-turn Context

已完成调用方传入式上下文：

```text
category
known_facts
prior_intent
```

Router 会合并上一轮 facts 和当前用户输入，再判断 missing facts。

### 7. Conversation Memory

已完成后端持久化记忆：

```text
conversation_id
ConversationMemoryService
Conversation / Message persistence
asked_missing_facts
next_question selection
```

职责边界：

```text
AgentService
  route -> clarify / fee_rule / vector_retrieval -> verify -> response

ConversationMemoryService
  load(conversation_id) -> category / prior_intent / known_facts / asked_missing_facts
  persist(response) -> Conversation / Message / agent_state
```

## 当前主要文件

```text
app/core/agent/service.py
app/core/agent/router.py
app/core/agent/fact_extractor.py
app/core/agent/tool_selector.py
app/core/agent/fee_rule_service.py
app/core/agent/citation_verifier.py
app/core/agent/conversation_memory.py
app/core/rag/service.py
app/core/retrieval/service.py
app/evaluation/run_agent_system_eval.py
```

## 测试覆盖

当前覆盖：

- Router route state。
- Immigration domain rules。
- Fee rule matching。
- Citation verifier。
- Evaluation summary。
- Multi-turn evaluation cases。
- Conversation memory service。
- AgentService conversation memory。
- `/api/chat/agentic` endpoint contract。

最近验证：

```text
python -m pytest
44 passed
```

## 下一阶段建议

优先级从高到低：

1. 继续扩展 fee rules：work fee、child / dependant 细分、priority / super priority、IHS。
2. 增加显式 `turn_index`。
3. 增加 conversation API：list / history / delete / rename。
4. 将 CitationVerifier 升级为 Runtime Evaluation Agent。
5. 在 Policy QA 稳定后拆 Content Generation Agent。
6. 增加 PostgreSQL service integration test。

## 当前不优先做

- Knowledge graph。
- 多 agent 自主协作。
- LLM-based router 全替换。
- 完整 entailment verifier。
- Content Generation Agent。

这些可以作为 Policy QA 稳定后的增强。

## Conversation Memory 修复记录

本轮已修复：

1. 当前问题 category 优先  
   如果当前问题能明确识别新 category，会优先使用当前问题 category；只有当前问题无法识别时才 fallback 到 memory category。

2. 明确 `conversation_id` 错误语义  
   非法 UUID 返回 400；格式正确但不存在的 conversation 返回 404。

3. 事务边界外移  
   `ConversationMemoryService.persist()` 不再直接 `commit()`，只执行 `add/flush`；API 层负责 commit / rollback。

4. 最新 assistant message 读取更稳定  
   读取 memory 时使用 `created_at desc, id desc` 排序。

5. 结构化 missing fact state  
   新增 `asked_missing_fact_keys`，内部状态机用 fact key 判断已问过的缺失项，例如 `relationship`、`application_location`。`asked_missing_facts` 仍保留为展示和调试文本。

仍待后续优化：

1. 还没有显式 `turn_index` 字段。当前二级排序已经比单纯 `created_at` 更稳，但长期建议增加 turn index。

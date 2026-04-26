# Agentic RAG Router 与工具

## 职责边界

当前系统把“理解问题”和“执行工具”拆开：

```text
AgentService
  -> ConversationMemoryService
  -> AgentRouter
     -> detect_category
     -> detect_intent
     -> extract_user_facts
     -> missing_required_facts
     -> ToolSelector
  -> selected tool execution
  -> CitationVerifier
```

`AgentRouter` 只生成 route state，不直接访问数据库，不执行 retrieval，也不生成最终回答。

## Router 输出

```text
category
selected_namespace
intent
extracted_facts
missing_facts
selected_tool
```

当前 `selected_namespace` 与 category 等价，用现有 `DocumentChunk.category` metadata filter 实现 namespace-aware retrieval。

## 支持的类别

```text
family-visas
work-visas
student-visas
tourist-short-stay-visas
```

类别识别当前基于关键词启发式。后续可以升级为 rule + embedding + LLM hybrid router。

## 支持的意图

```text
fees
documents
eligibility
general
```

意图会影响 missing facts 策略。例如：

- family fee 需要 relationship 和 application location。
- Skilled Worker eligibility 需要 sponsor/job offer 和 salary/occupation。
- Student documents 如果已有 CAS，不强制澄清。
- Visitor general/eligibility 通常需要 purpose 或 duration。

## 当前工具

```text
clarification
fee_rule
vector_retrieval
```

选择原则：

- 缺少必要 facts -> `clarification`
- 命中结构化费用规则 -> `fee_rule`
- 需要政策解释或规则未覆盖 -> `vector_retrieval`

## Clarification

澄清逻辑不直接让模型猜答案。系统会：

1. 根据 category + intent 判断缺失 facts。
2. 选择一个 `next_question`。
3. 把已问过的问题记录到 `asked_missing_facts`。
4. 下一轮优先追问尚未问过的缺失项。

这样可以避免多轮对话中反复问同一个问题。

## Structured Rule Lookup

当前最小规则：

```text
family-visas
+ fees
+ relationship in [spouse, partner, parent, child]
+ application_location = outside_uk
-> family_partner_parent_child_outside_uk
```

费用问题优先走结构化规则，因为金额和适用条件不适合让 LLM 猜。

## Vector Retrieval

当规则未覆盖或问题属于政策解释时，Agentic RAG 会调用 RAGService，并传入：

```text
category
namespace
```

Standard RAG 不强制使用 namespace，Agentic RAG 使用 Router 选择的 namespace 缩小检索范围。

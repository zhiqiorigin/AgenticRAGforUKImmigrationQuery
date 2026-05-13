# Agentic RAG 概览

## 定位

当前 Agentic RAG 是面向英国移民政策问答的轻量 agentic layer。它不是完整多智能体系统，也不是自主规划系统；它的核心目标是让 Policy QA 更可靠：

- 先理解签证类别和用户意图。
- 判断是否缺少关键事实。
- 信息不足时先澄清。
- 信息足够时选择合适工具。
- 输出可解释的 `agent_state`。
- 对引用和结构化答案做基础校验。

## 当前流程

```text
User question
  -> AgentService
     -> ConversationMemoryService.load()
     -> AgentRouter.route()
        -> category / namespace
        -> intent
        -> extracted_facts
        -> missing_facts
        -> selected_tool
     -> execute selected tool
        -> clarification
        -> fee_rule
        -> vector_retrieval
     -> CitationVerifier
     -> ConversationMemoryService.persist()
  -> answer + citations + agent_state
```

## 当前已支持能力

- `family-visas`、`work-visas`、`student-visas`、`tourist-short-stay-visas` 类别识别。
- `fees`、`documents`、`eligibility`、`general` 意图识别。
- 基于 facts 的澄清判断。
- namespace-aware retrieval。
- 最小 family visa fee rule。
- citation verifier 第一版。
- `conversation_id` 级别的多轮记忆。
- 避免重复追问同一个 missing fact。
- 离线 evaluation，包含多轮 case 和 summary 指标。

## 主要模块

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

## Agent State

`agent_state` 是解释层，用于前端调试、evaluation 和论文分析。

核心字段：

```json
{
  "mode": "agentic",
  "needs_clarification": true,
  "intent": "fees",
  "selected_categories": ["family-visas"],
  "selected_namespace": "family-visas",
  "selected_tool": "clarification",
  "matched_rule_id": null,
  "extracted_facts": {},
  "missing_facts": [
    "What is your relationship to the person you want to join in the UK?",
    "Are you applying from inside or outside the UK?"
  ],
  "asked_missing_facts": [
    "What is your relationship to the person you want to join in the UK?"
  ],
  "next_question": "What is your relationship to the person you want to join in the UK?",
  "verification_status": "not_applicable"
}
```

## 当前边界

- Router 仍是启发式规则，不是 LLM router。
- Structured rules 目前主要覆盖最小 family fee 场景。
- Citation verifier 是轻量规则型校验，不是完整 entailment verifier。
- Conversation memory 保存的是 agent facts/state，不是完整长期用户画像。
- Content Generation Agent 和 Runtime Evaluation Agent 仍属于后续阶段。

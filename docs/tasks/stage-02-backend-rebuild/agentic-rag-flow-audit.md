# Agentic RAG Flow Audit

Date: 2026-05-21

Scope: Stage 02 phase 2, reviewing the current `apps/backend-python`
Agentic RAG flow without behavior changes.

## Files Inspected

- `apps/backend-python/app/api/chat.py`
- `apps/backend-python/app/schemas/chat.py`
- `apps/backend-python/app/schemas/citation.py`
- `apps/backend-python/app/core/agent/service.py`
- `apps/backend-python/app/core/agent/router.py`
- `apps/backend-python/app/core/agent/fact_extractor.py`
- `apps/backend-python/app/core/agent/tool_selector.py`
- `apps/backend-python/app/core/agent/fee_rule_service.py`
- `apps/backend-python/app/core/agent/citation_verifier.py`
- `apps/backend-python/app/core/agent/conversation_memory.py`
- `apps/backend-python/app/core/rag/service.py`
- `apps/backend-python/app/core/rag/citation_builder.py`
- `apps/backend-python/app/core/rag/prompts.py`
- `apps/backend-python/app/core/retrieval/service.py`
- `apps/backend-python/app/domain/immigration/categories.py`
- focused tests under `apps/backend-python/tests/`

## Current Request And Response Path

`POST /api/chat/agentic` accepts `RAGQueryRequest` and passes the request to
`AgentService.query`. The endpoint commits on success and maps invalid or
missing conversation IDs to `400` and `404` respectively.

`RAGQueryRequest` currently carries:

- `question`
- `top_k`
- `knowledge_base_id`
- `conversation_id`
- optional caller-provided `category`
- optional caller-provided `known_facts`
- optional caller-provided `prior_intent`
- optional `system_prompt`

`AgentService.query` then:

1. loads persisted conversation memory if a `conversation_id` is supplied;
2. detects or reuses a visa category;
3. merges persisted facts with caller-provided facts when the active category
   matches memory;
4. routes the turn through `AgentRouter`;
5. returns one of three paths:
   - clarification response;
   - deterministic fee-rule response;
   - vector retrieval fallback through `RAGService`;
6. verifies citations or citation applicability;
7. persists user and assistant messages with `agent_state`;
8. returns `RAGQueryResponse`.

## Current Agent Flow

### Routing

`AgentRouter` chooses a category with `detect_category`, chooses an intent with
`detect_intent`, extracts facts with `extract_user_facts`, calculates missing
facts, and delegates tool choice to `ToolSelector`.

The category detector is keyword based. Current explicit categories are:

- `work-visas`
- `student-visas`
- `family-visas`
- `tourist-short-stay-visas`

The intent detector is also keyword based and currently returns:

- `fees`
- `documents`
- `eligibility`
- `general`

### Tool Selection

`ToolSelector` uses a simple priority order:

1. if required facts are missing, select `clarification`;
2. if intent is `fees` and category is one of the supported fee-rule
   categories, select `fee_rule`;
3. otherwise select `vector_retrieval`.

Supported deterministic fee-rule categories are currently:

- `family-visas`
- `student-visas`
- `tourist-short-stay-visas`

### Clarification

Clarification returns a fixed safe answer and stores the next missing fact in
`agent_state.next_question`. `AgentService` tracks both asked question text and
normalized missing-fact keys to avoid asking the same missing fact immediately
again during a conversation.

### Fee Rules

`FeeRuleService` loads `fee_rules.json`, matches by category, intent, and exact
fact values, then returns a templated answer plus a rule-backed citation. The
fee-rule path avoids LLM generation and can be verified deterministically.

### Vector Retrieval

`RAGService` searches vector chunks, builds citations from retrieval results,
adds an optional grounding hint for one family-partner fee case, builds a
GOV.UK-grounded prompt, and calls the configured LLM provider.

`RetrievalService` embeds the query, filters by `knowledge_base_id` and
category/namespace, orders by vector distance, retrieves a larger candidate set,
then reranks in Python with title and visa phrase boosts.

### Citation Verification

`CitationVerifier` currently:

- marks clarification responses as not applicable;
- rejects answers with no citations;
- verifies fee-rule answers have the matched rule citation and expected amount;
- approves vector retrieval answers when at least one citation is attached.

### Conversation Memory

`ConversationMemoryService` loads the latest assistant message with
`agent_state`, extracts the last selected category, prior intent, extracted
facts, and asked clarification facts, and persists every turn as user and
assistant `Message` records.

## Strengths To Preserve

- Policy-answer behavior is contained in `apps/backend-python`.
- Clarification has priority over fee lookup and retrieval when required facts
  are missing.
- Deterministic fee rules bypass the LLM for supported exact fee answers.
- Agent responses expose useful diagnostic state through `agent_state`.
- Conversation memory supports multi-turn fact collection and category switching.
- Current tests cover router behavior, fee rules, citation verification,
  conversation memory, the agentic endpoint, and evaluation summaries.

## Weak Points

### 1. Fact keys are not fully normalized

`fact_extractor.py` records work salary as `has_salary` and occupation as
`has_occupation_code`, while `categories.py` also recognizes
`has_salary_or_occupation`. `MISSING_FACT_KEYS` maps the work salary question to
`salary_or_occupation`, which is not itself a persisted fact key. This works for
some tested paths but makes multi-turn clarification state harder to reason
about and easier to regress.

Risk: repeated or skipped clarification for work eligibility, especially when a
user answers salary and occupation details across multiple turns.

### 2. Rule fallback loses the reason for failure

When `ToolSelector` chooses `fee_rule` but `FeeRuleService.match` returns no
rule, `AgentService` silently falls back to vector retrieval and rewrites
`selected_tool` to `vector_retrieval`. The response does not show that a fee
rule was attempted and missed.

Risk: weak diagnostics for wrong-fee cases and unclear prioritization for new
rules.

### 3. Vector-answer verification is shallow

For vector retrieval, `CitationVerifier` approves any answer with at least one
citation. It does not check whether cited snippets support the answer, whether
the answer includes unsupported fees, or whether citations match the selected
route/category.

Risk: unsupported or cross-route claims can look approved if retrieval returned
any citation.

### 4. Category and intent detection are keyword-only

Category and intent routing depends on a small keyword set. This is predictable
and testable, but it misses common UK immigration topics such as dependants,
IHS, priority service, graduate route, health and care worker, settlement/ILR,
refusals, and biometric appointments unless the query happens to hit existing
keywords.

Risk: broad policy questions can route to `general` with no namespace, causing
retrieval across all imported data and making wrong-route context more likely.

### 5. Clarification answer and next question are split

The user-facing clarification answer is always the same fixed sentence, while
the actual question is only in `agent_state.next_question`. This may be fine for
frontend rendering, but direct API consumers may miss the next question if they
only display `answer`.

Risk: poor API ergonomics and possible broken clarification UX outside the
current intended frontend flow.

### 6. Retrieval reranking is heuristic and data-dependent

Retrieval uses a title boost and visa phrase boost after vector search. The
heuristics are useful, but they are not currently tied to a repeatable retrieval
test over representative GOV.UK chunks.

Risk: similar route names can cross-contaminate retrieval results, especially
where titles overlap or imported category metadata is inconsistent.

### 7. Memory uses only the latest assistant state

Conversation memory loads only the latest assistant message with `agent_state`.
That keeps implementation simple, but it means any mistaken extracted fact in
the latest turn becomes the full active memory. There is no confidence, source,
or explicit user-confirmation model for facts.

Risk: incorrect or stale facts can persist until category changes or caller
overrides them.

## Recommended Next Work

No runtime behavior was changed in this phase. Recommended follow-up order:

1. Select evaluation metrics and run or record the current baseline before
   changing architecture.
2. Add diagnostic fields for attempted tool and fallback reason before changing
   fallback behavior.
3. Normalize missing-fact and extracted-fact keys for work eligibility.
4. Strengthen vector-answer verification from "has citation" toward support
   checks that can catch wrong-route, wrong-fee, and unsupported-claim cases.
5. Add broader route and intent coverage only after metrics identify the most
   valuable cases.
6. Add retrieval tests with representative chunks for route/title confusion.

## Verification

No tests were run for this audit because it only adds documentation and updates
task status. The next behavior-changing task should run `python -m pytest` from
`apps/backend-python`, and RAG/policy behavior changes should run the relevant
Agentic RAG evaluation when local model and vector data are available.

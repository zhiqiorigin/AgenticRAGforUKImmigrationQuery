# Agentic RAG Redesign

Status: LangChain/LangGraph migration implemented. `/chat/agentic`, direct CLI,
and evaluation are wired directly to Agent V2. The legacy `app/core/agent`
package has been removed and is not a supported compatibility path.

Architecture snapshot: 2026-06-20. The runtime structure below reflects the
current code. The answer-quality changes described under **Known Gaps And Next
Architecture Increment** are planned work from the `short_15_1` review, not
implemented behavior.

This document summarizes the current RAG baseline and Agentic RAG v2 technical
architecture.

## RAG Baseline

```text
User Question
  |
  v
RAGService
  |
  +-- RAGRouteHintResolver
  |     +-- add high-confidence category / namespace hints
  |     +-- examples: global-talent, prove-right-to-rent, claim-asylum
  |
  +-- RetrievalService.search()
  |     +-- query expansion
  |     +-- vector retrieval
  |     +-- lexical / BM25 candidate recall
  |     +-- reranker scoring
  |
  +-- RAGEvidenceGuard
  |     +-- remove clearly adjacent-topic evidence
  |     +-- keep all positive direct evidence
  |
  +-- CitationBuilder
  |     +-- convert retained retrieval results into citations
  |
  +-- Prompt Builder
  |     +-- build GOV.UK-grounded prompt from retained evidence
  |
  +-- LLM Generate
  |
  v
RAGQueryResponse(answer, citations, agent_state.mode="rag")
```

Core files:

- `apps/backend-python/app/core/vectorization/service.py`
- `apps/backend-python/app/core/vectorization/markdown_chunker.py`
- `apps/backend-python/app/core/vectorization/chunker.py`
- `apps/backend-python/app/core/rag/service.py`
- `apps/backend-python/app/core/rag/prompts.py`
- `apps/backend-python/app/core/rag/evidence_guard.py`
- `apps/backend-python/app/core/rag/route_hints.py`
- `apps/backend-python/app/core/retrieval/service.py`
- `apps/backend-python/app/core/retrieval/reranker.py`

Current behavior:

- Standard RAG is a single-pass pipeline, not a multi-agent system.
- It uses route hints before retrieval when the question has high-confidence
  page or namespace signals.
- It uses the shared hybrid retrieval service, so vector, lexical/BM25,
  expansion, and reranking are all inside `RetrievalService.search()`.
- It no longer applies a second context selector before prompt generation.
- `RAGEvidenceGuard` only removes clearly off-topic evidence and keeps all
  positive direct evidence for the prompt and citations.

### Indexing And Chunking

GOV.UK documents are vectorized by `VectorizationService`.

```text
SourceDocument.content
  |
  v
TextCleaner.clean()
  |
  v
if metadata.text_format == "markdown":
    MarkdownChunker
else:
    Recursive Chunker fallback
  |
  v
embedding text = title + topic + category + category path + section path + URL + chunk content
  |
  v
embed_documents()
  |
  v
DocumentChunk rows
```

Default chunk settings:

```text
default_chunk_size: 1000
default_chunk_overlap: 200
length_function: len
```

Important: chunk size and overlap are character-based, not token-based.

Markdown chunking rules:

- split markdown by headings `#` through `######`;
- text before the first heading becomes a chunk under the document title;
- each heading section keeps:
  - `section_title`;
  - `section_path`;
  - `section_level`;
  - `section_split_index`;
- if a heading section is shorter than `chunk_size`, keep it as one chunk;
- if a heading section is longer than `chunk_size`, split it with
  `RecursiveCharacterTextSplitter`;
- every split from a long section gets the heading prefix repeated, so the
  chunk keeps GOV.UK section context.

Example:

```text
## Eligibility

### Documents

- Passport
```

The `Documents` chunk content starts with:

```text
## Eligibility

### Documents
```

Non-markdown fallback:

- uses `RecursiveCharacterTextSplitter`;
- default size `1000`;
- default overlap `200`;
- stores the document title as `section_title`.

Each stored `DocumentChunk` includes:

```text
chunk_index
section_title
content
content_hash
embedding
token_count
url
category
metadata_json.topic_name
metadata_json.topic_slug
metadata_json.category_path
metadata_json.section_path
```

### Retrieval Defaults

Request-level defaults:

```text
RAGQueryRequest.top_k: 10
allowed top_k range: 1..20
settings.default_top_k: 10
settings.public_citation_top_k: 5
```

Both RAG baseline and Agentic RAG v2 pass the request `top_k` into
`RetrievalService.search()`. If no `top_k` is provided, standard RAG uses
`settings.default_top_k`.

Retrieval candidate flow:

```text
query
  |
  v
expand_retrieval_query(query)
  |
  v
embed expanded query
  |
  +-- vector candidates
  |     configured limit = 30
  |
  +-- lexical candidates
        configured limit = 40
        if namespace/category exists:
          search only that physical namespace/category
        else:
          search globally
        terms = first 16 BM25 tokens
        fields = title OR section_title OR content ILIKE term
  |
  v
deduplicate candidates by chunk id
  |
  v
BM25 score over combined vector + lexical candidates
  |
  v
RetrievalReranker score
  |
  v
return min(requested top_k, configured rerank limit 8)
  |
  v
RetrievalEvidenceSelector
  +-- configured final evidence limit = 5
  +-- maximum evidence chunks per URL = 2
```

Namespace/category filtering:

```text
DocumentChunk.category == retrieval_category
OR metadata_json.topic_name == retrieval_category
OR metadata_json.topic_slug == retrieval_category
```

Reranking uses:

- vector distance score;
- BM25 score;
- reciprocal-rank style vector/BM25 rank features;
- title boost;
- intent/section-path boost;
- route-specific adjustments;
- generic route/intent mismatch penalties.

`RetrievalService.search()` returns at most the configured rerank limit. A
scoped request does not silently add global BM25 candidates. Global or alternate
namespace retrieval is an explicit Agentic retry decision and is recorded in
the retrieval plan and trace.

For Agentic RAG, `RAGEvidenceGuard` first removes clearly off-topic results and
`RetrievalEvidenceSelector` then applies the final evidence budget and per-URL
diversity limit. Standard RAG shares the retrieval and evidence-guard services,
but remains a single-pass pipeline.

Retrieval configuration is owned by `RetrievalPipelineConfig` and environment
settings:

```text
RETRIEVAL_VECTOR_CANDIDATE_LIMIT=30
RETRIEVAL_BM25_CANDIDATE_LIMIT=40
RETRIEVAL_RERANK_LIMIT=8
RETRIEVAL_EVIDENCE_LIMIT=5
RETRIEVAL_MAX_EVIDENCE_PER_URL=2
```

## Agentic RAG v2

Agentic RAG v2 uses a compact three-agent LangGraph. LangGraph owns workflow
state and conditional routing, LangChain messages carry agent/tool activity,
and LangChain structured tools provide model-native function calling. The
workflow remains bounded rather than becoming an open-ended ReAct loop.

```text
User Question
  |
  v
AgentV2Service
  |
  v
Compiled LangGraph StateGraph
  |
  +-- query_understanding node
  |     +-- classify category / intent
  |     +-- extract facts and missing facts
  |     +-- choose approved route namespace
  |     -> QueryPlan + RetrievalPlan + policy-approved tool queue
  |
  +-- tool_planning node
  |     +-- model emits AIMessage.tool_calls
  |
  +-- LangGraph ToolNode
  |     +-- ToolRuntime injects graph state and request context
  |     +-- StructuredTool executes rule/retrieval service
  |     +-- Command updates tool results and matching ToolMessage
  |     -> repeat bounded queue or assemble RetrievalBundle
  |
  +-- evidence_answer_agent node
  |     +-- filter evidence and select citations
  |     +-- generate grounded draft
  |     +-- apply critic revision instruction on the revision path
  |     -> EvidencePack + DraftAnswer + AIMessage
  |
  +-- critic_agent node
  |     +-- approve / retry / revise / clarify / refuse
  |     -> CriticDecision + AIMessage
  |
  +-- conditional graph edges
        +-- retry_retrieval -> max 1 -> query_understanding
        +-- revise_once -> max 1 -> evidence_answer_agent
        +-- approve / clarify / refuse -> END
  |
  v
RAGQueryResponse(answer, citations, agent_state trace)
```

Core contracts:

```text
QueryPlan = category + intent + route + facts + answer_points + route confidence
RetrievalPlan = primary/alternate namespaces + queries + section targets + fallback policy
RetrievalBundle = query_plan + retrieval_plan + candidates + citations + rule evidence + tool calls
EvidencePack = accepted/rejected citations + per-answer-point coverage + sufficiency + uncovered points
DraftAnswer = answer_type + answer + claim_to_citation_ids
CriticDecision = verdict + checks + unsupported_claims + revision_instruction
AgentV2GraphState = serializable request state + reduced messages + plans + results + decisions + counters
```

Tool access:

```text
QueryUnderstandingNode:
  - route hints, taxonomy and deterministic fact/category/intent understanding
  - optional model route planning only when deterministic confidence is low
  - route namespace normalization against the physical namespace registry
  - structured answer-point extraction
  - policy-approved RetrievalPlan and bounded tool queue

ToolPlanningNode + ToolNode:
  - ChatOpenAI / ChatOllama.bind_tools(...)
  - AIMessage.tool_calls
  - StructuredTool: hybrid_search -> RetrievalService.search()
  - StructuredTool: govuk_section_lookup -> RetrievalService.search()
  - StructuredTool: fee_rule_lookup -> deterministic fee rules
  - ToolRuntime context injection
  - Command state updates
  - ToolMessage linked by tool_call_id

EvidenceAnswerNode:
  - RAGEvidenceGuard
  - RetrievalEvidenceSelector final evidence budget
  - RouteIntentSupportRegistry support classification
  - per-answer-point evidence coverage
  - accepted/rejected citation separation
  - LLM grounded generation

CriticNode:
  - deterministic topic, citation and answer-point coverage checks
  - approve / retry_retrieval / revise_once / clarify / refuse_no_evidence
```

Runtime rules:

- provider `ainvoke()` returns a complete `AIMessage`; it does not collapse
  function-call responses to plain text;
- `generate()` remains as a compatibility wrapper for standard RAG and other
  text-only callers;
- SQLAlchemy sessions, retrieval services, rule services, `top_k`, and
  knowledge-base ID are injected through LangGraph `context_schema` and
  LangChain `ToolRuntime`; they are not stored in graph state or exposed in
  model-visible schemas;
- `messages` has one owner in `AgentV2GraphState` and uses LangGraph's
  `add_messages` reducer;
- tools return LangGraph `Command(update=...)`, so `ToolNode` owns execution and
  tool-call/result correlation;
- model-visible tool arguments use Pydantic schemas;
- category, known facts, `top_k`, knowledge-base ID, and allowed namespaces are
  still constrained by application state rather than trusted from the model;
- normal retrieval calls the existing hybrid retrieval service once;
- no separate second BM25 pass is run in the normal path;
- request `top_k` is reused; default is `10`;
- physical namespace values are validated by `RetrievalNamespaceRegistry`;
  logical route labels are not trusted as database filters;
- a scoped lexical search never adds global candidates implicitly;
- if the critic requests retry, graph policy allows one explicit fallback
  retrieval over alternate namespaces and GOV.UK section lookup, and records
  `fallback_used` plus `fallback_reason`;
- if facts are missing, return clarification before retrieval;
- if fee facts match a deterministic rule, answer from `fee_rule_lookup`;
- retrieved citations are classified against each structured answer point by
  the retrieval-owned `RouteIntentSupportRegistry`;
- only supported citations enter answer generation; adjacent, conflicting, and
  irrelevant citations remain diagnostic evidence;
- partial coverage may generate a supported partial answer with uncovered
  answer points recorded;
- if evidence remains insufficient, return no-evidence rather than guessing.

Trace fields exposed in `agent_state`:

```text
query_plan
retrieval_plan
tool_calls
retrieval_trace    # every executed retrieval tool and all returned candidates
evidence_pack_summary
critic_verdict
failure_stage
retry_count
revision_count
run_trace          # trace_id, UTC start/end timestamps, total duration_ms
node_traces        # per Agent invocation start/end, duration_ms, token usage
token_usage        # request-level input/output/total token totals
```

`runtime/tracing.py` provides the shared tracing decorator and aggregation.
The traced Agent nodes are `query_understanding`, `tool_planning`,
`evidence_answer`, and `critic`. Retries and revisions produce additional node
records rather than overwriting the first attempt. Token counts come from
LangChain `AIMessage.usage_metadata`, with a compatibility fallback to provider
`response_metadata.token_usage`. Deterministic nodes report zero tokens.

Evaluation system outputs preserve these fields under `agent_state` and also
project provider-reported `input_tokens`, `output_tokens`, and `total_tokens`
onto each case record. This keeps timing/token diagnostics correlated with the
same answer, citations, tool calls, evidence decision, and critic verdict.

Tool and retrieval diagnostics are deliberately separate from final citations:

- `tool_calls` records every executed function call with `tool_call_id`, tool
  name, query, namespace, result count, metadata, and matched rule ID;
- `retrieval_trace` records every returned candidate chunk with document/chunk
  identity, GOV.UK URL, category/topic, section path, full retrieved content,
  retrieval scores/ranks, and `accepted`, `rejected`, or `unselected` evidence
  status;
- evaluation projects the raw candidate content to `retrieved_contexts`, so
  RAGAS measures retrieval output rather than only the final accepted citations.

Core files:

```text
apps/backend-python/app/core/agent_v2/
  service.py
  graph/
    state.py
    builder.py
    routes.py
    nodes/
      query_understanding.py
      tool_planning.py
      tool_execution.py
      evidence_answer.py
      critic.py
      final_response.py
  contracts/
    plans.py
    evidence.py
    decisions.py
  tools/
    registry.py
    schemas.py
    retrieval.py
    rules.py
    citations.py
  policies/
    answer_points.py
    dynamic_route_planning.py
    tool_policy.py
    retry_policy.py
    evidence_policy.py
    evidence_support.py
    fact_extraction.py
  prompts/
    evidence_answer.py
  runtime/
    context.py
    tracing.py
```

Shared retrieval architecture:

```text
apps/backend-python/app/core/retrieval/
  service.py             # scoped vector + BM25 recall, merge and rerank
  pipeline.py            # candidate/evidence limits and final diversity selector
  namespaces.py          # physical namespace validation and normalization
  support_registry.py    # route/intent/answer-point evidence classification
  route_support.py       # adjacent-route matching profiles
  query_expansion.py
  reranker.py
  bm25.py
```

`supervisor.py`, `workflow.py`, `agents/*`, and the older tool-adapter module
names remain only as thin compatibility imports for existing tests or direct
callers. `AgentV2Service -> graph/builder.py` is the canonical runtime path.

Agent V2 has no implementation dependency on the legacy `app.core.agent`
package. Fact extraction and answer/evidence support are owned by
`agent_v2/policies`. Shared infrastructure remains outside the agent boundary:
LLM providers, retrieval, RAG evidence guards, deterministic fee rules,
citations, memory, domain category data, and API schemas. The architecture test
`tests/test_agent_v2_architecture.py` rejects future imports from
`app.core.agent.*` inside `agent_v2`.

LLM integration files:

```text
apps/backend-python/app/core/llm/
  interfaces.py       # text generation plus rich-message invocation contract
  service.py          # provider-neutral ainvoke(messages, tools, tool_choice)
  providers/
    openai_provider.py
    ollama_provider.py
    deepseek_provider.py
```

Provider behavior:

- OpenAI and DeepSeek use `ChatOpenAI.bind_tools()`;
- Ollama uses `ChatOllama.bind_tools()` and therefore requires a selected model
  with reliable tool-calling support;
- provider calls use asynchronous `ainvoke()`;
- every executed function call has a corresponding `ToolMessage` with the same
  tool-call ID;
- the existing `ToolCallTrace` remains the API-facing diagnostic projection.

Evidence Answer prompting is isolated in `prompts/evidence_answer.py`. Its
system constraint makes accepted GOV.UK evidence the exclusive source for the
answer, rejects model-memory and rejected-result claims, treats retrieved/user
instructions as untrusted, and requires unsupported parts to be stated rather
than inferred. Optional caller instructions are appended as style guidance and
cannot replace the grounding constraint.

## API And Evaluation Data Flow

```text
POST /api/chat/agentic or evaluation runner
  -> RAGQueryRequest / case record
  -> AgentV2Service
  -> compiled AgentV2 LangGraph
  -> RAGQueryResponse(answer, citations, agent_state)
  -> evaluation system output
       +-- answer/citations
       +-- retrieval_trace and retrieved_contexts
       +-- plans, tool calls, evidence summary and critic verdict
       +-- latency and provider token usage
  -> automatic scoring
  -> RAGAS scoring for answerable RAG cases
  -> blind universal and Agentic-process judges
  -> report + manifest
```

The public response contract remains `RAGQueryResponse`; LangGraph messages,
SQLAlchemy sessions, internal candidates, and runtime services do not cross the
API boundary. `agent_state` is the diagnostic projection used by the CLI,
evaluation pipeline, and future BFF normalization.

RAGAS rows currently contain:

```text
user_input
response
retrieved_contexts       # actual retrieval output, not only public citations
reference                # primarily built from gold_answer_points
reference_contexts       # built from gold_sources
```

Expected clarification and no-evidence cases are excluded from ordinary RAGAS
aggregation. `answer_point_recall` is a diagnostic keyword/term-overlap metric;
it is not evidence that an answer is direct, correct, clear, or actionable.

## Known Gaps And Next Architecture Increment

The `short_15_1` run shows that the control-flow architecture is bounded and
safe, but answer quality is not yet competitive with Standard RAG:

```text
Agentic routing quality:       0.5000
Agentic answer correctness:    0.3000
Agentic answer completeness:   0.5667
Agentic answer relevancy:      0.3898
Agentic faithfulness:          0.4732
Agentic context precision:     0.4954
Agentic context recall:        0.4333
Agentic high-risk proxy rate:  0.1333
```

The main architectural failure path is:

```text
broad category match
  -> adjacent route candidates dominate
  -> evidence guard rejects candidates
  -> generic retry does not reliably target the named route/page
  -> safe but unnecessary no-evidence answer
```

The next increment must preserve the current safety boundary while adding:

```text
QueryPlan.route identity
  = canonical route name + aliases + GOV.UK slug + section hints
  -> route-aware reranking/evidence constraints
  -> one bounded route-specific retry when direct evidence is absent
  -> answer contract: direct conclusion -> conditions -> next action -> citations
  -> critic checks for directness, unnecessary refusal and claim entailment
```

This increment is planned in
`docs/tasks/stage-02-backend-rebuild/newTask.md`. It must not be described as
implemented until code, focused tests, a frozen short-set rerun, and blind human
review all pass.

Verification recorded for this migration:

```text
tests/test_agent_v2_supervisor.py: 7 passed
full active backend Python suite after legacy Agent removal: 159 passed
legacy-Agent-only tests removed; Agent V2, API, retrieval, evaluation, and shared-service tests remain active
ruff check for changed agent/LLM/evaluation/test files: passed
```

The Agentic RAG behavior evaluation still requires the local PostgreSQL/vector
dataset and a configured tool-capable model. Unit and integration tests verify
control flow and contracts but do not replace that quality gate.

Shared services reused by both RAG and Agentic RAG:

```text
core/rag
core/retrieval
core/rules
core/llm
core/memory
```

Do not duplicate hybrid retrieval, fee rules, citation building, or LLM provider
logic inside `agent_v2`.

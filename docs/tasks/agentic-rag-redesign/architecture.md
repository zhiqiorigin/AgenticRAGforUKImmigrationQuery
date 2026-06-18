# Agentic RAG Redesign

Status: implemented draft. `/chat/agentic` is currently wired to the compact
Agentic RAG v2 service while the original v1 code remains in `app/core/agent`.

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
  |     candidate_limit = max(top_k * 20, 100)
  |
  +-- lexical candidates
        if namespace/category exists:
          search that category plus global fallback
          category lexical limit = max(candidate_limit * 5, 500)
          global lexical limit = max(candidate_limit * 2, 200)
        else:
          global lexical limit = max(candidate_limit * 2, 200)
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
return top_k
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

The final `RetrievalService.search()` output is exactly `reranked[:top_k]`.
After that, `RAGEvidenceGuard` may remove clearly off-topic results before
prompt generation and citation building, but it no longer applies a fixed top-5
context cut.

## Agentic RAG v2

Agentic RAG v2 uses a compact three-agent pattern. The supervisor is
deterministic Python code; the agents are bounded workers, not open-ended
debating agents.

```text
User Question
  |
  v
AgentV2Service
  |
  v
AgentV2Supervisor
  |
  +-- QueryRetrievalAgent
  |     +-- classify category / intent
  |     +-- extract facts and missing facts
  |     +-- choose route namespace
  |     +-- call fee rule or hybrid retrieval
  |     -> RetrievalBundle
  |
  +-- EvidenceAnswerAgent
  |     +-- filter evidence
  |     +-- select citations
  |     +-- generate draft answer
  |     -> EvidencePack + DraftAnswer
  |
  +-- CriticAgent
  |     +-- approve / retry / revise / clarify / refuse
  |     -> CriticDecision
  |
  +-- bounded control
        +-- max 1 retrieval retry
        +-- max 1 answer revision
  |
  v
RAGQueryResponse(answer, citations, agent_state trace)
```

Core contracts:

```text
RetrievalBundle = query_plan + retrieval_plan + candidates + citations + tool_calls
EvidencePack = accepted_citations + rejected_citations + evidence_sufficiency
DraftAnswer = answer_type + answer + claim_to_citation_ids
CriticDecision = verdict + checks + revision_instruction
```

Tool access:

```text
QueryRetrievalAgent:
  - hybrid_search -> RetrievalService.search()
  - govuk_section_lookup -> RetrievalService.search()
  - fee_rule_lookup -> deterministic fee rules

EvidenceAnswerAgent:
  - RAGEvidenceGuard
  - Citation filtering
  - LLM grounded generation

CriticAgent:
  - deterministic checks only
```

Runtime rules:

- normal retrieval calls the existing hybrid retrieval service once;
- no separate second BM25 pass is run in the normal path;
- request `top_k` is reused; default is `10`;
- if the critic requests retry, the supervisor allows one fallback retrieval
  over alternate namespaces and GOV.UK section lookup;
- if facts are missing, return clarification before retrieval;
- if fee facts match a deterministic rule, answer from `fee_rule_lookup`;
- if evidence remains insufficient, return no-evidence rather than guessing.

Trace fields exposed in `agent_state`:

```text
query_plan
retrieval_plan
tool_calls
evidence_pack_summary
critic_verdict
failure_stage
retry_count
revision_count
```

Core files:

```text
apps/backend-python/app/core/agent_v2/
  service.py
  supervisor.py
  contracts.py
  agents/
    query_retrieval.py
    evidence_answer.py
    critic.py
  tools/
    search_tools.py
    rule_tools.py
    citation_tools.py
```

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

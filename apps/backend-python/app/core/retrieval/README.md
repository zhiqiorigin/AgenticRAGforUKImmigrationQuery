# Retrieval package

This package owns retrieval behavior shared by Standard RAG and AgentV2:

- namespace validation and scoped-search boundaries;
- vector and BM25 candidate collection;
- candidate deduplication, fusion and reranking;
- query-aware final evidence budgets and source diversity;
- route/intent support classification;
- retrieval pipeline traces and rejection reasons.

The backend uses one PostgreSQL `document_chunks` table with a pgvector column;
it does not have separate physical vector namespaces. In the current index,
`namespace` means an optional SQL metadata/category scope such as `work-visas`.
Page route slugs such as `global-talent` are logical route hints used for query
rewriting and reranking, and must not be passed as database namespace filters.

AgentV2 may create a structured retrieval plan, invoke a scoped retrieval tool,
request one policy-bounded global fallback and consume retrieval results. It
must not reimplement BM25, fusion, reranking, namespace validation or evidence
selection strategies under `app/core/agent_v2`.

Environment settings:

- `RETRIEVAL_VECTOR_CANDIDATE_LIMIT` (default `30`)
- `RETRIEVAL_BM25_CANDIDATE_LIMIT` (default `40`)
- `RETRIEVAL_RERANK_LIMIT` (default `8`)
- `RETRIEVAL_EVIDENCE_LIMIT` (default `5`)
- `RETRIEVAL_MAX_EVIDENCE_PER_URL` (default `2`)

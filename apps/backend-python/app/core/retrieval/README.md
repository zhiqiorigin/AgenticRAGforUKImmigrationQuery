# Retrieval package

This package owns retrieval behavior shared by Standard RAG and Agent Core:

- namespace validation and scoped-search boundaries;
- independent dense and sparse candidate collection in `methods/`;
- deterministic reciprocal-rank fusion;
- neural relevance reranking limited to the fused Top-N;
- query-aware final evidence budgets and source diversity;
- route/intent support classification;
- retrieval pipeline traces and rejection reasons.

The backend uses one PostgreSQL `document_chunks` table with a pgvector column;
it does not have separate physical vector namespaces. In the current index,
`namespace` means an optional SQL metadata/category scope such as `work-visas`.
Page route slugs such as `global-talent` are logical route hints used for query
rewriting and reranking, and must not be passed as database namespace filters.

Agent Core may construct a query and invoke the catalogued
`knowledge_base_search` tool through the Harness. It must not reimplement
dense recall, BM25, fusion, reranking, namespace validation, or evidence
selection inside prompts, handlers, or tools.

Environment settings:

- `RETRIEVAL_VECTOR_CANDIDATE_LIMIT` (default `30`)
- `RETRIEVAL_BM25_CANDIDATE_LIMIT` (default `40`)
- `RETRIEVAL_RERANK_LIMIT` (default `8`)
- `RETRIEVAL_EVIDENCE_LIMIT` (default `5`)
- `RETRIEVAL_MAX_EVIDENCE_PER_URL` (default `2`)

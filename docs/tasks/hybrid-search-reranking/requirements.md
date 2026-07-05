# Hybrid Search And Reranking Requirements

## Goal

Improve the production RAG retrieval path by applying the hybrid-search and
reranking pattern from production RAG literature: broad lexical plus vector
candidate recall, deterministic fusion/reranking, and bounded final evidence.

## Scope

- Keep changes inside `apps/backend-python`.
- Preserve existing API response shapes consumed by the BFF and frontend.
- Do not introduce a paid or network reranker dependency in this stage.
- Keep GOV.UK citation metadata and namespace boundaries intact.

## Behavior

- Lexical candidates should be ranked by BM25 before they enter the merged
  candidate set, instead of depending on database row order.
- Reranking should consider passage content as well as vector distance, BM25
  rank, title, route, and section metadata.
- The final selected evidence should remain bounded by existing retrieval
  pipeline limits.

## Verification

- Add focused unit tests for lexical candidate ranking and content-aware
  reranking.
- Run backend Python retrieval tests.

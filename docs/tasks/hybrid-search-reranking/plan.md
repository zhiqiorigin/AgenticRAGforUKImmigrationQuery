# Hybrid Search And Reranking Plan

## Approach

1. Keep the existing vector plus lexical hybrid retrieval architecture.
2. Rank lexical prefilter rows locally with BM25 and only merge the strongest
   lexical candidates.
3. Extend the deterministic reranker with bounded query-passage relevance
   signals based on token overlap and exact query phrase matches.
4. Add unit tests for both changes.

## Alternatives

- External cross-encoder reranker: closer to the literature, but adds latency,
  deployment cost, model hosting, and provider configuration. Defer until local
  deterministic retrieval quality is measured.
- Database-native full-text ranking: useful later, but would require schema or
  migration work. The current BM25 module can support the immediate change.

## Verification

- Run focused retrieval tests first.
- If practical, run the full Python backend test suite.

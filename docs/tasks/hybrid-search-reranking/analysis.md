# Hybrid Search And Reranking Analysis

## Existing Flow

`RetrievalService.search_with_trace` already performs a hybrid retrieval flow:

- expands the user query;
- retrieves vector candidates by embedding cosine distance;
- retrieves lexical candidates using SQL `ilike` term filters;
- merges vector, lexical, route-title, route-identity, and constraint
  candidates;
- computes BM25 scores over the merged candidate set;
- applies `RetrievalReranker` with vector rank, BM25 rank, route metadata, and
  deterministic policy boosts;
- gates weak candidates and returns trace data.

Agent V2 calls this through `AgentV2SearchTools` and `route_search`, so the
same retrieval behavior is already on the agentic path.

## Gap

The implementation has the right architecture, but two production details are
weak:

- lexical candidate rows are limited before BM25 ranking, so database row order
  can exclude better keyword matches;
- reranking mostly uses title, topic, category, and section metadata, with only
  narrow service-level constraint boosts reading chunk content.

## Risk

- Increasing lexical prefetch too much can add latency.
- Content-aware boosts must be bounded so exact keyword matches do not override
  route safety and namespace constraints.
- Retrieval behavior changes should be evaluated against existing route
  contamination tests.
